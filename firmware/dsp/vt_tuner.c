#include "vt_tuner.h"
#include "vt_math.h"

#define VT_CLARITY   0.80f             /* below this the sound is treated as unpitched (consonants, breath, noise) */
#define VT_HANG      5                 /* analyses (30 ms) a note is held through a short dropout */
#define VT_RECHECK   8                 /* every 8th analysis (48 ms) the whole pitch range is searched again */

void vt_tuner_init(vt_tuner_t *t)
{
    t->set.key = 0;
    t->set.scale = 0;
    t->set.enabled = 1;
    t->set.speed_ms = 40.0f;
    t->set.amount = 1.0f;
    t->set.a4 = 440.0f;
    vt_decim_init(&t->dec);
    vt_pd_init(&t->pd, 70.0f, 1100.0f);
    vt_psola_init(&t->ps);
    t->cur_key = 0;
    t->cur_scale = 0;
    vt_scale_set(&t->sc, 0, 0);
    t->track = 0.0f;
    t->agree = 0;
    t->recheck = 0;
    t->hang = 0;
    t->corr = 0.0f;
    t->midi_in = 0.0f;
    t->cents_off = 0.0f;
    t->ratio = 1.0f;
    t->peak = 0.0f;
    t->note = -1;
    t->voiced = 0;
}

void vt_tuner_audio(vt_tuner_t *t, const float *in, float *out, int n)
{
    float pk = t->peak, y;
    for (int i = 0; i < n; i++) {
        float a = vt_absf(in[i]);
        if (a > pk) pk = a;
        if (vt_decim_push(&t->dec, in[i], &y)) vt_pd_push(&t->pd, y);
    }
    t->peak = pk;
    vt_psola_process(&t->ps, in, out, n);
}

int vt_tuner_poll(vt_tuner_t *t)
{
    if (!vt_pd_due(&t->pd)) return 0;
    if (t->set.key != t->cur_key || t->set.scale != t->cur_scale) {
        t->cur_key = t->set.key;
        t->cur_scale = t->set.scale;
        vt_scale_set(&t->sc, t->cur_key, t->cur_scale);
    }
    vt_pd_result_t r;
    vt_pd_analyse(&t->pd, t->track, &r);
    int ok = r.period > 0.0f && r.clarity >= VT_CLARITY;
    if (ok && t->track > 0.0f && ++t->recheck >= VT_RECHECK) {
        /* now and then search the whole range again, in case the note being followed is an octave out */
        vt_pd_result_t f;
        t->recheck = 0;
        vt_pd_recheck(&t->pd, &f);
        if (f.period > 0.0f && f.clarity >= VT_CLARITY && (f.period < 0.8f * r.period || f.period > 1.25f * r.period)) r = f;
    }
    if (ok) {
        /* a note counts once two analyses in a row agree: one stray reading changes nothing */
        int near = t->track > 0.0f && r.period > 0.8f * t->track && r.period < 1.25f * t->track;
        t->agree = near ? t->agree + 1 : 1;
        if (!near) t->recheck = VT_RECHECK - 4;         /* new note: first whole-range check once the window is full of it */
        t->track = r.period;
    } else {
        t->agree = 0;
        t->track = 0.0f;
        t->recheck = 0;
    }
    if (ok && t->agree >= 2) {
        float lp = vt_log2f(r.period);
        float midi = 69.0f + 12.0f * (vt_log2f(VT_FS / t->set.a4) - 2.0f - lp);
        float target = vt_scale_target(&t->sc, midi);
        float want = t->set.enabled ? (target - midi) * vt_clampf(t->set.amount, 0.0f, 1.0f) : 0.0f;
        float sp = t->set.speed_ms;
        float alpha = sp < 1.0f ? 1.0f : 1.0f - vt_exp2f(-1.442695f * VT_PD_HOP_MS / sp);
        t->corr += alpha * (want - t->corr);
        /* While a note is being corrected the ratio is never snapped to exactly 1: that would move the shifter off
         * its period grid for one grain. Exactly 1 (pure delay) is used when correction is off or nothing is sung. */
        if (!t->set.enabled && vt_absf(t->corr) < 0.002f) t->corr = 0.0f;
        float ratio = t->corr == 0.0f ? 1.0f : vt_clampf(vt_exp2f(t->corr / 12.0f), 0.7f, 1.42f);
        t->ps.period = r.period * (float)VT_DECIM;
        t->ps.ratio = ratio;
        t->ratio = ratio;
        t->midi_in = midi;
        t->cents_off = (midi - target) * 100.0f;
        t->note = (int)target;
        t->voiced = 1;
        t->hang = VT_HANG;
    } else if (t->hang > 0) {
        t->hang--;                     /* keep going through a short gap */
    } else {
        t->ps.ratio = 1.0f;            /* unpitched sound passes through unchanged */
        t->ratio = 1.0f;
        t->corr = 0.0f;
        t->voiced = 0;
    }
    return 1;
}
