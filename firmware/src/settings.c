/* Settings are kept in the last flash sector (bank 2, sector 7, 0x081E0000), away from the program.
 * Each save appends one 32-byte record; the sector is erased only when its 4096 places are used up. */
#include "board.h"
#include "vt_tuner.h"

#define SET_BASE   0x081E0000u
#define SET_SLOTS  4096u
#define SET_MAGIC  0x31545656u         /* "VVT1" */
#define FL_ERRORS  (FLASH_SR_WRPERR | FLASH_SR_PGSERR | FLASH_SR_STRBERR | FLASH_SR_INCERR | FLASH_SR_OPERR)
#define FL_CLEAR   (FLASH_CCR_CLR_EOP | FLASH_CCR_CLR_WRPERR | FLASH_CCR_CLR_PGSERR | FLASH_CCR_CLR_STRBERR \
                    | FLASH_CCR_CLR_INCERR | FLASH_CCR_CLR_OPERR)
extern vt_tuner_t tuner;

_Static_assert(sizeof(settings_t) == 32, "a settings record must be one 32-byte flash word");
static uint32_t next_slot;

static uint32_t checksum(const settings_t *s)
{
    const uint8_t *b = (const uint8_t *)s;
    uint32_t h = 2166136261u;
    for (int i = 0; i < 28; i++) h = (h ^ b[i]) * 16777619u;
    return h;
}

static void defaults(settings_t *s)
{
    for (unsigned i = 0; i < sizeof *s; i++) ((uint8_t *)s)[i] = 0;
    s->magic = SET_MAGIC;
    s->key = 0;                        /* C */
    s->scale = 0;                      /* chromatic */
    s->amount = 100;
    s->gain_db = 30;
    s->speed_ms = 40;
    s->a4_x10 = 4400;
    s->phantom = 0;
    s->line_out = 0;
    s->enabled = 1;
}

static int sane(const settings_t *s)
{
    return s->magic == SET_MAGIC && s->check == checksum(s) && s->key < 12 && s->scale < VT_NUM_SCALES && s->amount <= 100
        && s->gain_db <= 65 && s->speed_ms <= 1000 && s->a4_x10 >= 4150 && s->a4_x10 <= 4660;
}

void settings_load(settings_t *s)
{
    const settings_t *rec = (const settings_t *)SET_BASE, *last = 0;
    uint32_t i;
    for (i = 0; i < SET_SLOTS; i++) {
        const uint32_t *w = (const uint32_t *)&rec[i];
        int blank = 1;
        for (int k = 0; k < 8; k++) if (w[k] != 0xFFFFFFFFu) blank = 0;
        if (blank) break;
        if (sane(&rec[i])) last = &rec[i];
    }
    next_slot = i;
    if (last) *s = *last; else defaults(s);
}

static int flash_wait(void)
{
    while (FLASH->SR2 & (FLASH_SR_QW | FLASH_SR_BSY | FLASH_SR_WBNE)) wdt_feed();
    uint32_t e = FLASH->SR2 & FL_ERRORS;
    FLASH->CCR2 = FL_CLEAR;                                /* clear the error and end-of-operation flags */
    return e ? -1 : 0;
}

int settings_save(settings_t *s)
{
    const settings_t *rec = (const settings_t *)SET_BASE;
    int r = 0;
    s->magic = SET_MAGIC;
    s->check = checksum(s);
    if (next_slot > 0 && next_slot <= SET_SLOTS && memcmp(&rec[next_slot - 1], s, sizeof *s) == 0) return 0;   /* nothing changed */

    if (FLASH->CR2 & FLASH_CR_LOCK) {
        FLASH->KEYR2 = 0x45670123u;
        FLASH->KEYR2 = 0xCDEF89ABu;
    }
    flash_wait();
    if (next_slot >= SET_SLOTS) {
        /* sector full: erase it (takes a second or two; the voice passes through uncorrected meanwhile) */
        tuner.ps.ratio = 1.0f;
        FLASH->CR2 = (FLASH->CR2 & ~(FLASH_CR_SNB | FLASH_CR_PSIZE)) | FLASH_CR_SER | FLASH_CR_PSIZE_1 | (7u << FLASH_CR_SNB_Pos);
        FLASH->CR2 |= FLASH_CR_START;
        r = flash_wait();
        FLASH->CR2 &= ~(FLASH_CR_SER | FLASH_CR_SNB);
        next_slot = 0;
    }
    if (r == 0) {
        volatile uint32_t *dst = (volatile uint32_t *)&rec[next_slot];
        const uint32_t *src = (const uint32_t *)s;
        FLASH->CR2 |= FLASH_CR_PG;
        __ISB();
        __DSB();
        for (int k = 0; k < 8; k++) dst[k] = src[k];
        __ISB();
        __DSB();
        r = flash_wait();
        FLASH->CR2 &= ~FLASH_CR_PG;
        if (r == 0 && memcmp(&rec[next_slot], s, sizeof *s) != 0) r = -1;
        next_slot++;
    }
    FLASH->CR2 |= FLASH_CR_LOCK;
    return r == 0 ? 1 : -1;
}
