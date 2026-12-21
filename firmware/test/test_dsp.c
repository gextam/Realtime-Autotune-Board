/* Host tests for the pitch-correction core. Build and run:  make test   (see ../Makefile)
 * Synthetic sung vowels go in; the output pitch is measured with methods that share no code with the firmware.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include "vt_math.h"
#include "vt_pitch.h"
#include "vt_psola.h"
#include "vt_scale.h"
#include "vt_tuner.h"

#define FS 96000.0
#define PI 3.14159265358979323846
static int fails, checks;
#define CHECK(cond, ...) do { checks++; if (!(cond)) { fails++; printf("  FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)

static double frand(void)
{
    static uint32_t s = 12345u;
    s = s * 1664525u + 1013904223u;
    return (double)(s >> 8) / 16777216.0;
}
static double cents(double f, double ref) { return 1200.0 * log2(f / ref); }
static double midi_hz(double m) { return 440.0 * pow(2.0, (m - 69.0) / 12.0); }

/* ---- a synthetic sung "ah": harmonics of f0 shaped by three vocal-tract resonances ---- */
static int vowel;                      /* 0 = ah, 1 = ee, 2 = oo */
static double formant(double f)
{
    static const double FF[3][3] = { { 700.0, 1220.0, 2600.0 }, { 280.0, 2250.0, 2900.0 }, { 310.0, 870.0, 2250.0 } };
    static const double B[3] = { 90.0, 110.0, 170.0 }, A[3] = { 1.0, 0.5, 0.25 };
    const double *F = FF[vowel];
    double g = 0.02;
    for (int i = 0; i < 3; i++) {
        double d = (f - F[i]) / B[i];
        g += A[i] / (1.0 + d * d);
    }
    return g;
}
static void synth(float *x, const double *f0, int n, double peak)
{
    double ph = 0.0, mx = 1e-12;
    for (int i = 0; i < n; i++) {
        double f = f0[i];
        if (f <= 0.0) { x[i] = 0.0f; continue; }
        ph += f / FS;
        if (ph >= 1.0) ph -= 1.0;
        double th = 2.0 * PI * ph, c2 = 2.0 * cos(th), s1 = sin(th), s0 = 0.0, acc = 0.0;
        for (int k = 1; k * f < 6000.0; k++) {
            double fade = (6000.0 - k * f) / 500.0;
            acc += formant(k * f) / k * (fade < 1.0 ? fade : 1.0) * s1;
            double s2 = c2 * s1 - s0;
            s0 = s1;
            s1 = s2;
        }
        x[i] = (float)acc;
        if (fabs(acc) > mx) mx = fabs(acc);
    }
    for (int i = 0; i < n; i++) x[i] = (float)(x[i] * peak / mx);
}
static void constant(double *f0, int n, double f) { for (int i = 0; i < n; i++) f0[i] = f; }

