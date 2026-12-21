/* Drawing for the 128 x 64 display. No hardware access here, so the same code is rendered on a PC by the tests. */
#ifndef SCREEN_H
#define SCREEN_H
#include <stdint.h>

typedef struct {
    uint8_t voiced, enabled, bypass, phantom, clip;
    int note;                          /* note being corrected to (69 = A4) */
    int cents;                         /* how far off the singer is, + = sharp */
    int level_db;                      /* input peak, 0 = full scale */
    int gain_db;                       /* microphone gain */
    const char *item;                  /* bottom line: the setting the knob changes */
} screen_t;

extern uint8_t screen_fb[1024];        /* 8 rows of 128 bytes; bit 0 of each byte is the top pixel of its row */
extern volatile uint8_t screen_changed;

void screen_clear(void);
void screen_box(int x, int y, int w, int h, int on);
int  screen_text(int x, int y, const char *s, int scale, int on);       /* returns the x after the text */
void screen_draw(const screen_t *s);
char *put_s(char *p, const char *s);
char *put_i(char *p, int v);

#endif
