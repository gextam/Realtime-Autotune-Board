/* Reset code and interrupt vectors. */
#include "board.h"

extern uint32_t _estack, _sidata, _sdata, _edata, _sbss, _ebss;
int main(void);
void SysTick_Handler(void);
void DMA1_Stream1_IRQHandler(void);

void Reset_Handler(void)
{
    SCB->CPACR |= 0xFu << 20;                              /* switch the floating-point unit on */
    __DSB();
    __ISB();
    uint32_t *s = &_sidata, *d = &_sdata;
    while (d < &_edata) *d++ = *s++;
    for (d = &_sbss; d < &_ebss; d++) *d = 0;
    main();
    for (;;) { }
}

static void Fault_Handler(void) { fault_stop(); }
static void Unused_Handler(void) { }

#define NVEC (16 + 150)
/* every unused entry gets the fault handler first; the ones in use are then named individually */
#ifdef __clang__
#pragma clang diagnostic ignored "-Winitializer-overrides"
#else
#pragma GCC diagnostic ignored "-Woverride-init"
#endif
__attribute__((section(".isr_vector"), used))
void (*const vector_table[NVEC])(void) = {
    [0] = (void (*)(void))&_estack,
    [1] = Reset_Handler,
    [2] = Fault_Handler,                                   /* NMI */
    [3] = Fault_Handler,                                   /* HardFault */
    [4] = Fault_Handler,                                   /* MemManage */
    [5] = Fault_Handler,                                   /* BusFault */
    [6] = Fault_Handler,                                   /* UsageFault */
    [11] = Unused_Handler,                                 /* SVCall */
    [12] = Unused_Handler,                                 /* DebugMon */
    [14] = Unused_Handler,                                 /* PendSV */
    [15] = SysTick_Handler,
    [16 ... NVEC - 1] = Fault_Handler,                     /* any interrupt nobody asked for */
    [16 + DMA1_Stream1_IRQn] = DMA1_Stream1_IRQHandler,
};
