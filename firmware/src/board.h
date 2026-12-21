/* VT-1 vocal tuner pedal: board definitions for the STM32H743VIT6 (U17). Pin names follow kicad/mcu.kicad_sch. */
#ifndef BOARD_H
#define BOARD_H
#include <stdint.h>
#include <stddef.h>
#include "stm32h7xx.h"                 /* ST CMSIS device header, see firmware/README.md */

#define HSE_HZ        12288000u        /* Y1: also the master clock of the ADC and DAC */
#define CPU_HZ        399360000u       /* HSE / 3 x 195 / 2 */
#define PCLK1_HZ      99840000u
#define AUDIO_BLOCK   32               /* frames per audio interrupt: 0.33 ms at 96 kHz */
#define OUT_POLARITY  1.0f             /* set to -1.0f if a polarity test shows the processed path is inverted */
#define ENC_DIR       1                /* set to -1 if the knob counts backwards */
#define USE_WATCHDOG  1                /* set to 0 while single-stepping with a debugger */

#define PIN_HI(port, n)  ((port)->BSRR = 1u << (n))
#define PIN_LO(port, n)  ((port)->BSRR = 1u << ((n) + 16))
#define PIN_IN(port, n)  (((port)->IDR >> (n)) & 1u)

/* converters */
#define ADC_RST_PORT   GPIOB
#define ADC_RST_PIN    0               /* high = run */
#define ADC_FS0_PORT   GPIOB
#define ADC_FS0_PIN    1               /* high = 96 kHz (master clock / 128), low = 48 kHz */
#define DAC_RST_PORT   GPIOB
#define DAC_RST_PIN    2               /* high = run */
#define DAC_MUTE_PORT  GPIOE
#define DAC_MUTE_PIN   7               /* high = muted */
#define DAC_CHSL_PORT  GPIOE
#define DAC_CHSL_PIN   8               /* not used in stereo mode */
#define ADC_OVF_PORT   GPIOC           /* PC0, PC1: high = converter overflow */
/* microphone preamplifier PGA2500 */
#define PGA_PORT       GPIOE
#define PGA_OVR_PIN    10
#define PGA_CS_PIN     11
#define PGA_SCLK_PIN   12
#define PGA_SDI_PIN    14
/* panel */
#define LED_PORT       GPIOD
#define LED_FLAT_PIN   8
#define LED_TUNE_PIN   9
#define LED_SHARP_PIN  10
#define LED_ACTIVE_PIN 14
#define LED_CLIP_PIN   15
#define ENC_SW_PORT    GPIOD
#define ENC_SW_PIN     11              /* low = pressed */
#define FOOTSW_PORT    GPIOC
#define FOOTSW_PIN     6               /* low = pressed */
/* power and relays */
#define PH_EN_PORT     GPIOC
#define PH_EN_PIN      7               /* high = 48 V phantom on */
#define RLY_BYP_PORT   GPIOC
#define RLY_BYP_PIN    9               /* high = signal goes through the pedal; low or unpowered = wire bypass */
#define RLY_LVL_PORT   GPIOA
#define RLY_LVL_PIN    8               /* high = line-level output; low = microphone level */

/* rt.c */
int memcmp(const void *a, const void *b, size_t n);

/* system.c */
extern volatile uint32_t sys_ms;
void sys_init(void);
void delay_ms(uint32_t ms);
void spin(uint32_t n);                 /* a few nanoseconds per count */
void wdt_feed(void);
void fault_stop(void);

/* audio.c */
extern volatile uint32_t audio_blocks, audio_late, audio_errors, audio_cycles_avg, audio_cycles_max;
void audio_init(void);
void audio_start(void);
void audio_check(void);                /* call a few times a second: restarts the audio port after a clock fault */
void audio_mute(int on);               /* fades the processed signal out or in over 5 ms */

/* pga2500.c */
void pga_set_gain(int db);             /* 0, or 10..65 dB */

/* oled.c */
void oled_init(void);
void oled_task(void);                  /* call continuously: sends changed display rows, never blocks */

/* settings.c */
typedef struct {
    uint32_t magic;
    uint8_t key, scale, amount, gain_db;
    uint16_t speed_ms, a4_x10;
    uint8_t phantom, line_out, enabled, spare;
    uint32_t pad[3];
    uint32_t check;
} settings_t;                          /* 32 bytes: one flash word */
void settings_load(settings_t *s);
int  settings_save(settings_t *s);

/* ui.c */
void ui_init(void);
void ui_tick(void);                    /* call once a millisecond from the main loop */

#endif
