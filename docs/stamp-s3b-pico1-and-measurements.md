# Stamp-S3B — PICO-1 library check + Stamp-S3A measurement list (2026-12-02)

Continues `Stamp-S3B_HANDOFF.md` "Next actions" 1 and 2. The KiCad 7 library built from these findings is in `hardware/lib` (see its README).

Evidence tags: **[M5]** M5Stack docs/files · **[ESP]** Espressif datasheet/library · **[E]** engineering judgement · **[U]** unverified, needs checking.

## 1. ESP32-S3-PICO-1 symbol and footprint

**Source.** Espressif official KiCad library `espressif/kicad-libraries`, commit `d5b68fd9`, 2026-11-16 [ESP]
- Symbol `Espressif:ESP32-S3-PICO-1`. Keywords cover N8R2 and N8R8. Datasheet link: documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf
- Footprint `PCM_Espressif:LGA-56-1EP_7x7mm_P0.4mm_EP4x4mm`: 56 pads at 0.22 × 0.65 mm with 0.4 mm pitch. Pin 1 is at the top of the left side, and pins run counter-clockwise. EP pad 57 is 4 × 4 mm with a 3 × 3 array of 1.03 mm paste windows.
- **No 3D model** in the library for this package [ESP]. Make a 7 × 7 × 0.96 mm box until Espressif publishes a STEP [E].

**Package.** LGA56 (drawing "LGA-7×7-57" includes EP), 7 × 7 mm, 0.96 mm nominal height, MSL 3 [ESP].
**N8R8.** 8 MB **quad** flash and 8 MB **octal** PSRAM, VDD_SPI 3.3 V. Rated −40 to 65 °C, or 85 °C with PSRAM ECC on, which costs 1/16 of the PSRAM [ESP]. Stamp-S3A is rated 0–40 °C [M5], so the 65 °C limit doesn't constrain this design.
**Integrated parts.** 40 MHz crystal, flash, PSRAM and RF matching are all inside the SiP [ESP]. No external crystal is needed, so the S3A crystal area becomes free.

### Pins the S3B needs (all bonded out on the LGA) [ESP]
| Signal | GPIO | LGA pin | Notes |
|---|---|---|---|
| CHIP_PU | — | 4 | Datasheet RC: 10 kΩ / 1 µF. Never float |
| BOOT button | G0 | 5 | Strap, internal pull-up |
| USB D− / D+ | G19 / G20 | 25 / 26 | |
| WS2812 | G21 | 27 | |
| J1 pins 9–11 | G16 / G17 / G18 | 22 / 23 / 24 | G18 is also the CS 0 Ω option |
| AW35122 EN (BL + RGB power) | G38 | 43 | |
| LCD RS/DC | G45 | 51 | Strap, see below |
| LCD MOSI | G48 (SPICLK_N) | 36 | |
| LCD SCK | G47 (SPICLK_P) | 37 | |
| RF | LNA_IN | 1 | 50 Ω line |
| Power | VDD3P3 2,3 · VDD3P3_RTC 20 · VDD3P3_CPU 46 · VDDA 55,56 · GND EP 57 | | |

### Not available on N8R8 [ESP]
Datasheet Table 2-1 note 4: SPICS1 (**G26**, pin 28) and **G33–G37** (pins 38–42) are wired to the octal PSRAM. The symbol still draws pins 38–42 as GPIO, so mark them no-connect in the schematic.
- ~~**[U]** Check against `Stamp-S3B_pinmap.csv` that no edge pad on the S3A is routed to G26 or G33–37.~~ **Checked 2026-12-02:** the edge pads use G0–15 and G39–46 only [M5], so there's no conflict.

### Findings that affect the design
1. **G47/G48 run at 3.3 V on N8R8** [ESP]. Their supply is VDD3P3_CPU by default, or VDD_SPI, chosen by eFuse `EFUSE_PIN_POWER_SELECTION`. The 1.8 V warning in the S3 datasheet applies only to R8V/R16V parts. On N8R8 both supplies are 3.3 V, so SCK and MOSI on G47/G48 are 3.3 V either way. The reroute holds.
2. **G45 strap.** With `EFUSE_VDD_SPI_FORCE` = 0, G45 = 0 selects VDD_SPI = 3.3 V and G45 = 1 selects 1.8 V [ESP]. The spec's **10 k pull-down on RS/G45 is correct and required**: a 3.3 V PSRAM booted at 1.8 V will fail. Nothing on the FPC side may pull DC high during reset.
   - **[U]** Read whether Espressif burns `VDD_SPI_FORCE` on PICO-1-N8R8. Run `espefuse.py summary` on the first sample and record `VDD_SPI_FORCE` and `VDD_SPI_TIEH`. The pull-down stays either way.
3. **Library discrepancy, VDD_SPI pin 29.** The KiCad symbol types it `no_connect`, but the datasheet lists it as a power **output** (VDD3P3_RTC through 14 Ω RSPI) [ESP]. Edit the local copy of the symbol to `power_out`. Fit a 0402 decoupling footprint to GND and connect nothing else. Value per the PICO-1 reference schematic **[U]**: the PDF extract shows values as TBD, so default to 1 µF DNP-able [E].
4. **NC pins** 30–35, 53, 54: leave unconnected [ESP].
5. **Boot strap.** GPIO0 = 1 gives SPI boot. GPIO0 = 0 with GPIO46 = 0 gives download mode [ESP]. Same as on the S3A [M5], so there's no change.
6. **GPIO3** has no internal pull [ESP]. It only matters if the JTAG-select eFuse is burned, which it is not by default. Behaviour is identical to the S3FN8 on the S3A [E].
7. **RF matching.** The SiP is internally matched. The datasheet peripheral schematic shows a pi network with TBD values [ESP]. Keep a 0201/0402 C-L-C pi pad set: 0 Ω series, shunts DNP [E]. Tune after the antenna MPN is known (§2, item 2).
8. **LCD RST from CHIP_PU via 1 k.** Fine for a CMOS RST input. It adds a load on the CHIP_PU RC node, so check the CHIP_PU rise time on the first board [E].