/* ---- independent measurements ---- */
/* frequency of the partial near fnom, from the phase advance between two windows 10 ms apart; needs 17344 samples */
static double tone_freq(const float *x, double fnom)
{
    const int N = 16384, H = 960;
    double ph[2];
    for (int b = 0; b < 2; b++) {
        double re = 0.0, im = 0.0;
        for (int i = 0; i < N; i++) {
            double w = 0.5 - 0.5 * cos(2.0 * PI * i / N), a = 2.0 * PI * fnom * (i + b * H) / FS;
            re += w * x[i + b * H] * cos(a);
            im -= w * x[i + b * H] * sin(a);
        }
        ph[b] = atan2(im, re);
    }
    double d = ph[1] - ph[0];
    while (d > PI) d -= 2.0 * PI;
    while (d < -PI) d += 2.0 * PI;
    return fnom + d * FS / (2.0 * PI * H);
}
/* period by autocorrelation over w samples, lags tlo..thi; x must hold w + thi + 2 samples */
static double acf_period(const float *x, int w, double tlo, double thi, double *peak)
{
    int lo = (int)tlo - 1, hi = (int)thi + 2, nb = hi - lo + 1, bi = 1;
    double *r = malloc(sizeof(double) * (size_t)nb), e0 = 0.0;
    for (int i = 0; i < w; i++) e0 += (double)x[i] * x[i];
    for (int t = lo; t <= hi; t++) {
        double a = 0.0, e1 = 0.0;
        for (int i = 0; i < w; i++) { a += (double)x[i] * x[i + t]; e1 += (double)x[i + t] * x[i + t]; }
        r[t - lo] = a / sqrt(e0 * e1 + 1e-30);
    }
    for (int i = 1; i < nb - 1; i++) if (r[i] > r[bi]) bi = i;
    double a = r[bi - 1], b = r[bi], c = r[bi + 1], den = a - 2.0 * b + c, d = den < 0.0 ? 0.5 * (a - c) / den : 0.0;
    if (peak) *peak = b;
    free(r);
    return lo + bi + d;
}
static double rms(const float *x, int n)
{
    double e = 0.0;
    for (int i = 0; i < n; i++) e += (double)x[i] * x[i];
    return sqrt(e / n);
}
/* power-weighted mean frequency of the harmonics of f below 5 kHz: stays put if the vowel is unchanged */
static double centroid(const float *x, double f)
{
    const int N = 16384;
    double num = 0.0, den = 0.0;
    for (int k = 1; k * f < 5000.0; k++) {
        double re = 0.0, im = 0.0;
        for (int i = 0; i < N; i++) {
            double w = 0.5 - 0.5 * cos(2.0 * PI * i / N), a = 2.0 * PI * k * f * i / FS;
            re += w * x[i] * cos(a);
            im += w * x[i] * sin(a);
        }
        double p = re * re + im * im;
        num += k * f * p;
        den += p;
    }
    return num / den;
}

/* ---- tests ---- */
static void test_math(void)
{
    double el = 0.0, ee = 0.0;
    for (int i = 0; i < 200000; i++) {
        float x = (float)pow(10.0, -4.0 + 9.0 * frand());
        double e = fabs((double)vt_log2f(x) - log2((double)x));
        if (e > el) el = e;
        float y = (float)(-30.0 + 60.0 * frand());
        e = fabs((double)vt_exp2f(y) / pow(2.0, (double)y) - 1.0);
        if (e > ee) ee = e;
    }
    printf("maths: log2 worst error %.2e (%.4f cent), exp2 worst relative error %.2e (%.4f cent)\n", el, el * 1200.0, ee, ee * 1731.0);
    CHECK(el < 3e-6, "log2 error %.2e", el);
    CHECK(ee < 3e-5, "exp2 error %.2e", ee);
}

static double decim_gain(double f)
{
    static vt_decim_t d;
    vt_decim_init(&d);
    double e = 0.0;
    int n = 0;
    float y;
    for (int i = 0; i < 96000; i++)
        if (vt_decim_push(&d, (float)sin(2.0 * PI * f * i / FS), &y) && i > 48000) { e += (double)y * y; n++; }
    return 10.0 * log10(2.0 * e / n + 1e-30);
}
static void test_decim(void)
{
    double g1 = decim_gain(1000.0), g3 = decim_gain(3000.0), g20 = decim_gain(20000.0), g15 = decim_gain(15000.0), g10 = decim_gain(10.0);
    printf("decimator: 1 kHz %.2f dB, 3 kHz %.2f dB, 15 kHz %.1f dB, 20 kHz %.1f dB, 10 Hz %.1f dB\n", g1, g3, g15, g20, g10);
    CHECK(fabs(g1) < 0.5, "1 kHz gain %.2f dB", g1);
    CHECK(g3 > -2.5, "3 kHz gain %.2f dB", g3);
    CHECK(g15 < -60.0 && g20 < -60.0, "stop band %.1f / %.1f dB", g15, g20);
    CHECK(g10 < -12.0, "10 Hz gain %.1f dB", g10);
}

#define NMAX (96000 * 8)
static float xin[NMAX + 32768], xout[NMAX + 32768];
static double f0buf[NMAX + 32768];

