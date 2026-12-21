/* Clocks, pins, millisecond tick, watchdog, fault stop. */
#include "board.h"

volatile uint32_t sys_ms;
void SysTick_Handler(void) { sys_ms++; }

void spin(uint32_t n) { while (n--) __NOP(); }
void delay_ms(uint32_t ms)
{
    uint32_t t0 = sys_ms;
    while ((uint32_t)(sys_ms - t0) < ms) wdt_feed();
}

void wdt_feed(void)
{
#if USE_WATCHDOG
    IWDG1->KR = 0xAAAA;
#endif
}

/* mode: 0 input, 1 output, 2 alternate function; pull: 0 none, 1 up, 2 down; speed: 0 low .. 3 very high */
static void pin(GPIO_TypeDef *p, int n, uint32_t mode, uint32_t af, uint32_t opendrain, uint32_t pull, uint32_t speed)
{
    p->OTYPER = (p->OTYPER & ~(1u << n)) | (opendrain << n);
    p->OSPEEDR = (p->OSPEEDR & ~(3u << (2 * n))) | (speed << (2 * n));
    p->PUPDR = (p->PUPDR & ~(3u << (2 * n))) | (pull << (2 * n));
    p->AFR[n >> 3] = (p->AFR[n >> 3] & ~(0xFu << (4 * (n & 7)))) | (af << (4 * (n & 7)));
    p->MODER = (p->MODER & ~(3u << (2 * n))) | (mode << (2 * n));
}

static void clock_init(void)
{
    /* core regulator: internal LDO, then the highest standard voltage scale, needed above 300 MHz */
    PWR->CR3 = (PWR->CR3 & ~(PWR_CR3_SCUEN | PWR_CR3_BYPASS)) | PWR_CR3_LDOEN;
    while (!(PWR->CSR1 & PWR_CSR1_ACTVOSRDY)) { }
    PWR->D3CR |= PWR_D3CR_VOS;                              /* VOS = 11: scale 1 */
    while (!(PWR->D3CR & PWR_D3CR_VOSRDY)) { }

    /* 12.288 MHz from the audio oscillator Y1 arrives on PH0 as a logic signal */
    RCC->CR |= RCC_CR_HSEBYP;
    RCC->CR |= RCC_CR_HSEON;
    while (!(RCC->CR & RCC_CR_HSERDY)) { }

    /* PLL1: 12.288 MHz / 3 = 4.096 MHz, x 195 = 798.72 MHz, / 2 = 399.36 MHz for the core, / 8 for the audio port */
    RCC->PLLCKSELR = (RCC->PLLCKSELR & ~(RCC_PLLCKSELR_PLLSRC | RCC_PLLCKSELR_DIVM1))
                   | (2u << RCC_PLLCKSELR_PLLSRC_Pos) | (3u << RCC_PLLCKSELR_DIVM1_Pos);
    RCC->PLLCFGR = (RCC->PLLCFGR & ~(RCC_PLLCFGR_PLL1FRACEN | RCC_PLLCFGR_PLL1VCOSEL | RCC_PLLCFGR_PLL1RGE))
                 | (2u << RCC_PLLCFGR_PLL1RGE_Pos) | RCC_PLLCFGR_DIVP1EN | RCC_PLLCFGR_DIVQ1EN;
    RCC->PLL1DIVR = ((195u - 1u) << RCC_PLL1DIVR_N1_Pos) | ((2u - 1u) << RCC_PLL1DIVR_P1_Pos)
                  | ((8u - 1u) << RCC_PLL1DIVR_Q1_Pos) | ((2u - 1u) << RCC_PLL1DIVR_R1_Pos);
    RCC->CR |= RCC_CR_PLL1ON;
    while (!(RCC->CR & RCC_CR_PLL1RDY)) { }

    /* flash wait states for a 200 MHz bus, then the bus dividers: core 399.36, buses 199.68, peripherals 99.84 MHz */
    FLASH->ACR = (4u << FLASH_ACR_LATENCY_Pos) | (2u << FLASH_ACR_WRHIGHFREQ_Pos);
    while ((FLASH->ACR & FLASH_ACR_LATENCY) != (4u << FLASH_ACR_LATENCY_Pos)) { }
    RCC->D1CFGR = (8u << RCC_D1CFGR_HPRE_Pos) | (4u << RCC_D1CFGR_D1PPRE_Pos);
    RCC->D2CFGR = (4u << RCC_D2CFGR_D2PPRE1_Pos) | (4u << RCC_D2CFGR_D2PPRE2_Pos);
    RCC->D3CFGR = (4u << RCC_D3CFGR_D3PPRE_Pos);
    RCC->CFGR = (RCC->CFGR & ~RCC_CFGR_SW) | (3u << RCC_CFGR_SW_Pos);
    while ((RCC->CFGR & RCC_CFGR_SWS) != (3u << RCC_CFGR_SWS_Pos)) { }
}

