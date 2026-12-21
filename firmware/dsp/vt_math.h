/* Small maths helpers so the signal code needs no C library on the target. */
#ifndef VT_MATH_H
#define VT_MATH_H
#include <stdint.h>

static inline float vt_absf(float x) { return x < 0.0f ? -x : x; }
static inline float vt_clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }
static inline float vt_sqrtf(float x) { return __builtin_sqrtf(x); }      /* one FPU instruction on the Cortex-M7 */

/* log2(x) for x > 0, error about 1e-6 (0.001 cent of pitch) */
static inline float vt_log2f(float x)
{
    union { float f; uint32_t u; } v;
    v.f = x;
    int e = (int)((v.u >> 23) & 0xffu) - 127;
    v.u = (v.u & 0x007fffffu) | 0x3f800000u;          /* mantissa in [1, 2) */
    float m = v.f;
    if (m > 1.41421356f) { m *= 0.5f; e++; }          /* now [0.707, 1.414) */
    float z = (m - 1.0f) / (m + 1.0f);
    float z2 = z * z;
    return (float)e + z * (2.88539008f + z2 * (0.96179669f + z2 * (0.57707802f + z2 * 0.41219859f)));
}

/* 2^x for -100 < x < 100, relative error below 2e-5 (0.03 cent of pitch) */
static inline float vt_exp2f(float x)
{
    int i = (int)x;
    if ((float)i > x) i--;                            /* floor */
    float y = (x - (float)i) * 0.69314718f;
    float p = 1.0f + y * (1.0f + y * (0.5f + y * (0.16666667f + y * (0.041666667f + y * (0.0083333333f + y * 0.0013888889f)))));
    union { float f; uint32_t u; } v;
    v.u = (uint32_t)(i + 127) << 23;
    return p * v.f;
}

#endif
