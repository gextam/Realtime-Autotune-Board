#include "vt_scale.h"
#include "vt_math.h"

#define N(x) (1u << (x))
const uint16_t vt_scale_mask[VT_NUM_SCALES] = {
    0x0fff,                                                             /* chromatic */
    N(0) | N(2) | N(4) | N(5) | N(7) | N(9) | N(11),                    /* major */
    N(0) | N(2) | N(3) | N(5) | N(7) | N(8) | N(10),                    /* natural minor */
    N(0) | N(2) | N(3) | N(5) | N(7) | N(8) | N(11),                    /* harmonic minor */
    N(0) | N(2) | N(4) | N(7) | N(9),                                   /* major pentatonic */
    N(0) | N(3) | N(5) | N(7) | N(10),                                  /* minor pentatonic */
    N(0) | N(3) | N(5) | N(6) | N(7) | N(10),                           /* blues */
    N(0) | N(2) | N(3) | N(5) | N(7) | N(9) | N(10),                    /* dorian */
    N(0) | N(2) | N(4) | N(5) | N(7) | N(9) | N(10),                    /* mixolydian */
};
const char *const vt_scale_name[VT_NUM_SCALES] = {
    "Chromatic", "Major", "Minor", "Harm minor", "Maj penta", "Min penta", "Blues", "Dorian", "Mixolydian",
};
const char *const vt_key_name[12] = { "C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B" };

#define VT_HYST 0.15f                  /* semitones a held note is favoured by, so it does not flutter between two notes */

static int allowed(const vt_scale_t *s, int n)
{
    int pc = (n - (int)s->key) % 12;
    if (pc < 0) pc += 12;
    return (s->mask >> pc) & 1;
}

void vt_scale_set(vt_scale_t *s, int key, int scale)
{
    s->key = (uint8_t)(((key % 12) + 12) % 12);
    s->mask = vt_scale_mask[scale >= 0 && scale < VT_NUM_SCALES ? scale : 0];
    s->note = -1;
}

float vt_scale_target(vt_scale_t *s, float midi)
{
    int base = (int)midi;
    if ((float)base > midi) base--;
    int best = -1000;
    float bd = 1e9f;
    for (int n = base - 6; n <= base + 7; n++) {
        if (!allowed(s, n)) continue;
        float d = vt_absf(midi - (float)n);
        if (d < bd) { bd = d; best = n; }
    }
    if (best == -1000) return midi;
    if (s->note >= 0 && allowed(s, s->note) && vt_absf(midi - (float)s->note) <= bd + VT_HYST) best = s->note;
    s->note = best;
    return (float)best;
}