void sys_init(void)
{
    clock_init();
    SCB_EnableICache();
    /* cycle counter, used to measure how long the audio interrupt takes */
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->LAR = 0xC5ACCE55;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;

    RCC->AHB4ENR |= RCC_AHB4ENR_GPIOAEN | RCC_AHB4ENR_GPIOBEN | RCC_AHB4ENR_GPIOCEN | RCC_AHB4ENR_GPIODEN
                  | RCC_AHB4ENR_GPIOEEN | RCC_AHB4ENR_GPIOHEN;
    (void)RCC->AHB4ENR;

    /* outputs: set the safe level first, then make the pin an output */
    PIN_LO(ADC_RST_PORT, ADC_RST_PIN);   pin(ADC_RST_PORT, ADC_RST_PIN, 1, 0, 0, 0, 0);
    PIN_HI(ADC_FS0_PORT, ADC_FS0_PIN);   pin(ADC_FS0_PORT, ADC_FS0_PIN, 1, 0, 0, 0, 0);
    PIN_LO(DAC_RST_PORT, DAC_RST_PIN);   pin(DAC_RST_PORT, DAC_RST_PIN, 1, 0, 0, 0, 0);
    PIN_HI(DAC_MUTE_PORT, DAC_MUTE_PIN); pin(DAC_MUTE_PORT, DAC_MUTE_PIN, 1, 0, 0, 0, 0);
    PIN_LO(DAC_CHSL_PORT, DAC_CHSL_PIN); pin(DAC_CHSL_PORT, DAC_CHSL_PIN, 1, 0, 0, 0, 0);
    PIN_HI(PGA_PORT, PGA_CS_PIN);        pin(PGA_PORT, PGA_CS_PIN, 1, 0, 0, 0, 0);
    PIN_LO(PGA_PORT, PGA_SCLK_PIN);      pin(PGA_PORT, PGA_SCLK_PIN, 1, 0, 0, 0, 0);
    PIN_LO(PGA_PORT, PGA_SDI_PIN);       pin(PGA_PORT, PGA_SDI_PIN, 1, 0, 0, 0, 0);
    PIN_LO(PH_EN_PORT, PH_EN_PIN);       pin(PH_EN_PORT, PH_EN_PIN, 1, 0, 0, 0, 0);
    PIN_LO(RLY_BYP_PORT, RLY_BYP_PIN);   pin(RLY_BYP_PORT, RLY_BYP_PIN, 1, 0, 0, 0, 0);
    PIN_LO(RLY_LVL_PORT, RLY_LVL_PIN);   pin(RLY_LVL_PORT, RLY_LVL_PIN, 1, 0, 0, 0, 0);
    static const uint8_t leds[5] = { LED_FLAT_PIN, LED_TUNE_PIN, LED_SHARP_PIN, LED_ACTIVE_PIN, LED_CLIP_PIN };
    for (int i = 0; i < 5; i++) { PIN_LO(LED_PORT, leds[i]); pin(LED_PORT, leds[i], 1, 0, 0, 0, 0); }
    /* inputs (pull-ups and debounce capacitors are on the board) */
    pin(ENC_SW_PORT, ENC_SW_PIN, 0, 0, 0, 0, 0);
    pin(FOOTSW_PORT, FOOTSW_PIN, 0, 0, 0, 0, 0);
    pin(PGA_PORT, PGA_OVR_PIN, 0, 0, 0, 2, 0);
    pin(ADC_OVF_PORT, 0, 0, 0, 0, 2, 0);
    pin(ADC_OVF_PORT, 1, 0, 0, 0, 2, 0);
    /* audio port SAI1: PE3 data in, PE4 word clock in, PE5 bit clock in, PE6 data out (alternate function 6) */
    pin(GPIOE, 3, 2, 6, 0, 0, 0);
    pin(GPIOE, 4, 2, 6, 0, 0, 0);
    pin(GPIOE, 5, 2, 6, 0, 0, 0);
    pin(GPIOE, 6, 2, 6, 0, 0, 1);
    /* display bus I2C1: PB8 clock, PB9 data (alternate function 4, open drain) */
    pin(GPIOB, 8, 2, 4, 1, 0, 0);
    pin(GPIOB, 9, 2, 4, 1, 0, 0);
    /* knob on timer 4: PD12, PD13 (alternate function 2) */
    pin(GPIOD, 12, 2, 2, 0, 0, 0);
    pin(GPIOD, 13, 2, 2, 0, 0, 0);

    SysTick->LOAD = CPU_HZ / 1000u - 1u;
    SysTick->VAL = 0;
    SysTick->CTRL = SysTick_CTRL_CLKSOURCE_Msk | SysTick_CTRL_TICKINT_Msk | SysTick_CTRL_ENABLE_Msk;

#if USE_WATCHDOG
    IWDG1->KR = 0xCCCC;                                    /* start; resets the pedal (into wire bypass) after a 0.5 s hang */
    IWDG1->KR = 0x5555;
    IWDG1->PR = 3;                                         /* 32 kHz / 32 = 1 kHz */
    IWDG1->RLR = 500;
    IWDG1->KR = 0xAAAA;
#endif
}

/* Something went badly wrong: silence the processed path, drop the relays so the microphone is wired straight
 * through, and flash the red lamp. The watchdog then restarts the pedal. */
void fault_stop(void)
{
    __disable_irq();
    PIN_HI(DAC_MUTE_PORT, DAC_MUTE_PIN);
    PIN_LO(RLY_BYP_PORT, RLY_BYP_PIN);
    PIN_LO(PH_EN_PORT, PH_EN_PIN);
    for (;;) {
        PIN_HI(LED_PORT, LED_CLIP_PIN);
        spin(8000000);
        PIN_LO(LED_PORT, LED_CLIP_PIN);
        spin(8000000);
    }
}
