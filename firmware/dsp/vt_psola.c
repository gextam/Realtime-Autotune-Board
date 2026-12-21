#include "vt_psola.h"
#include "vt_math.h"

#define M (VT_PS_RING - 1)

static float win[VT_WIN_N + 2];        /* half a raised cosine: 1 at index 0, 0 at index VT_WIN_N */
static int win_ready;

static void win_init(void)
{
    /* cos(i * pi / N) by recurrence, so no library cosine is needed */
    const double th = 3.14159265358979323846 / VT_WIN_N;
    const double t2 = th * th;
    const double c1 = 1.0 - t2 / 2.0 + t2 * t2 / 24.0 - t2 * t2 * t2 / 720.0 + t2 * t2 * t2 * t2 / 40320.0;
    double cp = 1.0, c = c1;
    win[0] = 1.0f;
    for (int i = 1; i <= VT_WIN_N; i++) {
        win[i] = (float)(0.5 + 0.5 * c);
        double cn = 2.0 * c1 * c - cp;
        cp = c;
        c = cn;
    }
    win[VT_WIN_N] = 0.0f;
    win[VT_WIN_N + 1] = 0.0f;
    win_ready = 1;
}

void vt_psola_init(vt_psola_t *p)
{
    if (!win_ready) win_init();
    for (int i = 0; i < VT_PS_RING; i++) p->in[i] = 0.0f;
    for (int i = 0; i < VT_PS_GRAINS; i++) p->g[i].active = 0;
    p->w = 0;
    p->now = 0.0;
    p->syn = 0.0;
    p->ana = 0.0;
    p->prev_t = 256.0f;
    p->prev_g = 1.0f;
    p->period = 256.0f;
    p->ratio = 1.0f;
}

/* start the grain centred on p->syn; called at the sample where its fade-in begins */
static void spawn(vt_psola_t *p, double t)
{
    float T = vt_clampf(p->period, VT_PS_TMIN, VT_PS_TMAX);
    float ratio = vt_clampf(p->ratio, 0.5f, 2.0f);
    float gain = 1.0f / vt_sqrtf(ratio);                    /* keeps the loudness the same at the new pitch */
    double s = p->syn, a;
    if (ratio == 1.0f) {
        a = s;                                              /* no shift: read exactly what is being played */
    } else {
        /* read a whole number of periods on from the previous grain, as close to the play position as possible */
        double k = (s - p->ana) / (double)T;
        int32_t ki = (int32_t)(k + (k >= 0.0 ? 0.5 : -0.5));
        a = p->ana + (double)ki * (double)T;
    }
    p->ana = a;
    double off = a - s;
    int32_t io = (int32_t)off;
    if ((double)io > off) io--;
    float f = (float)(off - (double)io);

    vt_grain_t *g = 0;
    for (int i = 0; i < VT_PS_GRAINS; i++)
        if (!p->g[i].active) { g = &p->g[i]; break; }
    if (g) {
        float f2 = f * f, f3 = f2 * f;                      /* Catmull-Rom cubic through four samples */
        g->c[0] = 0.5f * (-f3 + 2.0f * f2 - f);
        g->c[1] = 0.5f * (3.0f * f3 - 5.0f * f2 + 2.0f);
        g->c[2] = 0.5f * (-3.0f * f3 + 4.0f * f2 + f);
        g->c[3] = 0.5f * (f3 - f2);
        g->io = io;
        g->pos = (float)(t - s);
        g->inv_l = 1.0f / p->prev_t;
        g->inv_r = 1.0f / T;
        g->g_l = p->prev_g;
        g->g_r = gain;
        g->active = 1;
    }
    p->prev_t = T;
    p->prev_g = gain;
    p->syn = s + (double)(T / ratio);
}

void vt_psola_process(vt_psola_t *p, const float *in, float *out, int n)
{
    for (int i = 0; i < n; i++) {
        uint32_t wi = p->w;
        p->in[wi & M] = in[i];
        p->w = wi + 1;
        p->now += 1.0;
        double t = p->now - (double)VT_PS_DELAY;            /* the moment being played now */
        for (int guard = 0; guard < 4 && t >= p->syn - (double)p->prev_t; guard++) spawn(p, t);

        uint32_t base = wi - (uint32_t)VT_PS_DELAY;
        float y = 0.0f;
        for (int k = 0; k < VT_PS_GRAINS; k++) {
            vt_grain_t *g = &p->g[k];
            if (!g->active) continue;
            float pos = g->pos, ph, gain;
            g->pos = pos + 1.0f;
            if (pos < 0.0f) { ph = -pos * g->inv_l; gain = g->g_l; }
            else            { ph = pos * g->inv_r;  gain = g->g_r; }
            if (ph >= 1.0f) {
                if (pos >= 0.0f) g->active = 0;             /* faded out */
                continue;
            }
            float ft = ph * (float)VT_WIN_N;
            int ti = (int)ft;
            float wv = win[ti] + (ft - (float)ti) * (win[ti + 1] - win[ti]);
            uint32_t j = base + (uint32_t)g->io;
            float xs = g->c[0] * p->in[(j - 1) & M] + g->c[1] * p->in[j & M]
                     + g->c[2] * p->in[(j + 1) & M] + g->c[3] * p->in[(j + 2) & M];
            y += gain * wv * xs;
        }
        out[i] = y;
    }
}