static vt_tuner_t tn;
static void run_tuner(const float *in, float *out, int n)
{
    for (int i = 0; i < n; i += 32) {
        vt_tuner_audio(&tn, in + i, out + i, 32);
        vt_tuner_poll(&tn);
    }
}

static void test_detector(void)
{
    static vt_decim_t d;
    static vt_pd_t p;
    vt_pd_result_t r;
    static const char *vn[3] = { "ah", "ee", "oo" };
    int n = 38400;
    float y;
    for (int mode = 0; mode < 2; mode++) {             /* 0: whole-range search every time, 1: as used, following the note */
        double worst = 0.0, minclar = 1.0;
        for (vowel = 0; vowel < 3; vowel++)
            for (int note = 38; note <= 84; note++)    /* D2 (73 Hz) to C6 (1047 Hz) */
                for (int det = -1; det <= 1; det++) {
                    double f = midi_hz(note + 0.37 * det), c;
                    constant(f0buf, n, f);
                    synth(xin, f0buf, n, 0.3);
                    if (mode == 0) {
                        vt_decim_init(&d);
                        vt_pd_init(&p, 70.0f, 1100.0f);
                        r.period = 0.0f; r.clarity = 0.0f;
                        for (int i = 0; i < n; i++) {
                            if (vt_decim_push(&d, xin[i], &y)) vt_pd_push(&p, y);
                            if (vt_pd_due(&p)) vt_pd_analyse(&p, 0.0f, &r);
                        }
                        c = r.period > 0.0f ? fabs(cents(24000.0 / r.period, f)) : 9999.0;
                        if (r.clarity < minclar) minclar = r.clarity;
                    } else {
                        vt_tuner_init(&tn);
                        tn.set.enabled = 0;
                        run_tuner(xin, xout, n);
                        c = tn.voiced ? fabs(tn.midi_in - (note + 0.37 * det)) * 100.0 : 9999.0;
                    }
                    if (c > worst) worst = c;
                    if (c > 3.0) printf("  %s, note %d (%.1f Hz): %.1f cents off\n", vn[vowel], note, f, c);
                }
        printf("pitch detector, %s: 423 cases (3 vowels, 72-1069 Hz), worst error %.2f cents\n",
               mode ? "following a note " : "whole-range search", worst);
        CHECK(worst < 3.0, "detector error %.2f cents", worst);
        if (mode == 0) CHECK(minclar > 0.9, "clarity %.3f", minclar);
    }
    vowel = 0;

    /* noise and silence must not be taken for a note */
    vt_decim_init(&d);
    vt_pd_init(&p, 70.0f, 1100.0f);
    int voiced = 0, frames = 0;
    for (int i = 0; i < 96000 * 4; i++) {
        if (vt_decim_push(&d, (float)(0.2 * (frand() - 0.5)), &y)) vt_pd_push(&p, y);
        if (vt_pd_due(&p)) { vt_pd_analyse(&p, 0.0f, &r); frames++; if (r.period > 0.0f && r.clarity >= 0.80f) voiced++; }
    }
    printf("pitch detector: white noise taken for a note in %d of %d analyses\n", voiced, frames);
    CHECK(voiced * 100 < frames, "noise voiced %d/%d", voiced, frames);
    vt_pd_init(&p, 70.0f, 1100.0f);
    for (int i = 0; i < 2000; i++) vt_pd_push(&p, 1e-5f * (float)(frand() - 0.5));
    vt_pd_analyse(&p, 0.0f, &r);
    CHECK(r.period == 0.0f, "silence gave period %.1f", r.period);
}

