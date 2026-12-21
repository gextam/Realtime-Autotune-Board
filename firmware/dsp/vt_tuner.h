/* The complete pitch corrector: detector + scale + shifter, with the settings the user can change. */
#ifndef VT_TUNER_H
#define VT_TUNER_H
#include <stdint.h>
#include "vt_pitch.h"
#include "vt_psola.h"
#include "vt_scale.h"

typedef struct {
    volatile uint8_t key;              /* 0 = C ... 11 = B */
    volatile uint8_t scale;            /* index into vt_scale_name */
    volatile uint8_t enabled;          /* 0: pass the voice through untouched (same delay) */
    volatile float speed_ms;           /* time to reach the note: 0 = instant (hard, robotic), 50-150 = natural */
    volatile float amount;             /* 0..1: how much of the error is removed */
    volatile float a4;                 /* tuning reference, Hz */
} vt_settings_t;

typedef struct {
    vt_settings_t set;
    vt_decim_t dec;
    vt_pd_t pd;
    vt_psola_t ps;
    vt_scale_t sc;
    uint8_t cur_key, cur_scale;
    float track;                       /* period of the note being followed (24 kHz samples), 0 for none */
    int agree, recheck, hang;
    float corr;                        /* correction being applied, semitones */
    /* for the display and the lamps */
    volatile float midi_in;            /* note being sung, 69.0 = A4 */
    volatile float cents_off;          /* how far the singer is from the target note */
    volatile float ratio;              /* pitch ratio being applied */
    volatile float peak;               /* input peak since last read, 1.0 = full scale */
    volatile int note;                 /* target note number */
    volatile uint8_t voiced;
} vt_tuner_t;

void vt_tuner_init(vt_tuner_t *t);
void vt_tuner_audio(vt_tuner_t *t, const float *in, float *out, int n);     /* audio interrupt, 96 kHz mono */
int  vt_tuner_poll(vt_tuner_t *t);                                           /* main loop: returns 1 if it did an analysis */

#endif
