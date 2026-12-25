# Realtime Autotune Board (VT-1 vocal tuner pedal)

A stage pedal that corrects a singer's pitch as they sing. Microphone in (XLR, 48 V phantom available), corrected
signal out (XLR, balanced), about 9 ms from input to output. This repository holds the whole design: circuit,
4-layer board, factory files, parts list and firmware.

![The VT-1 board, 3D render](fab/docs/VT1_angle.png)

> [!WARNING]
> **Designed and checked on a computer, never built.** The board passes KiCad's design and electrical rule checks and
> the pitch-correction code passes its tests on a PC, but no board has been made and the firmware has never run on the
> hardware. Order two to five prototypes and bring them up ([first power-up](#first-power-up)) before ordering more.

## ⬇️ [Download VT1_gerbers.zip](fab/VT1_gerbers.zip?raw=true)

**This is the file to upload to PCBWay, JLCPCB, Eurocircuits or a similar board maker.** It holds the Gerber files
for all four copper layers, solder mask, paste and silkscreen, the board outline, both drill files and the netlist for
electrical test. The options to pick on the order form are under [Ordering](#ordering).

For assembled boards, send these as well:

| File | What it is |
|---|---|
| [VT1_BOM.xlsx](fab/assembly/VT1_BOM.xlsx?raw=true) ([csv](fab/assembly/VT1_BOM.csv)) | Parts list: 106 lines, 322 parts, every line with a manufacturer part number |
| [VT1_pick_and_place.csv](fab/assembly/VT1_pick_and_place.csv) | Position and rotation of every part, in millimetres from the lower-left board corner |
| [VT1_assembly_drawing.pdf](fab/assembly/VT1_assembly_drawing.pdf) | Where each part goes, with its value |
| [VT1_offboard_parts.csv](fab/assembly/VT1_offboard_parts.csv) | The seven items you buy yourself: display, footswitch, knob, power supply, enclosure |
| [vt1.hex](firmware/release/vt1.hex?raw=true) | The firmware, if the assembly house offers chip programming |

## Contents

- [The design in one page](#the-design-in-one-page)
- [Board pictures](#board-pictures)
- [Circuit diagrams](#circuit-diagrams)
- [Simulation and tests](#simulation-and-tests)
- [Ordering](#ordering)
- [Parts list](#parts-list)
- [First power-up](#first-power-up)
- [Firmware: build and program](#firmware-build-and-program)
- [Using the pedal](#using-the-pedal)
- [What was checked, and what was not](#what-was-checked-and-what-was-not)
- [Changing the design](#changing-the-design)
- [What is in this repository](#what-is-in-this-repository)

## The design in one page

```
XLR in -> bypass relay -> 48 V phantom feed -> input protection -> PGA2500 mic preamp (0 / 10..65 dB, digital control)
       -> OPA1632 differential driver -> PCM4220 ADC (24 bit, 96 kHz, both channels in parallel)
       -> STM32H743 (Cortex-M7, 400 MHz): pitch detector + pitch shifter
       -> PCM1794A DAC (both channels summed) -> OPA1612 output stage -> mic/line level relay -> bypass relay -> XLR out
```

- **No analogue "autotune chip" exists.** Pitch correction is digital signal processing; what analogue parts can add
  is a clean path in and out, so the money went there: PGA2500 preamp, 123 dB ADC, 127 dB DAC, OPA1612/OPA1632
  amplifiers, separate low-noise regulators for every analogue rail.
- **Cortex-M7 instead of Cortex-A8 with DDR memory.** The algorithm needs about 30 KB of memory and a fraction of
  this processor. A Cortex-A8 would add a DDR layout, a Linux boot of several seconds and more latency, with no gain
  in sound.
- **One 12.288 MHz oscillator** clocks ADC, DAC and processor, so there is no sample-rate drift between them.
- **Fail-safe bypass.** With the power off, after a firmware fault, or on a long footswitch press, relays wire the
  input XLR straight to the output XLR.
- **Power:** 9 to 12 V DC, centre negative, about 5 W (use a supply of 1 A or more). On-board: 5 V and 3.3 V buck
  converters, a +/-7 V converter followed by linear regulators for +/-5 V, +4 V and +3.3 V analogue, and a 48 V boost
  converter for phantom power.
- **Board:** 150 x 100 mm, 4 layers, 1.6 mm, 343 footprints (322 fitted parts, all on the top side).

## Board pictures

These are 3D renders from KiCad, not photographs: no board has been made. The 3D model has no bodies for the XLR
sockets, the power jack and the encoder (KiCad has no models for them), so those places look empty.

| Top | Bottom |
|---|---|
| ![Top side, 3D render](fab/docs/VT1_top.png) | ![Bottom side, 3D render](fab/docs/VT1_bottom.png) |

**Copper layers** (full set as a PDF: [VT1_board_layers.pdf](fab/docs/VT1_board_layers.pdf))

| Layer 1, top: parts and signals | Layer 2: ground plane |
|---|---|
| ![Top copper](images/board_layer_1_front.png) | ![Inner layer 1, ground plane](images/board_layer_2_inner1.png) |
| **Layer 3: power** | **Layer 4, bottom: signals** |
| ![Inner layer 2, power](images/board_layer_3_inner2.png) | ![Bottom copper](images/board_layer_4_back.png) |

**Assembly drawing** (PDF: [VT1_assembly_drawing.pdf](fab/assembly/VT1_assembly_drawing.pdf))

![Assembly drawing with part values](images/assembly_values.png)

**Printed legend (silkscreen)**

![Silkscreen](images/assembly_silkscreen.png)

**3D model:** [VT1_board.step](fab/docs/VT1_board.step?raw=true) (11 MB, opens in FreeCAD, Fusion 360, SolidWorks).
Use it to lay out the enclosure.

## Circuit diagrams

Seven sheets. All of them in one file: [VT1_schematic.pdf](fab/docs/VT1_schematic.pdf). The KiCad sources are in
[kicad/](kicad/). Click a picture for the full-size version.

### 1. Overview

![Schematic sheet 1: overview](images/schematic_1_overview.png)

### 2. Power supplies

![Schematic sheet 2: power supplies](images/schematic_2_power.png)

### 3. Microphone input and preamplifier

![Schematic sheet 3: microphone input and preamplifier](images/schematic_3_preamp.png)

### 4. A/D converter and audio clock

![Schematic sheet 4: A/D converter and audio clock](images/schematic_4_adc.png)

### 5. D/A converter and balanced output

![Schematic sheet 5: D/A converter and balanced output](images/schematic_5_dac.png)

### 6. Processor, controls, USB

![Schematic sheet 6: processor, controls, USB](images/schematic_6_processor.png)

### 7. Test points and mounting

![Schematic sheet 7: test points and mounting](images/schematic_7_test_points.png)

## Simulation and tests

**What was simulated: the pitch correction.** The same C code that runs in the pedal was run on a PC against
synthetic sung voices (three vowels, 72 Hz to 1069 Hz, with vibrato, slides and noise). **What was not simulated: the
analogue circuit.** There is no SPICE model of the preamp, converters or power supplies; those stages were calculated
by hand from the datasheets.

| Link | What it is |
|---|---|
| [firmware/test/test_dsp.c](firmware/test/test_dsp.c) | The simulation: builds the test voices, runs the pitch detector and shifter, checks 31 results |
| [demo_1_input_out_of_tune.wav](firmware/test/out/demo_1_input_out_of_tune.wav?raw=true) | Sound in: a phrase sung about 31 cents out of tune |
| [demo_2_corrected_natural.wav](firmware/test/out/demo_2_corrected_natural.wav?raw=true) | Sound out, natural setting: vibrato kept, notes centred |
| [demo_3_corrected_hard.wav](firmware/test/out/demo_3_corrected_hard.wav?raw=true) | Sound out, "instant" setting: the hard, robotic effect |
| [firmware/test/test_screen.c](firmware/test/test_screen.c) | Draws the pedal's display on a PC (picture below) |
| [firmware/dsp/](firmware/dsp/) | The pitch-correction code under test |

The voice is synthetic, so it sounds like an organ pipe, but the correction is audible. To run the simulation
yourself (needs `gcc` and `make`: Linux, macOS or WSL):

```
cd firmware
make test
```

Results of the last run (31 checks, all pass):

| Check | Result |
|---|---|
| Pitch detector, 423 cases | Within 1.2 cents of the true pitch |
| White noise | Never taken for a note (0 of 666 analyses) |
| Shifter output pitch, 32 cases | Within 0.05 cent of the request, vowel colour kept, level within 2 dB |
| A note sung 40 cents flat or sharp | Comes out within 0.2 cent of the note |
| +/-30 cent vibrato, "instant" speed | Flattened to about 3 cents (7 at worst) |
| +/-30 cent vibrato, 150 ms speed | Vibrato kept, centred on the note |
| Correction off, noise, consonants | Output is the input delayed by 7.4 ms (difference below -120 dB) |
| Demo phrase | 31.3 cents out before, 0.2 after |

The display, drawn by the same code that runs in the pedal:

<img src="firmware/test/out/screens.png" alt="Four display screens" width="256">

## Ordering

**Order rev B** (printed on the board under its name). On rev A the green ON lamp D23 stood partly under the display
module and could not reach the cover. Rev B moves it 4 mm and the footswitch connector J5 beside it 1.3 mm. The circuit
and the parts list are the same.

**Bare board:** upload [VT1_gerbers.zip](fab/VT1_gerbers.zip?raw=true) and choose:

| Option | Value |
|---|---|
| Size, quantity | 150 x 100 mm, single boards |
| Layers | 4. Order: `vt1-F_Cu.gtl` (top), `vt1-In1_Cu.g1` (ground plane), `vt1-In2_Cu.g2` (power), `vt1-B_Cu.gbl` (bottom) |
| Material, thickness | FR-4 TG150 or higher, 1.6 mm |
| Copper | 1 oz outer, 1 oz inner |
| Minimum track / spacing | 0.2 mm / 0.2 mm (8 / 8 mil) |
| Minimum hole | 0.2 mm (36 thermal vias inside chip pads; all other vias are 0.3 mm) |
| Surface finish | ENIG (0.5 mm pitch packages) |
| Vias | Tented. No plugging or filling needed |
| Impedance control | None |
| Electrical test | Yes: `vt1-netlist.d356` is in the zip |

**Assembly (turnkey):** upload [VT1_BOM.xlsx](fab/assembly/VT1_BOM.xlsx?raw=true) and
[VT1_pick_and_place.csv](fab/assembly/VT1_pick_and_place.csv), and attach
[VT1_assembly_drawing.pdf](fab/assembly/VT1_assembly_drawing.pdf). 106 BOM lines, 322 parts (300 surface-mount, 22
through-hole), top side only. Coordinates are in millimetres from the lower-left board corner. Every line carries a
manufacturer part number; resistors and ceramic capacitors may be swapped for equivalents, chips and connectors may
not (the last column of the parts list says which).

**Buy separately:** 0.96 inch SSD1306 I2C display module, momentary footswitch with JST XH lead, knob, 9-12 V
centre-negative supply, four M3 stand-offs, die-cast enclosure (details at the end of the [parts list](#parts-list)).
Check the display's pin order (GND, VCC, SCL, SDA): some modules have GND and VCC the other way round.

**Enclosure:** drill it from [VT1_board.step](fab/docs/VT1_board.step?raw=true). The 3D model has no bodies for the
XLR sockets, power jack and encoder, so take those positions from the footprints in the board file.

## Parts list

Also as a spreadsheet: [VT1_BOM.xlsx](fab/assembly/VT1_BOM.xlsx?raw=true).

<!-- PARTS:START -->
**On the board: 106 lines, 322 parts**, all fitted by the assembly house.

| # | Reference | Qty | Maker and part number | Description | Package | Substitute? |
|--:|---|--:|---|---|---|---|
| 1 | U1 | 1 | Diodes Inc<br>`AP63205WU-7` | AP63205WU - Buck regulator 5V 2A 1.1MHz TSOT-26 | TSOT-23-6 (TSOT-26)<br>surface-mount | No |
| 2 | U2 | 1 | Diodes Inc<br>`AP63203WU-7` | AP63203WU - Buck regulator 3.3V 2A 1.1MHz TSOT-26 | TSOT-23-6 (TSOT-26)<br>surface-mount | No |
| 3 | U3 | 1 | Texas Instruments<br>`TPS65131RGER` | TPS65131 - Split-rail converter +/-15V 2A switch VQFN-24 | VQFN-24 4 x 4 mm (RGE)<br>surface-mount | No |
| 4 | U4 | 1 | Texas Instruments<br>`TPS7A4701RGWR` | TPS7A4701 (+5.0V) - LDO 1A 4uVrms, pin-programmed: 1.4V + 3.2V + 0.4V = 5.0V | VQFN-20 5 x 5 mm (RGW)<br>surface-mount | No |
| 5 | U5 | 1 | Texas Instruments<br>`TPS7A4701RGWR` | TPS7A4701 (+4.0V) - LDO 1A 4uVrms, pin-programmed: 1.4V + 1.6V + 0.8V + 0.2V = 4.0V | VQFN-20 5 x 5 mm (RGW)<br>surface-mount | No |
| 6 | U6 | 1 | Texas Instruments<br>`TPS7A3301RGWR` | TPS7A3301 (-5.0V) - Negative LDO 1A 16uVrms, set to -5.0V | VQFN-20 5 x 5 mm (RGW)<br>surface-mount | No |
| 7 | U7 | 1 | Texas Instruments<br>`LP5907MFX-3.3/NOPB` | LP5907-3.3 - LDO 3.3V 250mA 6.5uVrms SOT-23-5 | SOT-23-5<br>surface-mount | No |
| 8 | U8 | 1 | Texas Instruments<br>`LM5001MAX/NOPB` | LM5001 - Boost/flyback regulator 75V 1A switch SOIC-8 | SOIC-8<br>surface-mount | No |
| 9 | U9 | 1 | Texas Instruments<br>`PGA2500IDBR` | PGA2500 - Digitally controlled microphone preamplifier 0/10-65dB SSOP-28 | SSOP-28 (DB)<br>surface-mount | No |
| 10 | U10 | 1 | Texas Instruments<br>`OPA1632DR` | OPA1632 - Fully differential audio amplifier SOIC-8 | SOIC-8<br>surface-mount | No |
| 11 | U11, U14, U15, U16 | 4 | Texas Instruments<br>`OPA1612AIDR` | OPA1612 - Dual audio op amp 1.1nV/rtHz SOIC-8 | SOIC-8<br>surface-mount | No |
| 12 | U12 | 1 | Texas Instruments<br>`PCM4220PFBR` | PCM4220 - Audio ADC 24-bit 123dB, hardware configured, TQFP-48 | TQFP-48 7 x 7 mm<br>surface-mount | No |
| 13 | U13 | 1 | Texas Instruments<br>`PCM1794ADBR` | PCM1794A - Audio DAC 24-bit current output 127dB SSOP-28 | SSOP-28 (DB)<br>surface-mount | No |
| 14 | U17 | 1 | STMicroelectronics<br>`STM32H743VIT6` | STM32H743VIT6 - MCU Cortex-M7 480MHz 2MB flash LQFP-100 | LQFP-100 14 x 14 mm<br>surface-mount | No |
| 15 | U18 | 1 | STMicroelectronics<br>`USBLC6-2SC6` | USBLC6-2SC6 - USB ESD protection SOT-23-6 | SOT-23-6<br>surface-mount | No |
| 16 | Y1 | 1 | Abracon<br>`ASE-12.288MHZ-LC-T` | 12.288MHz - Crystal oscillator 12.288MHz 3.3V CMOS 3.2x2.5mm | 3.2 x 2.5 mm, 4 pad<br>surface-mount | No |
| 17 | Q1 | 1 | onsemi<br>`MMBTA42LT1G` | MMBTA42 - NPN 300V 500mA SOT-23 | SOT-23<br>surface-mount | Same ratings and footprint |
| 18 | Q2 | 1 | onsemi<br>`BSS123LT1G` | BSS123 - N-MOSFET 100V 170mA SOT-23 | SOT-23<br>surface-mount | Same ratings and footprint |
| 19 | Q3 | 1 | onsemi<br>`2N7002LT1G` | 2N7002 - N-MOSFET 60V 115mA SOT-23 | SOT-23<br>surface-mount | Same ratings and footprint |
| 20 | Q4, Q5 | 2 | Alpha & Omega<br>`AO3400A` | AO3400A - N-MOSFET 30V 5.7A logic level SOT-23 | SOT-23<br>surface-mount | Same ratings and footprint |
| 21 | D1 | 1 | Diodes Inc<br>`B340A-13-F` | B340A - Schottky 40V 3A SMA | SMA (DO-214AC)<br>surface-mount | Same ratings and footprint |
| 22 | D2 | 1 | Littelfuse<br>`SMBJ18A` | SMBJ18A - TVS diode 18V 600W unidirectional SMB | SMB (DO-214AA)<br>surface-mount | Same ratings and footprint |
| 23 | D3, D4, D9, D10, D11, D12 | 6 | Diodes Inc<br>`B140-13-F` | B140 - Schottky 40V 1A SMA | SMA (DO-214AC)<br>surface-mount | Same ratings and footprint |
| 24 | D5 | 1 | Diodes Inc<br>`B1100-13-F` | B1100 - Schottky 100V 1A SMA | SMA (DO-214AC)<br>surface-mount | Same ratings and footprint |
| 25 | D6, D8, D15, D16, D17, D18, D21, D22 | 8 | Diodes Inc<br>`1N4148W-7-F` | 1N4148W - Switching diode 100V 300mA SOD-123 | SOD-123<br>surface-mount | Same ratings and footprint |
| 26 | D7, D24 | 2 | Kingbright<br>`WP132XID` | Red - LED 3mm red diffused | 3 mm round, through-hole<br>through-hole | Same ratings and footprint |
| 27 | D13, D14 | 2 | Littelfuse<br>`SMAJ5.0CA` | SMAJ5.0CA - TVS diode 400W bidirectional SMA | SMA (DO-214AC)<br>surface-mount | Same ratings and footprint |
| 28 | D19, D20 | 2 | Littelfuse<br>`SMAJ6.5A` | SMAJ6.5A - TVS diode 400W unidirectional SMA | SMA (DO-214AC)<br>surface-mount | Same ratings and footprint |
| 29 | D23, D26 | 2 | Kingbright<br>`WP132XGD` | Green - LED 3mm green diffused | 3 mm round, through-hole<br>through-hole | Same ratings and footprint |
| 30 | D25, D27 | 2 | Kingbright<br>`WP132XYD` | Yellow - LED 3mm yellow diffused | 3 mm round, through-hole<br>through-hole | Same ratings and footprint |
| 31 | K1, K2, K3 | 3 | Omron<br>`G6K-2P-Y DC3` | G6K-2P 3V - Signal relay DPDT 3V coil gold contacts THT | Through-hole, G6K-2P<br>through-hole | No |
| 32 | L1, L2, L3, L4, L5 | 5 | Coilcraft<br>`XAL4030-472MEC` | 4u7 - Inductor 4.7uH shielded 4x4x3mm Isat 4.5A | XAL4030, 4 x 4 mm<br>surface-mount | Same ratings and footprint |
| 33 | L6 | 1 | Bourns<br>`SRN6028-470M` | 47u - Inductor 47uH shielded 6x6x2.8mm Isat 1.0A | SRN6028, 6 x 6 mm<br>surface-mount | Same ratings and footprint |
| 34 | FB1, FB2 | 2 | Murata<br>`BLM21PG221SN1D` | 220R@100MHz - Ferrite bead 220 Ohm at 100 MHz 0805 | 0805<br>surface-mount | Same ratings and footprint |
| 35 | FB3, FB4, FB5, FB6 | 4 | Murata<br>`BLM18PG221SN1D` | 220R@100MHz - Ferrite bead 220 Ohm at 100 MHz 0603 | 0603<br>surface-mount | Same ratings and footprint |
| 36 | F1 | 1 | Bourns<br>`MF-MSMF150/24X-2` | 1.5A PTC - Resettable fuse 1.5A hold 24V 1812 | 1812<br>surface-mount | Same ratings and footprint |
| 37 | C1, C3, C8 | 3 | Murata<br>`GRM31CR6YA106KA12L` | 10u 35V - Capacitor MLCC 10u 35V X5R 35V 10% 1206 | 1206<br>surface-mount | Equivalent OK |
| 38 | C2 | 1 | Panasonic<br>`EEE-FK1E221P` | 220u 25V - Capacitor aluminium electrolytic 220uF 25V 8x10.2mm SMD | SMD can 8 x 10.2 mm<br>surface-mount | Same ratings and footprint |
| 39 | C4, C5, C9, C10, C13, C55, C57, C58, C60, C65, C66, C70, C71, C72, C73, C75, C77, C79, C81, C83, C84, C85, C87, C89, C90, C91, C97, C98, C101, C102, C107, C108, C115, C116, C117, C118, C119, C122, C124, C125, C128, C129, C130, C134, C135 | 45 | Murata<br>`GRM188R71H104KA93D` | 100n - Capacitor MLCC 100n X7R 50V 10% 0603 | 0603<br>surface-mount | Equivalent OK |
| 40 | C6, C7, C11, C12, C18, C21, C30, C31, C34, C35, C38, C39 | 12 | Murata<br>`GRM31CR61C226ME15L` | 22u - Capacitor MLCC 22u X5R 16V 20% 1206 | 1206<br>surface-mount | Equivalent OK |
| 41 | C14, C15, C16, C17, C19, C20, C27, C28, C32, C56, C59, C74, C76, C78, C88, C92, C109, C110 | 18 | Murata<br>`GRM31CR71E106KA12L` | 10u - Capacitor MLCC 10u X7R 25V 10% 1206 | 1206<br>surface-mount | Equivalent OK |
| 42 | C22, C23 | 2 | Murata<br>`GRM1885C1H100JA01D` | 10p - Capacitor MLCC 10p C0G 50V 5% 0603 | 0603<br>surface-mount | Equivalent OK |
| 43 | C24 | 1 | Murata<br>`GRM188R71C224KA01D` | 220n - Capacitor MLCC 220n X7R 16V 10% 0603 | 0603<br>surface-mount | Equivalent OK |
| 44 | C25 | 1 | Murata<br>`GRM188R71H472KA01D` | 4n7 - Capacitor MLCC 4n7 X7R 50V 10% 0603 | 0603<br>surface-mount | Equivalent OK |
| 45 | C26, C36, C131, C132, C133 | 5 | Murata<br>`GRM188R71H103KA01D` | 10n - Capacitor MLCC 10n X7R 50V 10% 0603 | 0603<br>surface-mount | Equivalent OK |
| 46 | C29, C33, C37, C40, C41, C43, C69, C86, C123 | 9 | Murata<br>`GRM188R71E105KA12D` | 1u - Capacitor MLCC 1u X7R 25V 10% 0603 | 0603<br>surface-mount | Equivalent OK |
| 47 | C42, C61, C62 | 3 | Murata<br>`GRM31MR71H105KA88L` | 1u 50V - Capacitor MLCC 1u 50V X7R 50V 10% 1206 | 1206<br>surface-mount | Equivalent OK |
| 48 | C44, C45 | 2 | Murata<br>`GRM32ER72A225KA35L` | 2u2 100V - Capacitor MLCC 2u2 100V X7R 100V 10% 1210 | 1210<br>surface-mount | Equivalent OK |
| 49 | C46, C103, C104, C105, C106 | 5 | Murata<br>`GRM1885C1H222JA01D` | 2n2 - Capacitor MLCC 2n2 C0G 50V 5% 0603 | 0603<br>surface-mount | Equivalent OK |
| 50 | C47, C48, C53, C54, C111, C112 | 6 | Panasonic<br>`EEU-FR1J470` | 47u 63V - Capacitor aluminium electrolytic 47uF 63V low impedance 6.3x11.2mm radial P2.5 (bulk, straight leads) | Radial 6.3 mm dia, 2.5 mm pitch<br>through-hole | Same ratings and footprint |
| 51 | C49 | 1 | Murata<br>`GRM31CR72A105KA01L` | 1u 100V - Capacitor MLCC 1u 100V X7R 100V 10% 1206 | 1206<br>surface-mount | Equivalent OK |
| 52 | C50, C51, C113, C114 | 4 | Murata<br>`GRM1885C2A471JA01D` | 470p - Capacitor MLCC 470p C0G 100V 5% 0603 | 0603<br>surface-mount | Equivalent OK |
| 53 | C52 | 1 | Murata<br>`GRM1885C1H101JA01D` | 100p - Capacitor MLCC 100p C0G 50V 5% 0603 | 0603<br>surface-mount | Equivalent OK |
| 54 | C63, C64 | 2 | Murata<br>`GRM1885C1H102JA01D` | 1n - Capacitor MLCC 1n C0G 50V 5% 0603 | 0603<br>surface-mount | Equivalent OK |
| 55 | C67, C68 | 2 | Murata<br>`GRM1885C1H272JA01D` | 2n7 - Capacitor MLCC 2n7 C0G 50V 5% 0603 | 0603<br>surface-mount | Equivalent OK |
| 56 | C80, C82, C93, C94 | 4 | KEMET<br>`T520B107M006ATE040` | 100u 6.3V - Capacitor polymer tantalum 100uF 6.3V 40mOhm B case | EIA 3528-21 (B case)<br>surface-mount | Same ratings and footprint |
| 57 | C95, C96, C99, C100 | 4 | Murata<br>`GRM1885C1H332JA01D` | 3n3 - Capacitor MLCC 3n3 C0G 50V 5% 0603 | 0603<br>surface-mount | Equivalent OK |
| 58 | C120, C121 | 2 | Murata<br>`GRM21BR61C475KA88L` | 4u7 - Capacitor MLCC 4u7 X5R 16V 10% 0805 | 0805<br>surface-mount | Equivalent OK |
| 59 | C126, C127 | 2 | Murata<br>`GRM188R61A225KE34D` | 2u2 - Capacitor MLCC 2u2 X5R 10V 10% 0603 | 0603<br>surface-mount | Equivalent OK |
| 60 | R1, R2, R16, R20, R21, R82, R83, R85, R87, R89 | 10 | Yageo<br>`RC0603FR-07100KL` | 100K - Resistor 100K 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 61 | R3, R17, R31, R32, R33, R84, R86 | 7 | Yageo<br>`RC0603FR-07100RL` | 100R - Resistor 100R 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 62 | R4 | 1 | Yageo<br>`RC0603FR-07619KL` | 619K - Resistor 619K 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 63 | R5 | 1 | Yageo<br>`RC0603FR-07130KL` | 130K - Resistor 130K 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 64 | R6 | 1 | Yageo<br>`RC0603FR-07698KL` | 698K - Resistor 698K 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 65 | R7 | 1 | Yageo<br>`RC0603FR-07121KL` | 121K - Resistor 121K 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 66 | R8 | 1 | Yageo<br>`RC0603FR-0732K4L` | 32K4 - Resistor 32K4 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 67 | R9, R15, R30, R45, R46, R47, R55, R56, R57, R77, R78, R88, R93, R94, R95, R96, R97, R98, R99, R100, R108 | 21 | Yageo<br>`RC0603FR-0710KL` | 10K - Resistor 10K 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 68 | R10, R26, R27 | 3 | Yageo<br>`RC0603FR-0710RL` | 10R - Resistor 10R 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 69 | R11 | 1 | Yageo<br>`RC0603FR-0752K3L` | 52K3 - Resistor 52K3 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 70 | R12 | 1 | Yageo<br>`RC0603FR-0754K9L` | 54K9 - Resistor 54K9 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 71 | R13 | 1 | Yageo<br>`RC0603FR-071K43L` | 1K43 - Resistor 1K43 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 72 | R14 | 1 | Yageo<br>`RC0603FR-0773K2L` | 73K2 - Resistor 73K2 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 73 | R18 | 1 | Yageo<br>`RC1206FR-072K2L` | 2K2 - Resistor 2K2 1% 1206 thick film | 1206<br>surface-mount | Equivalent OK |
| 74 | R19 | 1 | Yageo<br>`RC1206FR-07100RL` | 100R - Resistor 100R 1% 1206 thick film | 1206<br>surface-mount | Equivalent OK |
| 75 | R22 | 1 | Yageo<br>`RC1206FR-0722KL` | 22K - Resistor 22K 1% 1206 thick film | 1206<br>surface-mount | Equivalent OK |
| 76 | R23, R24 | 2 | Yageo<br>`RT1206BRD076K81L` | 6K81 - Resistor 6K81 0.1% 1206 thin film 25ppm | 1206<br>surface-mount | Equivalent OK |
| 77 | R25 | 1 | Yageo<br>`RC0603FR-074K99L` | 4K99 - Resistor 4K99 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 78 | R28, R29 | 2 | Vishay<br>`MMB02070C1009FB200` | 10R - Resistor 10R 1% MELF 0207 1W pulse-proof thin film | MELF 0207<br>surface-mount | Same ratings and footprint |
| 79 | R34, R43 | 2 | Yageo<br>`RC0603FR-071KL` | 1K - Resistor 1K 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 80 | R35, R36 | 2 | Yageo<br>`RT0603BRD07560RL` | 560R - Resistor 560R 0.1% 0603 thin film 25ppm | 0603<br>surface-mount | Equivalent OK |
| 81 | R37, R38 | 2 | Yageo<br>`RT0603BRD07270RL` | 270R - Resistor 270R 0.1% 0603 thin film 25ppm | 0603<br>surface-mount | Equivalent OK |
| 82 | R39, R40, R41, R42 | 4 | Yageo<br>`RC0603FR-0740R2L` | 40R2 - Resistor 40R2 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 83 | R44, R75, R76 | 3 | Yageo<br>`RC0603FR-0747RL` | 47R - Resistor 47R 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 84 | R48, R49, R50, R51, R52, R53, R58 | 7 | Yageo<br>`RC0603FR-0733RL` | 33R - Resistor 33R 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 85 | R54 | 1 | Yageo<br>`RT0603BRD0710KL` | 10K - Resistor 10K 0.1% 0603 thin film 25ppm | 0603<br>surface-mount | Equivalent OK |
| 86 | R59, R60, R61, R62 | 4 | Yageo<br>`RT0603BRD07330RL` | 330R - Resistor 330R 0.1% 0603 thin film 25ppm | 0603<br>surface-mount | Equivalent OK |
| 87 | R63, R64, R66, R67, R69, R70, R72, R73 | 8 | Yageo<br>`RT0603BRD071K5L` | 1K5 - Resistor 1K5 0.1% 0603 thin film 25ppm | 0603<br>surface-mount | Equivalent OK |
| 88 | R65, R68, R71, R74 | 4 | Yageo<br>`RT0603BRD071KL` | 1K - Resistor 1K 0.1% 0603 thin film 25ppm | 0603<br>surface-mount | Equivalent OK |
| 89 | R79, R80 | 2 | Yageo<br>`RC0603FR-071K2L` | 1K2 - Resistor 1K2 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 90 | R81 | 1 | Yageo<br>`RC0603FR-0782RL` | 82R - Resistor 82R 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 91 | R90 | 1 | Yageo<br>`RC0603FR-0715KL` | 15K - Resistor 15K 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 92 | R91, R92 | 2 | Yageo<br>`RC0603FR-072K2L` | 2K2 - Resistor 2K2 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 93 | R101, R102, R103, R104, R105 | 5 | Yageo<br>`RC0603FR-07180RL` | 180R - Resistor 180R 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 94 | R106, R107 | 2 | Yageo<br>`RC0603FR-075K1L` | 5K1 - Resistor 5K1 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 95 | R109 | 1 | Yageo<br>`RC0603FR-0720KL` | 20K - Resistor 20K 1% 0603 thick film | 0603<br>surface-mount | Equivalent OK |
| 96 | J1 | 1 | CUI Devices<br>`PJ-102AH` | DC 9-12V - DC barrel jack 2.1x5.5mm horizontal THT (centre NEGATIVE, sleeve positive) | Through-hole, right angle<br>through-hole | No. Centre pin negative |
| 97 | J2 | 1 | Neutrik<br>`NC3FAAH` | MIC IN - XLR female 3-pole horizontal PCB | Through-hole, right angle<br>through-hole | No |
| 98 | J3 | 1 | Neutrik<br>`NC3MAAH` | MIC/LINE OUT - XLR male 3-pole horizontal PCB | Through-hole, right angle<br>through-hole | No |
| 99 | J4 | 1 | Sullins<br>`PPTC041LFBN-RC` | OLED - Socket 1x4 2.54mm for 0.96in SSD1306 I2C OLED module (pin order GND, VCC, SCL, SDA) | Through-hole, 2.54 mm<br>through-hole | No |
| 100 | J5 | 1 | JST<br>`B2B-XH-A(LF)(SN)` | FOOTSWITCH - Header 2-pin 2.5mm for momentary footswitch | Through-hole, 2.5 mm<br>through-hole | No |
| 101 | J6 | 1 | GCT<br>`USB4105-GF-A` | USB-C - USB Type-C receptacle USB 2.0 16-pin top mount | SMD, top mount<br>surface-mount | No |
| 102 | J7 | 1 | Samtec<br>`FTSH-105-01-L-DV-K` | SWD - Cortex debug header 2x5 1.27mm SMD | SMD, 1.27 mm<br>surface-mount | No |
| 103 | J8 | 1 | Sullins<br>`PREC004SAAN-RC` | UART - Header 1x4 2.54mm, debug UART / MIDI expansion | Through-hole, 2.54 mm<br>through-hole | No |
| 104 | SW1 | 1 | Alps Alpine<br>`EC11E15244G1` | ENCODER - Rotary encoder 30 detents 15 pulses with push switch, 20mm shaft | Through-hole, vertical<br>through-hole | No |
| 105 | SW2 | 1 | E-Switch<br>`TL3342F160QG` | RESET - Tactile switch SMD 5.2x5.2mm 160gf | SMD 5.2 x 5.2 mm<br>surface-mount | No |
| 106 | SW3 | 1 | E-Switch<br>`TL3342F160QG` | BOOT - Tactile switch SMD 5.2x5.2mm 160gf | SMD 5.2 x 5.2 mm<br>surface-mount | No |

**Bought separately: 7 items**, not fitted by the assembly house.

| Item | Qty | Notes |
|---|--:|---|
| OLED display module 0.96 in, 128 x 64, SSD1306, I2C, 3.3 V, 4-pin header | 1 | Pin order must be GND, VCC, SCL, SDA (left to right, seen from the front). Some modules swap GND and VCC: check before fitting. Plugs into J4. |
| Footswitch, momentary, normally open, soft-touch, panel mount | 1 | Wired to J5 with the JST lead below. Latching switches will not work. |
| JST XH housing XHP-2 with two SXH-001T-P0.6 crimp contacts and 150 mm of 24 AWG wire | 1 | Footswitch lead for J5. |
| Knob for 6 mm D-shaft | 1 | Fits encoder SW1. |
| Power supply 9 to 12 V DC, 1 A or more, 2.1 x 5.5 mm plug, centre NEGATIVE, regulated, isolated output | 1 | The pedal draws about 5 W. A reversed (centre positive) supply does no harm: the pedal simply stays off. |
| Stand-off M3 x 10 mm, with M3 screws | 4 | Board mounting holes H1 to H4 are 3.2 mm and tied to ground. |
| Die-cast aluminium enclosure, inside at least 160 x 110 mm | 1 | Check connector, display, encoder and LED openings against docs/VT1_board.step before drilling. |
<!-- PARTS:END -->

Datasheets of the main chips, at the makers' sites:
[PGA2500](https://www.ti.com/product/PGA2500) ·
[PCM4220](https://www.ti.com/product/PCM4220) ·
[PCM1794A](https://www.ti.com/product/PCM1794A) ·
[OPA1612](https://www.ti.com/product/OPA1612) ·
[OPA1632](https://www.ti.com/product/OPA1632) ·
[TPS65131](https://www.ti.com/product/TPS65131) ·
[TPS7A47](https://www.ti.com/product/TPS7A47) ·
[TPS7A33](https://www.ti.com/product/TPS7A33) ·
[LM5001](https://www.ti.com/product/LM5001) ·
[AP63203 / AP63205](https://www.diodes.com/part/view/AP63203) ·
[STM32H743VI](https://www.st.com/en/microcontrollers-microprocessors/stm32h743vi.html)

## First power-up

1. Look the board over, then measure VIN to GND with a multimeter: it must not be a short.
2. Power it from a bench supply at 9 V with the current limit at 0.3 A, centre negative. A blank board draws well
   under that. Raise the limit to 1 A once the rails are right.
3. Measure the test points: `+5V0`, `+3V3`, `+7V`, `-7V`, `+5VA`, `-5VA`, `+4VA`, `+3V3A`, and 12.288 MHz on
   `MCLK_OSC`. `+48V` stays near zero until phantom power is switched on from the menu.
4. Program the processor through the SWD header J7 with an ST-LINK (next section). The USB-C socket and BOOT button
   are wired for USB firmware update, but that route is unverified: the processor's built-in USB loader may not accept
   a 12.288 MHz clock. Use SWD.
5. With firmware running: the display lights, `I2S_BCK` shows 6.144 MHz and `I2S_LRCK` 96 kHz. Plug in a microphone,
   set the gain so the level bar peaks around three quarters, and sing: the note name appears and the lamps show
   flat / in tune / sharp.
6. Things to check on the first board, each a one-line change in `firmware/src/board.h` or `audio.c`:
   - knob counts backwards -> `ENC_DIR`
   - processed signal is inverted compared with bypass -> `OUT_POLARITY`
   - received audio noisy or distorted although the analogue side measures clean -> the `CKSTR` bit of SAI block B
     (which clock edge the ADC data is read on)

## Firmware: build and program

A built image is in [firmware/release/](firmware/release/): `vt1.hex`, `vt1.bin` (15,936 bytes, loads at 0x08000000)
and `vt1.elf` (with function names, for a debugger). It is bare-metal C for the STM32H743VIT6: no operating system,
no vendor library, no C library.

**Program the pedal** through the SWD header J7 with an ST-LINK, one of:

- STM32CubeProgrammer: connect, open `firmware/release/vt1.hex`, Download.
- OpenOCD: `openocd -f interface/stlink.cfg -f target/stm32h7x.cfg -c "program firmware/release/vt1.hex verify reset exit"`

**Rebuild it:**

1. Install the Arm GNU toolchain (`arm-none-eabi-gcc`; 14.2.Rel1 was used).
2. In `firmware/`, run `make`. On Windows without make, run `bash build.sh` in Git Bash: it runs the same commands
   and refreshes `release/`.
3. `make flash` programs the result with OpenOCD.

ST's register header files are included in `firmware/cmsis/` (Apache 2.0 licence), so nothing else is needed.

**Values worth knowing** when tuning it to a real voice:

| Where | Name | Meaning |
|---|---|---|
| `dsp/vt_pitch.h` | `VT_PD_FIRST` 0.95 | How readily a shorter period (higher octave) is preferred. Lower it if notes jump down an octave, raise it if they jump up |
| `dsp/vt_pitch.h` | `VT_PD_FOLLOW` 0.93 | Clarity below which a followed note is searched for afresh |
| `dsp/vt_tuner.c` | `VT_CLARITY` 0.80 | Below this the sound is treated as unpitched and left alone. Raise it if consonants warble |
| `dsp/vt_tuner.c` | `VT_HANG` 5 | Analyses (30 ms) a note is held through a dropout |
| `dsp/vt_scale.c` | `VT_HYST` 0.15 | Semitones a held note is favoured by, against flutter between two notes |
| `src/board.h` | `OUT_POLARITY`, `ENC_DIR`, `USE_WATCHDOG` | First-board adjustments |

How the code works, file by file: [firmware/README.md](firmware/README.md).

## Using the pedal

| Control | Action |
|---|---|
| Knob, turn | Change the setting on the bottom line of the display |
| Knob, press | Next setting: key, scale, speed, amount, mic gain, 48 V phantom, output level, A4 reference, info |
| Knob, hold 1 s | Save all settings as the power-on defaults |
| Footswitch, tap | Correction on / off (signal still passes through the pedal, no click, no change in delay) |
| Footswitch, hold 1 s | Wire bypass on / off (relays) |

- **Speed** is how fast a note is pulled onto pitch: "instant" is the hard, robotic effect; 20-60 ms is tight but
  natural; 100 ms and more leaves vibrato and slides almost untouched and only fixes sustained notes.
- **Amount** is how much of the error is removed (100 % = all of it).
- **Scale** limits the target notes. Chromatic corrects to the nearest semitone; pick the song's key and scale to
  stop wrong-note corrections.
- **Output level:** microphone level (default, for a mixer's mic input) or line level.
- In wire bypass the pedal's own phantom power does not reach the microphone; the mixer's does. Leaving bypass with
  phantom on takes 2.5 s while the supply settles in silence.
- Range: 70 Hz to 1100 Hz (low bass to soprano high C).

## What was checked, and what was not

Checked:
- Board: KiCad design rule check 0 violations, 0 unconnected nets, 0 differences between schematic and board;
  electrical rule check 0 violations ([design rule report](fab/docs/VT1_design_rule_check.txt),
  [electrical rule report](fab/docs/VT1_electrical_rule_check.txt), [board statistics](fab/docs/VT1_board_statistics.txt)).
- Lamps and display: no lamp and no tall part stands under the display module (`tools/link.py` refuses to write such a
  board).
- Factory files: Gerber extents, outline, drill sizes, that BOM and pick-and-place list the same 322 parts, and that
  every position and the zip agree with the board (`tools/fabcheck.py`).
- Pitch correction: the 31 checks under [Simulation and tests](#simulation-and-tests).
- Firmware for the processor: all 15 source files compile for the Cortex-M7 against ST's official register headers
  with no warnings (gcc 14.2 and clang 21, `-Wall -Wextra`). 24 compile-time checks in `firmware/src/regcheck.c` confirm
  the register field values against ST's names. It links into a flashable file, `firmware/release/vt1.hex` (15.9 KB of
  the 2 MB flash), with the start-up address and interrupt table in the right places.

Not checked:
- Nothing has been built or measured. The analogue stages were calculated by hand from the datasheets, not simulated.
- The pitch code has only heard synthetic voices. Real voices (breathy, hoarse, very fast runs) will need the
  thresholds in `firmware/dsp/vt_pitch.h` and `vt_tuner.c` tuned by ear.
- The hardware side of the firmware (clocks, audio port, display, flash) has never run on a processor. Expect a day
  or two of bring-up.
- Processor load is an estimate (well under half of the 400 MHz core). The "info" setting shows the measured
  audio-interrupt load.
- The oscillator Y1 is a general-purpose part. If measurements show clock jitter limiting the converters, fit a
  low-phase-noise 12.288 MHz oscillator in the same 3.2 x 2.5 mm footprint.
- No EMC, safety or environmental testing. That is required before selling the pedal.

## Changing the design

The circuit lives in `tools/circuit.py` (parts, values, nets, part numbers). `tools/pcb.py` places the parts and
prepares the board for routing with [Freerouting](https://github.com/freerouting/freerouting) 1.8.0 (not included:
download its jar from the Freerouting releases page), `tools/sch.py` draws the schematic, `tools/release_check.sh`
runs all KiCad checks, and `tools/fab.sh` + `tools/bom.py` + `tools/fabcheck.py` rebuild and verify `fab/`. If a
fixed part moves a few millimetres after routing, `pcb.py shift` and `pcb.py finish` lead its tracks along.
`tools/pages.py` and `tools/readme_parts.py` refresh the pictures and the parts list on this page. The scripts expect
KiCad 10 in its default per-user folder on Windows; set `KICAD_DIR` if yours is elsewhere. The KiCad files in `kicad/`
can also be edited by hand in KiCad 10, but then the scripts must not be re-run or they overwrite the edits.

## What is in this repository

| Folder | Contents |
|---|---|
| `fab/` | Everything the factory needs: `VT1_gerbers.zip` (and the same files unzipped in `gerbers/`), `assembly/` (BOM, pick-and-place, assembly drawing, off-board parts), `docs/` (schematic PDF, board PDF, 3D model, renders, check reports) |
| `kicad/` | The KiCad 10 project: `vt1.kicad_pro`, schematic (7 sheets), routed board `vt1.kicad_pcb` |
| `firmware/` | C source for the STM32H743, built image, tests, demo sound files |
| `images/` | The pictures on this page |
| `tools/` | The Python scripts that generated the schematic, board and factory files |