static void test_scale(void)
{
    vt_scale_t s;
    vt_scale_set(&s, 0, 1);                              /* C major */
    CHECK(vt_scale_target(&s, 61.4f) == 62.0f, "C major 61.4");
    vt_scale_set(&s, 0, 1);
    CHECK(vt_scale_target(&s, 60.9f) == 60.0f, "C major 60.9");
    vt_scale_set(&s, 9, 2);                              /* A minor: same notes as C major */
    CHECK(vt_scale_target(&s, 65.8f) == 65.0f && vt_scale_target(&s, 68.2f) == 69.0f, "A minor");
    vt_scale_set(&s, 0, 0);                              /* chromatic, with hold */
    CHECK(vt_scale_target(&s, 60.1f) == 60.0f, "chromatic 60.1");
    CHECK(vt_scale_target(&s, 60.55f) == 60.0f, "held note should stay at 60.55");
    CHECK(vt_scale_target(&s, 60.7f) == 61.0f, "should move at 60.7");
    CHECK(vt_scale_target(&s, 60.45f) == 61.0f, "held note should stay at 60.45");
    int bad = 0;
    for (int sc = 0; sc < VT_NUM_SCALES; sc++)
        for (int key = 0; key < 12; key++) {
            vt_scale_set(&s, key, sc);
            for (float m = 36.0f; m < 96.0f; m += 0.07f) {
                int t = (int)vt_scale_target(&s, m), pc = ((t - key) % 12 + 12) % 12;
                if (!((vt_scale_mask[sc] >> pc) & 1) || fabsf((float)t - m) > 2.2f) bad++;
            }
        }
    CHECK(bad == 0, "%d targets outside the scale or too far away", bad);
    printf("scales: %d scales x 12 keys checked\n", VT_NUM_SCALES);
}

static vt_psola_t ps;
static void test_psola(void)
{
    /* ratio 1 must be a pure delay, whatever period the tracker reports */
    int n = 96000;
    for (int i = 0; i < n; i++) xin[i] = (float)(frand() - 0.5);
    vt_psola_init(&ps);
    for (int i = 0; i < n; i += 32) {
        ps.period = (float)(90.0 + 1300.0 * frand());
        vt_psola_process(&ps, xin + i, xout + i, 32);
    }
    double e = 0.0;
    for (int i = 4000; i < n; i++) { double d = fabs((double)xout[i] - xin[i - VT_PS_DELAY]); if (d > e) e = d; }
    printf("shifter at ratio 1: output = input delayed by %d samples (%.2f ms), worst difference %.1e (%.0f dB)\n",
           VT_PS_DELAY, VT_PS_DELAY / 96.0, e, 20.0 * log10(e / 0.5 + 1e-30));
    CHECK(e < 2e-6, "ratio-1 error %.2e", e);

    static const double fr[] = { 82.41, 110.0, 146.83, 220.0, 329.63, 440.0, 659.26, 880.0 };
    static const double rt[] = { 0.8409, 0.9439, 1.0595, 1.1892 };      /* -3, -1, +1, +3 semitones */
    double wc = 0.0, wl = 0.0, wp = 1.0, wf = 0.0, al = 0.0, af = 0.0;
    n = 76800;
    for (unsigned a = 0; a < sizeof fr / sizeof fr[0]; a++)
        for (unsigned b = 0; b < sizeof rt / sizeof rt[0]; b++) {
            double f = fr[a], r = rt[b], pk;
            constant(f0buf, n, f);
            synth(xin, f0buf, n, 0.3);
            vt_psola_init(&ps);
            ps.period = (float)(FS / f);
            ps.ratio = (float)r;
            vt_psola_process(&ps, xin, xout, n);
            const float *o = xout + 48000, *in = xin + 48000;
            double fo = tone_freq(o, f * r), c = fabs(cents(fo, f * (double)(float)r));
            double lv = 20.0 * log10(rms(o, 24000) / rms(in, 24000));
            double T = FS / (f * r);
            acf_period(o, 8192, T * 0.9, T * 1.1, &pk);
            double cf = fabs(centroid(o, f * r) / centroid(in, f) - 1.0) * 100.0;
            if (c > wc) wc = c;
            if (fabs(lv) > fabs(wl)) wl = lv;
            if (pk < wp) wp = pk;
            al += lv / 32.0;
            /* below 250 Hz the harmonics are close enough together to show where the vowel's resonances are */
            if (f < 250.0) { af += cf / 16.0; if (cf > wf) wf = cf; }
            if (c > 1.0 || fabs(lv) > 3.0 || pk < 0.97)
                printf("  %.1f Hz x %.4f: pitch %.2f cents off, level %+.2f dB, periodicity %.4f, vowel moved %.1f %%\n", f, r, c, lv, pk, cf);
        }
    printf("shifter: 32 cases (82-880 Hz, -3..+3 semitones): worst pitch error %.3f cents, periodicity %.4f, level %+.2f dB on average (worst %+.2f)\n", wc, wp, al, wl);
    printf("shifter: vowel colour (centre of the spectrum, notes below 250 Hz) moved %.1f %% on average, %.1f %% at worst; a plain speed change would move it 6-19 %%\n", af, wf);
    CHECK(wc < 1.0, "shifted pitch error %.2f cents", wc);
    CHECK(fabs(al) < 0.5 && fabs(wl) < 3.0, "level change %.2f dB average, %.2f worst", al, wl);
    CHECK(wp > 0.97, "periodicity %.4f", wp);
    CHECK(af < 3.0 && wf < 6.0, "vowel moved %.1f %% average, %.1f %% worst", af, wf);
}

