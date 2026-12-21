# VT-1 firmware.   make         build/vt1.elf, .bin, .hex   (needs arm-none-eabi-gcc and ST's CMSIS headers, see README.md)
#                  make test    build and run the PC tests of the pitch-correction code (needs gcc)
#                  make flash   program through the SWD header J7 with an ST-LINK (needs openocd)
CMSIS ?= cmsis
CROSS ?= arm-none-eabi-
CC    := $(CROSS)gcc
ARCH  := -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard
CFLAGS := $(ARCH) -O2 -g -std=gnu11 -Wall -Wextra -ffreestanding -fno-math-errno -ffunction-sections -fdata-sections \
          -DSTM32H743xx -Idsp -Isrc -I$(CMSIS)
LDFLAGS := $(ARCH) -nostdlib -Wl,--gc-sections -Wl,-Map=build/vt1.map -T src/stm32h743.ld
SRC := $(wildcard dsp/*.c) $(wildcard src/*.c)
OBJ := $(patsubst %.c,build/%.o,$(SRC))

all: build/vt1.elf build/vt1.bin build/vt1.hex
	$(CROSS)size build/vt1.elf

build/%.o: %.c $(wildcard dsp/*.h) $(wildcard src/*.h)
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -c $< -o $@

build/vt1.elf: $(OBJ) src/stm32h743.ld
	$(CC) $(LDFLAGS) $(OBJ) -lgcc -o $@

build/vt1.bin: build/vt1.elf
	$(CROSS)objcopy -O binary $< $@

build/vt1.hex: build/vt1.elf
	$(CROSS)objcopy -O ihex $< $@

test:
	@mkdir -p build test/out
	gcc -O2 -Wall -Wextra -std=c99 -Idsp dsp/*.c test/test_dsp.c -lm -o build/test_dsp
	./build/test_dsp test/out
	gcc -O2 -Wall -Wextra -std=c99 -Idsp -Isrc src/screen.c dsp/vt_scale.c test/test_screen.c -o build/test_screen
	./build/test_screen test/out

flash: build/vt1.elf
	openocd -f interface/stlink.cfg -f target/stm32h7x.cfg -c "program build/vt1.elf verify reset exit"

clean:
	rm -rf build

.PHONY: all test flash clean
