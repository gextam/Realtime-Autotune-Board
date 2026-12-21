/* Pitch detection: 96 kHz -> 24 kHz decimator, then the McLeod normalised square difference method. */
#ifndef VT_PITCH_H
#define VT_PITCH_H
#include <stdint.h>

#define VT_FS           96000.0f
#define VT_DECIM        4              /* analysis runs at 24 kHz */
#define VT_DECIM_TAPS   32             /* power of two */
#define VT_PD_RING      2048           /* power of two */
#define VT_PD_WIN       720            /* 30 ms: two periods of the lowest note */
#define VT_PD_MAXLAG    352            /* 68 Hz */
#define VT_PD_HOP       144            /* a new estimate every 6 ms */
#define VT_PD_HOP_MS    6.0f
#define VT_PD_FIRST     0.95f          /* a shorter period wins if its peak is this fraction of the highest */
#define VT_PD_FOLLOW    0.93f          /* below this clarity a followed note is searched for afresh */

typedef struct {
    float hist[VT_DECIM_TAPS];
    uint32_t pos, phase;
    float hp_x1, hp_y1;
} vt_decim_t;

typedef struct {
    float ring[VT_PD_RING];
    volatile uint32_t w;               /* samples written (audio interrupt) */
    uint32_t done;                     /* value of w at the last analysis (main loop) */
    int minlag, maxlag;
    float gate;                        /* RMS below this is silence */
    float x[VT_PD_WIN];
    float nsdf[VT_PD_MAXLAG + 2];
} vt_pd_t;

typedef struct {
    float period;                      /* in 24 kHz samples, 0 when nothing periodic was found */
    float clarity;                     /* 0..1, how periodic the signal is */
    float rms;
} vt_pd_result_t;

void vt_decim_init(vt_decim_t *d);
int  vt_decim_push(vt_decim_t *d, float x, float *y);       /* returns 1 when y holds a new 24 kHz sample */

void vt_pd_init(vt_pd_t *p, float fmin, float fmax);
static inline void vt_pd_push(vt_pd_t *p, float x) { uint32_t w = p->w; p->ring[w & (VT_PD_RING - 1)] = x; p->w = w + 1; }
static inline int  vt_pd_due(const vt_pd_t *p) { return (uint32_t)(p->w - p->done) >= VT_PD_HOP; }
/* hint: the period found last time, or 0 when no note is being followed */
void vt_pd_analyse(vt_pd_t *p, float hint, vt_pd_result_t *r);
void vt_pd_recheck(vt_pd_t *p, vt_pd_result_t *r);          /* whole-range search on the samples of the last analysis */

#endif
