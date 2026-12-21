/* PGA2500 microphone preamplifier: one 16-bit control word, most significant bit first.
 * Bit 15 DC servo (0 = on), 14 common-mode servo (1 = on), 12 overload level, 11-8 spare outputs,
 * 5-0 gain N: 0 = 0 dB, 1..56 = (9 + N) dB. Data is taken on the rising clock edge, latched when CS rises. */
#include "board.h"

void pga_set_gain(int db)
{
    uint32_t n = db < 10 ? 0u : (uint32_t)((db > 65 ? 65 : db) - 9);
    uint32_t word = (1u << 14) | n;
    PIN_LO(PGA_PORT, PGA_SCLK_PIN);
    PIN_LO(PGA_PORT, PGA_CS_PIN);
    spin(200);
    for (int i = 15; i >= 0; i--) {
        if ((word >> i) & 1u) PIN_HI(PGA_PORT, PGA_SDI_PIN); else PIN_LO(PGA_PORT, PGA_SDI_PIN);
        spin(200);
        PIN_HI(PGA_PORT, PGA_SCLK_PIN);
        spin(200);
        PIN_LO(PGA_PORT, PGA_SCLK_PIN);
    }
    spin(200);
    PIN_HI(PGA_PORT, PGA_CS_PIN);
    PIN_LO(PGA_PORT, PGA_SDI_PIN);
}
