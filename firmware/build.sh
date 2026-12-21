#!/usr/bin/env bash
# Same build as `make`, for a Windows PC with Git Bash and no make.   bash build.sh
# Output: build/vt1.elf, .bin, .hex, and a copy of each in release/.
set -euo pipefail
cd "$(dirname "$0")"
for d in "/c/Program Files (x86)/Arm GNU Toolchain arm-none-eabi"/*/bin; do [ -d "$d" ] && PATH="$d:$PATH"; done
ARCH="-mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard"
CFLAGS="$ARCH -O2 -g -std=gnu11 -Wall -Wextra -ffreestanding -fno-math-errno -ffunction-sections -fdata-sections -DSTM32H743xx -Idsp -Isrc -Icmsis"
rm -rf build && mkdir -p build/dsp build/src release
for f in dsp/*.c src/*.c; do arm-none-eabi-gcc $CFLAGS -c "$f" -o "build/${f%.c}.o"; done
arm-none-eabi-gcc $ARCH -nostdlib -Wl,--gc-sections -Wl,-Map=build/vt1.map -T src/stm32h743.ld build/dsp/*.o build/src/*.o -lgcc -o build/vt1.elf
arm-none-eabi-objcopy -O binary build/vt1.elf build/vt1.bin
arm-none-eabi-objcopy -O ihex build/vt1.elf build/vt1.hex
cp build/vt1.bin build/vt1.hex release/
arm-none-eabi-objcopy --strip-debug build/vt1.elf release/vt1.elf   # keeps function names, drops build-folder paths
arm-none-eabi-size build/vt1.elf
