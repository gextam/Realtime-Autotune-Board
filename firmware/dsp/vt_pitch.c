#include "vt_pitch.h"
#include "vt_math.h"

/* 32-tap low-pass, Blackman-windowed sinc, -6 dB at 5 kHz, below -70 dB from 14 kHz (sample rate 96 kHz) */
static const float vt_decim_taps[VT_DECIM_TAPS] = {
    2.878328520e-19f, -8.882635498e-05f, -3.807714288e-04f, -8.354514055e-04f,
    -1.243346250e-03f, -1.142276351e-03f, 2.196263398e-04f, 3.814288793e-03f,
    1.062633496e-02f, 2.133324559e-02f, 3.595973326e-02f, 5.363101217e-02f,
    7.254207240e-02f, 9.020241038e-02f, 1.039249332e-01f, 1.114370147e-01f,
    1.114370147e-01f, 1.039249332e-01f, 9.020241038e-02f, 7.254207240e-02f,
    5.363101217e-02f, 3.595973326e-02f, 2.133324559e-02f, 1.062633496e-02f,
    3.814288793e-03f, 2.196263398e-04f, -1.142276351e-03f, -1.243346250e-03f,
    -8.354514055e-04f, -3.807714288e-04f, -8.882635498e-05f, 2.878328520e-19f,
};

void vt_decim_init(vt_decim_t *d)
{
    for (int i = 0; i < VT_DECIM_TAPS; i++) d->hist[i] = 0.0f;
    d->pos = d->phase = 0;
    d->hp_x1 = d->hp_y1 = 0.0f;
}

int vt_decim_push(vt_decim_t *d, float x, float *y)
{
    d->hist[d->pos] = x;
    d->pos = (d->pos + 1) & (VT_DECIM_TAPS - 1);
    if (++d->phase < VT_DECIM) return 0;
    d->phase = 0;
    float acc = 0.0f;
    uint32_t p = d->pos;
    for (int i = 0; i < VT_DECIM_TAPS; i++) {
        acc += vt_decim_taps[i] * d->hist[p];
        p = (p + 1) & (VT_DECIM_TAPS - 1);
    }
    float o = acc - d->hp_x1 + 0.9843f * d->hp_y1;          /* removes DC and rumble below about 60 Hz */
    d->hp_x1 = acc;
    d->hp_y1 = o;
    *y = o;
    return 1;
}

void vt_pd_init(vt_pd_t *p, float fmin, float fmax)
{
    for (int i = 0; i < VT_PD_RING; i++) p->ring[i] = 0.0f;
    p->w = 0;
    p->done = 0;
    int mx = (int)(VT_FS / VT_DECIM / fmin) + 2;
    int mn = (int)(VT_FS / VT_DECIM / fmax);
    p->maxlag = mx > VT_PD_MAXLAG ? VT_PD_MAXLAG : mx;
    p->minlag = mn < 8 ? 8 : mn;
    p->gate = 0.0015f;                                      /* about -56 dB below full scale */
}

static float dot(const float *a, const float *b, int n)
{
    float s0 = 0.0f, s1 = 0.0f, s2 = 0.0f, s3 = 0.0f;
    int i = 0;
    for (; i + 4 <= n; i += 4) {
        s0 += a[i] * b[i];
        s1 += a[i + 1] * b[i + 1];
        s2 += a[i + 2] * b[i + 2];
        s3 += a[i + 3] * b[i + 3];
    }
    for (; i < n; i++) s0 += a[i] * b[i];
    return (s0 + s1) + (s2 + s3);
}

/* copy the newest n samples out of the ring; returns their energy */
static float grab(vt_pd_t *p, int n)
{
    uint32_t w = p->done;              /* the interrupt only writes at and after w, so this copy is stable */
    float e = 0.0f;
    for (int i = 0; i < n; i++) {
        float v = p->ring[(w - (uint32_t)n + (uint32_t)i) & (VT_PD_RING - 1)];
        p->x[i] = v;
        e += v * v;
    }
    return e;
}

