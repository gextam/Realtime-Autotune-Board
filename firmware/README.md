# VT-1 firmware

Bare-metal C for the STM32H743VIT6. No operating system, no vendor library, no C library.

| Path | What it is |
|---|---|
| `dsp/vt_pitch.*` | 96 -> 24 kHz decimator and the pitch detector (McLeod normalised square difference) |
| `dsp/vt_psola.*` | Pitch shifter (pitch-synchronous overlap-add, 7.4 ms fixed delay, keeps the vowel colour) |
| `dsp/vt_scale.*` | Keys, scales, nearest allowed note with hold |
| `dsp/vt_tuner.*` | Ties the three together; settings (key, scale, speed, amount, A4) |
| `src/audio.c` | Audio port SAI1 + DMA, the audio interrupt (32 frames, 0.33 ms) |
| `src/system.c`, `startup.c`, `rt.c`, `stm32h743.ld` | Clocks (12.288 MHz in, 399.36 MHz core), pins, vectors, memory map |
| `src/ui.c`, `screen.c`, `oled.c` | Knob, footswitch, lamps, display |
| `src/pga2500.c`, `settings.c` | Microphone gain control, settings saved in flash |
| `src/regcheck.c` | Compile-time checks of register values against ST's header; produces no code |
| `cmsis/` | ST's register and core header files |
| `test/` | PC tests and the demo sound files and display preview they write to `test/out/` |

## Test on a PC

Needs only `gcc` and `make` (Linux, macOS, WSL):

```
make test
```

Runs the pitch-correction code on synthetic voices (31 checks), writes three demo WAV files and the display test
screens to `test/out/`.

## Build for the pedal

A built image is already in `release/`: `vt1.hex`, `vt1.bin` (15,936 bytes, loads at 0x08000000) and `vt1.elf`
(with function names, for a debugger). To rebuild:

1. Install the Arm GNU toolchain (`arm-none-eabi-gcc`; 14.2.Rel1 was used).
2. `make` -> `build/vt1.elf`, `vt1.bin`, `vt1.hex`. On Windows without make: `bash build.sh` in Git Bash, which runs
   the same commands and refreshes `release/`.
3. `make flash` programs through the SWD header J7 with an ST-LINK and OpenOCD. STM32CubeProgrammer with
   `release/vt1.hex` works too.

`cmsis/` holds the nine header files the build needs, unchanged from ST: `stm32h7xx.h`, `stm32h743xx.h` and
`system_stm32h7xx.h` from github.com/STMicroelectronics/cmsis-device-h7 v1.10.8, and `core_cm7.h` with its five
companions from github.com/STMicroelectronics/cmsis-core v5.9.0 (Apache 2.0 licence, text in `cmsis/`).

Checked so far: every source file compiles against these headers with no warnings in both gcc 14.2 and clang 21
(`-Wall -Wextra`), and `src/regcheck.c` cross-checks the register field values against ST's names at compile time.
The image links with nothing undefined and nothing taken from a library: 15,932 bytes of code and constants in flash,
33 KB of the 128 KB fast memory in use, about 95 KB left for the stack. In the linked file the stack pointer (0x20020000), the reset
address and the SysTick and audio (DMA1 stream 1) interrupt slots hold the right values, the DMA buffers sit at
0x24000000, and two builds give the same `vt1.bin` byte for byte. Not done: any run on the board.

## How it works

- **Audio interrupt** (every 32 samples): averages the two ADC channels, feeds the detector's decimator, runs the
  shifter, writes the DAC buffer. The shifter cuts the voice into grains two periods long and re-spaces them at the
  wanted period, so the pitch changes while each grain, and with it the vowel, stays as it was.
- **Main loop** (every 6 ms): estimates the period. While a note lasts it looks only near the last period in a window
  of 2.5 periods, which keeps the estimate current during vibrato and slides; every 48 ms it searches the whole range
  again in case it is an octave out. Then it picks the target note and moves the correction toward it at the set
  speed.
- **Unpitched sound** (consonants, breath, noise) and "correction off" pass through as a pure 7.4 ms delay.
- **Latency:** shifter 7.4 ms + ADC filter 0.2 ms + DAC filter 0.6 ms + buffers 0.7 ms = about 9 ms.

## Values worth knowing

| Where | Name | Meaning |
|---|---|---|
| `dsp/vt_pitch.h` | `VT_PD_FIRST` 0.95 | How readily a shorter period (higher octave) is preferred. Lower it if notes jump down an octave, raise it if they jump up |
| `dsp/vt_pitch.h` | `VT_PD_FOLLOW` 0.93 | Clarity below which a followed note is searched for afresh |
| `dsp/vt_tuner.c` | `VT_CLARITY` 0.80 | Below this the sound is treated as unpitched and left alone. Raise it if consonants warble |
| `dsp/vt_tuner.c` | `VT_HANG` 5 | Analyses (30 ms) a note is held through a dropout |
| `dsp/vt_scale.c` | `VT_HYST` 0.15 | Semitones a held note is favoured by, against flutter between two notes |
| `src/board.h` | `OUT_POLARITY`, `ENC_DIR`, `USE_WATCHDOG` | First-board adjustments |
