/* VT-1 vocal tuner pedal firmware. The audio interrupt (audio.c) shifts the pitch; this loop works out which pitch. */
#include "board.h"
#include "vt_tuner.h"

extern vt_tuner_t tuner;

int main(void)
{
    sys_init();                        /* outputs come up safe: converters in reset, DAC muted, relays in wire bypass */
    oled_init();
    audio_init();
    delay_ms(20);                      /* master clock is running: let the converters out of reset */
    PIN_HI(ADC_RST_PORT, ADC_RST_PIN);
    PIN_HI(DAC_RST_PORT, DAC_RST_PIN);
    delay_ms(300);                     /* ADC start-up and settling */
    audio_start();
    delay_ms(50);
    PIN_LO(DAC_MUTE_PORT, DAC_MUTE_PIN);
    ui_init();                         /* loads the saved settings, engages the relays, fades the sound in */

    uint32_t last = sys_ms;
    for (;;) {
        vt_tuner_poll(&tuner);         /* a pitch analysis every 6 ms */
        oled_task();
        if (sys_ms != last) {
            last++;
            ui_tick();
        }
        wdt_feed();
    }
}
