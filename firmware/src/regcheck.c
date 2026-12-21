/* Compile-time cross-check of the register field values written as numbers elsewhere in src/ against the names
 * in ST's header. This file produces no code: if a value is wrong, the build stops here. */
#include "board.h"

#define SAME(a, b) _Static_assert((a) == (b), #a " is not " #b)

/* system.c: clock tree */
SAME(2u << RCC_PLLCKSELR_PLLSRC_Pos, RCC_PLLCKSELR_PLLSRC_HSE);          /* PLL input = external clock */
SAME(2u << RCC_PLLCFGR_PLL1RGE_Pos, RCC_PLLCFGR_PLL1RGE_2);              /* PLL input range 4-8 MHz */
SAME(3u << RCC_CFGR_SW_Pos, RCC_CFGR_SW_PLL1);
SAME(3u << RCC_CFGR_SWS_Pos, RCC_CFGR_SWS_PLL1);
SAME(8u << RCC_D1CFGR_HPRE_Pos, RCC_D1CFGR_HPRE_DIV2);
SAME(4u << RCC_D1CFGR_D1PPRE_Pos, RCC_D1CFGR_D1PPRE_DIV2);
SAME(4u << RCC_D2CFGR_D2PPRE1_Pos, RCC_D2CFGR_D2PPRE1_DIV2);
SAME(4u << RCC_D2CFGR_D2PPRE2_Pos, RCC_D2CFGR_D2PPRE2_DIV2);
SAME(4u << RCC_D3CFGR_D3PPRE_Pos, RCC_D3CFGR_D3PPRE_DIV2);
SAME(4u << FLASH_ACR_LATENCY_Pos, FLASH_ACR_LATENCY_4WS);
SAME(2u << FLASH_ACR_WRHIGHFREQ_Pos, FLASH_ACR_WRHIGHFREQ_1);
SAME(PWR_D3CR_VOS, PWR_D3CR_VOS_0 | PWR_D3CR_VOS_1);                     /* both bits = scale 1 */
SAME(HSE_HZ / 3u * 195u / 2u, CPU_HZ);
SAME(CPU_HZ / 4u, PCLK1_HZ);

/* audio.c: audio port */
SAME(2u << SAI_xCR1_MODE_Pos, SAI_xCR1_MODE_1);                          /* slave transmitter */
SAME(3u << SAI_xCR1_MODE_Pos, SAI_xCR1_MODE_0 | SAI_xCR1_MODE_1);        /* slave receiver */
SAME(6u << SAI_xCR1_DS_Pos, SAI_xCR1_DS_1 | SAI_xCR1_DS_2);              /* 24-bit data */
SAME(1u << SAI_xCR1_SYNCEN_Pos, SAI_xCR1_SYNCEN_0);                      /* locked to the other block */
SAME(2u << SAI_xCR2_FTH_Pos, SAI_xCR2_FTH_1);                            /* FIFO threshold one half */
SAME(2u << SAI_xSLOTR_SLOTSZ_Pos, SAI_xSLOTR_SLOTSZ_1);                  /* 32-bit slots */
SAME(DMA1_Stream1_IRQn, 12);

/* settings.c: flash */
SAME(0x081E0000u, FLASH_BANK2_BASE + 7u * FLASH_SECTOR_SIZE);            /* bank 2, sector 7 */
SAME(7u << FLASH_CR_SNB_Pos, FLASH_CR_SNB_0 | FLASH_CR_SNB_1 | FLASH_CR_SNB_2);

/* startup.c: the vector table has room for every interrupt of this processor */
SAME(WAKEUP_PIN_IRQn, 149);