### Layout implications for later [E]
- 0.4 mm LGA with 0.22 mm pads: 0.1 mm track/space and via-in-pad (filled, capped) under the EP are within JLC capability. A 26 × 18 mm board with back-side FPC connectors and both castellation rows needs **4 layers**.
- The QFN56 (S3FN8) and the LGA56 are the same 7 × 7 mm size, so the S3A's chip placement can be reused. Pin order differs, so the fan-out needs re-routing.

## 2. What to measure on a physical Stamp-S3A (S007-V033)

**What M5Stack already publishes.**
- Size 26.0 × 18.0 × 4.7 mm. LCD connector 0.5 mm pitch, 12P or 8P [M5].
- Antenna: "2.4 GHz 3D antenna" [M5].
- Datasheets page lists the MUN3CAD01-SC regulator [M5].
- RGB LED power is shared with the FPC backlight (AW35122 on G38) [M5].
- Schematic `Sch_StampS3_v0.3.3.pdf` [M5].
- KiCad footprints in `m5stack/M5_Hardware` (commit `98f478a2`, 2026-11-26) [M5]:
  - `Stamp-S3-SMD`: pads 1–17 left at x −8.6, 18–28 right at x +8.6, 1.27 mm pitch, 1.8 × 0.8 mm. **Pads 29 and 30 are 0.6 mm round pads at the bottom edge (−7.0, 11.4) and (−5.5, 11.4). Pad 31 is a 3 × 3 mm rectangle at (−2.33, −1.09) under the module.**
  - `Stamp-S3_PIN2.54_DIP`: the odd pads 1–17 form the 9-pin row and the even pads 18–28 form the 6-pin row, 1.0 mm drill, rows 15.24 mm apart.
  - `Stamp-S3.step` is also there.
  - **[U]** These footprints are named for the **Stamp-S3 (S007)**, not the S3A. The measurements below confirm whether the S3A matches.

Tools: calipers, a microscope or macro camera with a scale in frame, a DMM in continuity and diode mode, and a USB power meter.

| # | Measure | How | Why |
|---|---|---|---|
| 1 | **FPC J3 (8P) / J1 (12P): which footprint is populated, or are both bare pads?** | Photo of the back with a scale | Decides BOM and which connector the S3B fits |
| 2 | FPC connector type: top or bottom contact, flip-lock or slide, body height, marking/MPN | Microscope. Height with calipers from PCB to the top of the body | MPN and footprint, and keeps mounting height the same |
| 3 | **FPC pin 1 location and body XY** from a datum (M2 hole centre, or pad 1 of the castellation) | Calipers, plus a photo overlay on the outline | Same position requirement |
| 4 | FPC pin order vs GPIO | Continuity from each FPC pin to the ESP pins / AW35122 / CHIP_PU / GND / 3V3 | Confirms the spec's [M5] pin order before rerouting |
| 5 | **Antenna MPN**: markings, L × W × H, feed and ground pads, keep-out extent, matching parts (count, positions, values if marked) | Microscope both sides. Measure the keep-out copper-free area | PICO-1 antenna footprint and pi network |
| 6 | **Regulator: JW5712 vs MUN3CAD01-SC** | Top marking, package size, separate inductor present or not. MUN3CAD01 is an integrated-inductor module | Footprint and BOM. Docs say MUN3CAD01-SC [M5]; units may differ |
| 7 | 3V3 rail and input behaviour | DMM on 3V3 when on USB and on 5V-IN. USB meter current idle vs Wi-Fi | Baseline to compare the S3B against |
| 8 | **Pads 29 / 30 / 31 nets** | Continuity from each to GND, 3V3, 5V, G0, EN/CHIP_PU, USB D±, U0TX/RX. Diode-mode reading to GND for unknowns | Pad 31 is probably GND/thermal, 29/30 probably test pads **[U]**. The S3B must keep them on the same nets |
| 9 | Castellation geometry | Half-hole diameter, pad length on top and bottom, edge-to-centre distance | Check against the M5 SMD footprint |
| 10 | DIP hole positions/diameter, M2 hole centre and diameter | Calipers, or a flatbed scan at 1200 dpi | Mechanical compatibility |
| 11 | PCB thickness, and back-side max component height outside the FPC | Calipers | So SMD-mounted S3Bs sit flat on the same host boards |
| 12 | Shell/cover: present? Light-pipe position over the WS2812; button cap position over G0 | Photos, calipers | WS2812 and button XY must match the shell |
| 13 | USB-C connector: mid-mount or top-mount, pin count, CC resistors (5.1 k?) | Microscope, DMM CC1/CC2 to GND unpowered | Footprint and cable compatibility |
| 14 | AW35122 marking and loads | Continuity from its output to the WS2812 VDD and the FPC BL pin | Confirms the [M5] shared-supply note |
| 15 | CHIP_PU R and C (if markings exist) and the ESD parts on USB | Microscope. R in circuit is approximate | Copy the S3A's reset timing |
| 16 | Layer count (if visible) | Look at the board edge under the microscope, or check via-in-pad density | Sanity check for the 4-layer assumption |

**Do first:** 1, 3, 5, 6, 8. These unblock the schematic and footprint choices. The rest can follow.
