/* Pitch shifter: pitch-synchronous overlap-add in the time domain.
 *
 * The voice is cut into overlapping grains two periods long. Playing the grains closer together raises the pitch,
 * further apart lowers it; each grain keeps its own shape, so the character (formants) of the voice is unchanged.
 * Grains are evaluated sample by sample, so the shifter needs only half a period of look-ahead: 7.4 ms fixed delay.
 * With a ratio of exactly 1 the output is the delayed input (the difference is below -120 dB).
 */
#ifndef VT_PSOLA_H
#define VT_PSOLA_H
#include <stdint.h>

#define VT_PS_RING    4096             /* power of two */
#define VT_PS_TMAX    1412.0f          /* longest period handled: 68 Hz at 96 kHz */
#define VT_PS_TMIN    80.0f            /* shortest: 1200 Hz */
#define VT_PS_DELAY   709              /* TMAX / 2 + 3 samples */
#define VT_PS_GRAINS  8
#define VT_WIN_N      512

typedef struct {
    float pos;                         /* samples since the grain centre (negative while fading in) */
    float inv_l, inv_r;                /* 1 / length of the fade-in and of the fade-out */
    float g_l, g_r;                    /* gain of each half */
    float c[4];                        /* interpolation weights for the fractional read position */
    int32_t io;                        /* whole samples between where the grain is read and where it is played */
    int active;
} vt_grain_t;

typedef struct {
    float in[VT_PS_RING];
    uint32_t w;                        /* ring write index */
    double now;                        /* time of the newest input sample, in samples */
    double syn;                        /* output time of the next grain centre */
    double ana;                        /* input time the previous grain was centred on */
    float prev_t, prev_g;
    volatile float period;             /* period of the voice in samples, set by the pitch tracker */
    volatile float ratio;              /* wanted pitch / sung pitch, set by the pitch tracker */
    vt_grain_t g[VT_PS_GRAINS];
} vt_psola_t;

void vt_psola_init(vt_psola_t *p);
void vt_psola_process(vt_psola_t *p, const float *in, float *out, int n);

#endif