/* pitch of the output every 10 ms between t0 and t1 seconds, in cents relative to fref; returns the number of frames */
static int track(const float *x, double t0, double t1, double fref, double *c, int maxn)
{
    int n = 0;
    double T = FS / fref;
    for (double t = t0; t < t1 && n < maxn; t += 0.010) {
        double pk, p = acf_period(x + (int)(t * FS), (int)(3.0 * T), T * 0.75, T * 1.33, &pk);
        c[n++] = cents(FS / p, fref);
    }
    return n;
}
static void stats(const double *c, int n, double *mean, double *sd, double *maxabs)
{
    double s = 0.0, s2 = 0.0, m = 0.0;
    for (int i = 0; i < n; i++) { s += c[i]; if (fabs(c[i]) > m) m = fabs(c[i]); }
    s /= n;
    for (int i = 0; i < n; i++) s2 += (c[i] - s) * (c[i] - s);
    *mean = s; *sd = sqrt(s2 / n); *maxabs = m;
}

static void test_tuner(void)
{
    static double c[2000];
    double mean, sd, mx;
    int n = 96000 * 2, k;

    /* a steady note sung flat or sharp comes out on the note */
    double worst = 0.0;
    for (int note = 40; note <= 81; note += 4)
        for (int off = -40; off <= 40; off += 80) {
            double f = midi_hz(note + off / 100.0), ft = midi_hz(note);
            constant(f0buf, n, f);
            synth(xin, f0buf, n, 0.3);
            vt_tuner_init(&tn);
            tn.set.speed_ms = 0.0f;
            run_tuner(xin, xout, n);
            double fo = tone_freq(xout + 96000, ft), e = fabs(cents(fo, ft));
            if (e > worst) worst = e;
            if (e > 2.0) printf("  note %d sung %+d cents: output %.2f cents off\n", note, off, e);
        }
    printf("corrector, steady notes 40 cents flat and sharp (82-880 Hz): output within %.2f cents of the note\n", worst);
    CHECK(worst < 2.0, "steady-note error %.2f cents", worst);

    /* vibrato of +-30 cents around a point 20 cents flat of A3 */
    for (int i = 0; i < n; i++) f0buf[i] = 220.0 * pow(2.0, (-20.0 + 30.0 * sin(2.0 * PI * 5.5 * i / FS)) / 1200.0);
    synth(xin, f0buf, n, 0.3);
    k = track(xin, 0.5, 1.8, 220.0, c, 2000);
    stats(c, k, &mean, &sd, &mx);
    printf("vibrato test, input:           mean %+6.1f cents, spread %.1f, worst %.1f\n", mean, sd, mx);
    vt_tuner_init(&tn);
    tn.set.speed_ms = 0.0f;
    run_tuner(xin, xout, n);
    k = track(xout, 0.5, 1.8, 220.0, c, 2000);
    stats(c, k, &mean, &sd, &mx);
    printf("vibrato test, speed 0 (hard):  mean %+6.1f cents, spread %.1f, worst %.1f\n", mean, sd, mx);
    CHECK(fabs(mean) < 3.0 && sd < 6.0, "hard tune: mean %.1f spread %.1f", mean, sd);
    vt_tuner_init(&tn);
    tn.set.speed_ms = 150.0f;
    run_tuner(xin, xout, n);
    k = track(xout, 0.9, 1.8, 220.0, c, 2000);
    stats(c, k, &mean, &sd, &mx);
    printf("vibrato test, speed 150 ms:    mean %+6.1f cents, spread %.1f, worst %.1f (vibrato kept, centre moved onto the note)\n", mean, sd, mx);
    CHECK(fabs(mean) < 6.0 && sd > 12.0, "natural tune: mean %.1f spread %.1f", mean, sd);

    /* a slow slide from C4 to E4 in C major comes out as C, D, E */
    n = 96000 * 3;
    for (int i = 0; i < n; i++) f0buf[i] = midi_hz(60.0 + 4.0 * i / (double)n);
    synth(xin, f0buf, n, 0.3);
    vt_tuner_init(&tn);
    tn.set.scale = 1;
    tn.set.speed_ms = 0.0f;
    run_tuner(xin, xout, n);
    int on = 0, tot = 0;
    for (double t = 0.3; t < 2.9; t += 0.010) {
        double fin = f0buf[(int)(t * FS)], T = FS / fin, pk;
        double p = acf_period(xout + (int)(t * FS), (int)(3.0 * T), T * 0.8, T * 1.25, &pk);
        double m = 69.0 + 12.0 * log2(FS / p / 440.0), best = 99.0;
        static const int ok[3] = { 60, 62, 64 };
        for (int j = 0; j < 3; j++) if (fabs(m - ok[j]) < best) best = fabs(m - ok[j]);
        tot++;
        if (best < 0.10) on++;
    }
    printf("slide C4 to E4 in C major, speed 0: %d of %d measurements within 10 cents of C, D or E\n", on, tot);
    CHECK(on * 100 >= tot * 90, "slide: %d/%d on scale notes", on, tot);

    /* unpitched sound and the 'off' setting pass through untouched */
    n = 96000;
    for (int i = 0; i < n; i++) xin[i] = (float)(0.4 * (frand() - 0.5));
    vt_tuner_init(&tn);
    run_tuner(xin, xout, n);
    double e = 0.0;
    for (int i = 4000; i < n; i++) { double d = fabs((double)xout[i] - xin[i - VT_PS_DELAY]); if (d > e) e = d; }
    printf("noise through the corrector: worst difference from the delayed input %.1e\n", e);
    CHECK(e < 2e-6, "noise changed by %.2e", e);
    constant(f0buf, n, 207.0);
    synth(xin, f0buf, n, 0.3);
    vt_tuner_init(&tn);
    tn.set.enabled = 0;
    run_tuner(xin, xout, n);
    e = 0.0;
    for (int i = 4000; i < n; i++) { double d = fabs((double)xout[i] - xin[i - VT_PS_DELAY]); if (d > e) e = d; }
    printf("correction switched off:     worst difference from the delayed input %.1e\n", e);
    CHECK(e < 2e-6, "disabled changed the signal by %.2e", e);
}

