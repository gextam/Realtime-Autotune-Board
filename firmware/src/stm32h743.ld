/* STM32H743VI: program in flash bank 1, variables and stack in the fast DTCM RAM, DMA buffers in the AXI RAM. */
ENTRY(Reset_Handler)

MEMORY
{
    FLASH (rx)  : ORIGIN = 0x08000000, LENGTH = 1920K   /* the last 128K sector (0x081E0000) holds the settings */
    DTCM  (rw)  : ORIGIN = 0x20000000, LENGTH = 128K
    AXI   (rw)  : ORIGIN = 0x24000000, LENGTH = 512K
}

_estack = ORIGIN(DTCM) + LENGTH(DTCM);

SECTIONS
{
    .isr_vector : { KEEP(*(.isr_vector)) } > FLASH
    .text : { *(.text*) *(.rodata*) . = ALIGN(4); } > FLASH
    _sidata = LOADADDR(.data);
    .data : { _sdata = .; *(.data*) . = ALIGN(4); _edata = .; } > DTCM AT > FLASH
    .bss (NOLOAD) : { _sbss = .; *(.bss*) *(COMMON) . = ALIGN(4); _ebss = .; } > DTCM
    .dma (NOLOAD) : { *(.dma*) } > AXI
    ASSERT(_ebss + 0x2000 <= _estack, "less than 8K left for the stack")
    /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.note*) }
}
