/* SSD1306 128 x 64 display on I2C1 (address 0x3C, 370 kHz). Nothing here waits: oled_task() moves one byte at a time,
 * so the pitch tracker in the main loop is never held up. Only rows that changed are sent. If no display answers,
 * the pedal works without it and tries again twice a second. */
#include "board.h"
#include "screen.h"

#define OLED_ADDR 0x3Cu
static const uint8_t init_seq[] = {
    0x00,                              /* commands follow */
    0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x02, 0xA1, 0xC8, 0xDA, 0x12,
    0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF,
};
static uint8_t shadow[1024];           /* what the display is showing */
static uint8_t buf[7 + 128];
static const uint8_t *tx;
static uint32_t left, t_start, t_retry;
static uint8_t busy, failed, ready, sending_init, row, scan;

static void start(const uint8_t *data, uint32_t n)
{
    tx = data;
    left = n;
    busy = 1;
    failed = 0;
    t_start = sys_ms;
    I2C1->CR2 = (OLED_ADDR << 1) | (n << I2C_CR2_NBYTES_Pos) | I2C_CR2_AUTOEND | I2C_CR2_START;
}

void oled_init(void)
{
    RCC->APB1LENR |= RCC_APB1LENR_I2C1EN;
    (void)RCC->APB1LENR;
    I2C1->CR1 = 0;
    I2C1->TIMINGR = 0x9031070Fu;       /* 99.84 MHz clock: 0.8 us high, 1.6 us low */
    I2C1->CR1 = I2C_CR1_PE;
    ready = 0;
    busy = 0;
    t_retry = sys_ms - 400u;
}

void oled_task(void)
{
    if (busy) {
        uint32_t isr = I2C1->ISR;
        if ((isr & I2C_ISR_TXIS) && left) {
            I2C1->TXDR = *tx++;
            left--;
            return;
        }
        if (isr & I2C_ISR_NACKF) {
            I2C1->ICR = I2C_ICR_NACKCF;
            failed = 1;
        }
        if (isr & I2C_ISR_STOPF) {
            I2C1->ICR = I2C_ICR_STOPCF;
            busy = 0;
            if (failed || left) {
                ready = 0;
                t_retry = sys_ms;
            } else if (sending_init) {
                ready = 1;
                for (int i = 0; i < 1024; i++) shadow[i] = (uint8_t)~screen_fb[i];      /* send everything once */
                scan = 1;
            } else {
                for (int i = 0; i < 128; i++) shadow[row * 128 + i] = buf[7 + i];
            }
        } else if ((uint32_t)(sys_ms - t_start) > 50u) {
            I2C1->CR1 = 0;             /* bus stuck: restart the interface */
            spin(100);
            I2C1->CR1 = I2C_CR1_PE;
            busy = 0;
            ready = 0;
            t_retry = sys_ms;
        }
        return;
    }
    if (!ready) {
        if ((uint32_t)(sys_ms - t_retry) >= 500u) {
            sending_init = 1;
            start(init_seq, sizeof init_seq);
        }
        return;
    }
    if (screen_changed) { screen_changed = 0; scan = 1; }
    if (!scan) return;
    for (int k = 0; k < 8; k++) {
        int r = (row + 1 + k) & 7, diff = 0;
        for (int i = 0; i < 128 && !diff; i++) diff = shadow[r * 128 + i] != screen_fb[r * 128 + i];
        if (!diff) continue;
        row = (uint8_t)r;
        buf[0] = 0x80; buf[1] = (uint8_t)(0xB0 | r);       /* row address */
        buf[2] = 0x80; buf[3] = 0x00;                      /* column 0 */
        buf[4] = 0x80; buf[5] = 0x10;
        buf[6] = 0x40;                                     /* pixel data follows */
        for (int i = 0; i < 128; i++) buf[7 + i] = screen_fb[r * 128 + i];
        sending_init = 0;
        start(buf, sizeof buf);
        return;
    }
    scan = 0;
}