static void wav(const char *path, const float *x, int n)
{
    FILE *f = fopen(path, "wb");
    if (!f) { printf("  cannot write %s\n", path); return; }
    uint32_t sr = 96000, bytes = (uint32_t)n * 2u, v;
    uint16_t s;
    fwrite("RIFF", 1, 4, f); v = 36 + bytes; fwrite(&v, 4, 1, f); fwrite("WAVEfmt ", 1, 8, f);
    v = 16; fwrite(&v, 4, 1, f); s = 1; fwrite(&s, 2, 1, f); fwrite(&s, 2, 1, f);
    fwrite(&sr, 4, 1, f); v = sr * 2; fwrite(&v, 4, 1, f); s = 2; fwrite(&s, 2, 1, f); s = 16; fwrite(&s, 2, 1, f);
    fwrite("data", 1, 4, f); fwrite(&bytes, 4, 1, f);
    for (int i = 0; i < n; i++) {
        double y = x[i] * 32767.0;
        int16_t q = (int16_t)(y > 32767.0 ? 32767.0 : (y < -32767.0 ? -32767.0 : y));
        fwrite(&q, 2, 1, f);
    }
    fclose(f);
}

/* an out-of-tune phrase, before and after, to listen to */
static void demo(const char *dir)
{
    static const int notes[] = { 60, 62, 64, 67, 64, 62, 60, 60 };
    static const double off[] = { -35.0, 28.0, -42.0, 30.0, -25.0, 38.0, -30.0, 22.0 };
    const int nn = 8, len = 52800, n = nn * len;         /* 0.55 s a note */
    char path[512];
    double m = notes[0] + off[0] / 100.0;
    for (int i = 0; i < n; i++) {
        int k = i / len, j = i % len;
        double target = notes[k] + off[k] / 100.0;
        m += (target - m) / 2400.0;                      /* glide between notes */
        double vib = 0.18 * sin(2.0 * PI * 5.3 * i / FS) * (j > 14400 ? 1.0 : j / 14400.0);
        f0buf[i] = (k == 3 || k == 6) && j < 3840 ? 0.0 : midi_hz(m + vib);
    }
    synth(xin, f0buf, n, 0.35);
    for (int i = 0; i < n; i++) {                        /* fade each note in and out a little, add breath noise */
        int j = i % len;
        double env = j < 2400 ? j / 2400.0 : (j > len - 4800 ? (len - j) / 4800.0 * 0.6 + 0.4 : 1.0);
        xin[i] = (float)(xin[i] * env + 0.002 * (frand() - 0.5));
    }
    snprintf(path, sizeof path, "%s/demo_1_input_out_of_tune.wav", dir);
    wav(path, xin, n);
    vt_tuner_init(&tn);
    tn.set.scale = 1;
    tn.set.speed_ms = 40.0f;
    run_tuner(xin, xout, n);
    snprintf(path, sizeof path, "%s/demo_2_corrected_natural.wav", dir);
    wav(path, xout, n);
    double ein = 0.0, eout = 0.0;
    int cnt = 0;
    for (int k = 0; k < nn; k++) {
        double ft = midi_hz(notes[k]), T = FS / ft, pk, si = 0.0, so = 0.0;
        for (int j = 0; j < 19; j++) {                   /* one vibrato cycle in the settled part of the note */
            int at = k * len + (int)((0.30 + 0.01 * j) * FS);
            double pi = acf_period(xin + at, (int)(3.0 * T), T * 0.8, T * 1.25, &pk);
            double po = acf_period(xout + at + VT_PS_DELAY, (int)(3.0 * T), T * 0.8, T * 1.25, &pk);
            si += cents(FS / pi, ft) / 19.0;
            so += cents(FS / po, ft) / 19.0;
        }
        ein += fabs(si);
        eout += fabs(so);
        cnt++;
    }
    printf("demo phrase (C major, speed 40 ms): notes are %.1f cents out on average before, %.1f cents after\n", ein / cnt, eout / cnt);
    CHECK(eout / cnt < 5.0, "demo phrase average error %.1f cents", eout / cnt);
    vt_tuner_init(&tn);
    tn.set.scale = 1;
    tn.set.speed_ms = 0.0f;
    run_tuner(xin, xout, n);
    snprintf(path, sizeof path, "%s/demo_3_corrected_hard.wav", dir);
    wav(path, xout, n);

    /* rough cost on this computer, for comparison only */
    clock_t t0 = clock();
    vt_tuner_init(&tn);
    for (int rep = 0; rep < 5; rep++) run_tuner(xin, xout, n);
    double sec = (double)(clock() - t0) / CLOCKS_PER_SEC;
    printf("speed on this computer: %.0f times faster than real time\n", 5.0 * n / FS / sec);
}

int main(int argc, char **argv)
{
    test_math();
    test_decim();
    test_detector();
    test_scale();
    test_psola();
    test_tuner();
    demo(argc > 1 ? argv[1] : "test/out");
    printf("\n%d checks, %d failed\n", checks, fails);
    return fails ? 1 : 0;
}
