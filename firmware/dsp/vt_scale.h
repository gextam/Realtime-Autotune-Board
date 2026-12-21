/* Musical scales: which notes are allowed, and the nearest allowed note to what is being sung. */
#ifndef VT_SCALE_H
#define VT_SCALE_H
#include <stdint.h>

#define VT_NUM_SCALES 9

typedef struct {
    uint8_t key;                       /* 0 = C ... 11 = B */
    uint16_t mask;                     /* bit n set: n semitones above the key note is allowed */
    int note;                          /* note currently held, -1 for none */
} vt_scale_t;

extern const uint16_t vt_scale_mask[VT_NUM_SCALES];
extern const char *const vt_scale_name[VT_NUM_SCALES];
extern const char *const vt_key_name[12];

void  vt_scale_set(vt_scale_t *s, int key, int scale);
float vt_scale_target(vt_scale_t *s, float midi);           /* midi: note number, 69.0 = A4, fractions allowed */

#endif