/* normalised square difference function for lags from..to: 1 at lag 0, close to 1 again at the period */
static void nsdf(vt_pd_t *p, int W, float e, int from, int to)
{
    const float *x = p->x;
    float m = 2.0f * e;
    for (int tau = 1; tau <= to; tau++) {
        m -= x[tau - 1] * x[tau - 1] + x[W - tau] * x[W - tau];
        if (tau >= from) p->nsdf[tau] = m > 1e-9f ? 2.0f * dot(x, x + tau, W - tau) / m : 0.0f;
    }
}

static void peak(const float *ns, int t, vt_pd_result_t *r)
{
    float a = ns[t - 1], b = ns[t], c = ns[t + 1];
    float den = a - 2.0f * b + c;
    float d = den < -1e-9f ? vt_clampf(0.5f * (a - c) / den, -0.5f, 0.5f) : 0.0f;
    r->period = (float)t + d;
    r->clarity = b - 0.25f * (a - c) * d;
}

/* Search the whole range, using the full 30 ms window. */
void vt_pd_recheck(vt_pd_t *p, vt_pd_result_t *r)
{
    const int W = VT_PD_WIN, maxlag = p->maxlag;
    float *ns = p->nsdf;
    float e = grab(p, W);
    r->rms = vt_sqrtf(e / (float)W);
    r->period = 0.0f;
    r->clarity = 0.0f;
    if (r->rms < p->gate) return;
    ns[0] = 1.0f;
    nsdf(p, W, e, 1, maxlag + 1);

    /* highest point of each positive lobe after the one around lag 0 */
    int ctau[24];
    float cval[24], best = 0.0f;
    int nc = 0, tau = 1;
    while (tau <= maxlag && ns[tau] > 0.0f) tau++;
    while (tau <= maxlag) {
        while (tau <= maxlag && ns[tau] <= 0.0f) tau++;
        if (tau > maxlag) break;
        int pk = tau;
        while (tau <= maxlag && ns[tau] > 0.0f) {
            if (ns[tau] > ns[pk]) pk = tau;
            tau++;
        }
        if (pk >= maxlag) break;       /* lobe cut off by the end of the range: no real maximum */
        if (pk >= p->minlag && nc < 24) {
            ctau[nc] = pk;
            cval[nc] = ns[pk];
            if (ns[pk] > best) best = ns[pk];
            nc++;
        }
    }
    /* the first lobe that is nearly as high as the highest is the fundamental (avoids octave errors) */
    float thr = VT_PD_FIRST * best;
    for (int i = 0; i < nc; i++)
        if (cval[i] >= thr) { peak(ns, ctau[i], r); return; }
}

/* Follow a note whose period was `hint` last time: look only within a major third of it, in a window of
 * 2.5 periods. The short window is what keeps the estimate up to date while the pitch is moving. */
static int follow(vt_pd_t *p, float hint, vt_pd_result_t *r)
{
    int W = (int)(2.5f * hint) + 8;
    if (W < 144) W = 144;
    if (W > VT_PD_WIN) W = VT_PD_WIN;
    int lo = (int)(hint * 0.8f), hi = (int)(hint * 1.25f) + 2;
    if (lo < p->minlag) lo = p->minlag;
    if (hi > p->maxlag) hi = p->maxlag;
    if (hi <= lo) return 0;
    float e = grab(p, W);
    float rms = vt_sqrtf(e / (float)W);
    if (rms < p->gate) return 0;
    nsdf(p, W, e, lo - 1, hi + 1);
    const float *ns = p->nsdf;
    int best = lo;
    for (int tau = lo + 1; tau <= hi; tau++)
        if (ns[tau] > ns[best]) best = tau;
    if (ns[best] < ns[best - 1] || ns[best] < ns[best + 1]) return 0;      /* the pitch has left this range */
    vt_pd_result_t t;
    peak(ns, best, &t);
    if (t.clarity < VT_PD_FOLLOW) return 0;
    r->period = t.period;
    r->clarity = t.clarity;
    r->rms = rms;
    return 1;
}

void vt_pd_analyse(vt_pd_t *p, float hint, vt_pd_result_t *r)
{
    p->done = p->w;
    if (hint > 0.0f && follow(p, hint, r)) return;
    vt_pd_recheck(p, r);
}
