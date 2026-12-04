# HANDOFF: Stamp-S3B development (session swap)

**Date:** 2026-12-02 · **Scope:** Stamp-S3B only · **Status:** design spec rev A0; KiCad 7 library (PR #2) and **schematic rev A0** (`hardware/Stamp-S3B.kicad_sch`, 134 netlist checks pass) done; layout not started; nothing built or measured yet

**Opener for the new chat:**
> "HANDOFF: Stamp-S3B. Read the attached handoff (and spec/CSV if attached). Continue from 'Next actions'. This is a standalone development: don't tie it to the Cardputer ADV clone (S3Puter_XL), ReduxOS or any other project."

**Attach to the new chat:** this file, `Stamp-S3B_design_spec.md` and `Stamp-S3B_pinmap.csv`. Section 9 summarises the spec in case the attachments are missing.

---

## 1. Goal (as stated)
- Develop a **Stamp-S3B**: an M5Stack **Stamp-S3A (SKU S007-V033)** variant with **octal PSRAM**.
- **Full hardware compatibility** with the Stamp-S3A: same outline, edge pads (1.27 mm and 2.54 mm), mounting, USB-C, button, LED, back-side LCD FPC footprints, and power and strap behaviour.
- Built **from the Stamp-S3A docs**. A **new, standalone development**, kept separate from other projects.

## 2. How we got here
1. The Stamp-S3A uses an **ESP32-S3FN8**: 8 MB in-package flash and **no PSRAM die**. It isn't fused off, and nothing can be unlocked. PlatformIO's "512 KB" is the S3's internal SRAM; the linker gives ~320 KB (327,680 bytes) to static data.
2. Octal PSRAM takes **GPIO33–37**. On the S3A those carry five display signals on the back-side FPC.
3. Options considered: quad PSRAM (2 MB, binary-compatible) vs octal (8 MB, display pins remapped). **Chosen: octal 8 MB**, with the display signals rerouted on-module. The connectors stay identical.

## 3. Verified source facts (all M5Stack or Espressif)
**Stamp-S3A product page** (docs.m5stack.com/en/core/Stamp-S3A):
- ESP32-S3FN8, 8 MB flash, 2.4 GHz **3D antenna**, WS2812B-2020 RGB LED, programmable button, USB-C, input DC 5 V.
- 23 GPIOs on the edge: **G0–G15, G39, G40, G41, G42, G43, G44, G46**; 2.54 mm and 1.27 mm pitch.
- **LCD FPC: 0.5 mm pitch, 12-pin or 8-pin**, reserved SPI TFT interface on the back.
- RGB LED power is shared with the FPC backlight supply.
- Operating temperature **0–40 °C**; size **26.0 × 18.0 × 4.7 mm**; 2.9 g.
- Power: sleep 88.82 µA (USB-C) / **6.84 µA (VIN_5V)**; standby 25.54 / 25.53 mA.
- Straps: G0 pulled up, G46 internally pulled down; don't pull G46 high before boot.
- Versus the Stamp-S3: improved antenna, 4.0 × 3.0 × 2.0 mm button, lower sleep current.
- **Discrepancy:** the S007-V033 spec page lists **DC-DC MUN3CAD01-SC**, but the linked schematic shows a **JW5712**.

**Schematic `Sch_StampS3_v0.3.3.pdf`** (linked from the S3A page; read visually):
- U1 ESP32-S3FN8; 40 MHz crystal X1; antenna π-net ANT1–L6 0R–C19–C20 NC–C2 2.2 pF–L1 2.7 nH–C1 1.8 pF–LNA_IN.
- **LCD block:** U2 **AW35122FDR** load switch, VIN = VDD_3V3, **EN = DISP_BL (GPIO38)**, VOUT = **BL_3V3**.
  - **J3 (8-pin, HDGC 0.5K-HX-8PWB):** 1 DISP_CS, 2 VDD_3V3, 3 DISP_SCK, 4 DISP_MOSI, 5 DISP_RS, 6 DISP_RST, 7 GND, 8 BL_3V3.
  - **J1 (12-pin, HDGC 0.5K-HX-12PWB):** pins 1–8 as J3, 9 GPIO16, 10 GPIO17, 11 GPIO18, 12 VIN_5V. Both are marked "/NC".
  - **DISP_RST G33, DISP_RS G34, DISP_MOSI G35, DISP_SCK G36, DISP_CS G37, DISP_BL G38.**
- **RGB LED:** U3 WS2812, DI = **GPIO21** (SK_DIN), **VDD = BL_3V3**, C17 10 µF.
- **Button:** S1 SMT_SW_1TS026A on GPIO0; R4 10 kΩ pull-up; D1 ESD (PESDNC2FD3V3B).
- **Header M1 "STAMP-S3M"** (28 pins); D2 ESD on 3V3; R5 510 Ω in series with TX (G43).
- **DCDC:** U4 **JW5712**, IOUT 0–0.6 A; L4 MWTC201608S2R2 (2.2 µH); C16 10 µF + C18 100 nF in; C21/C22/C25 10 µF + C15 1 nF out; EN = VIN via R16 100 kΩ; VSEL1–3 to VIN_5V.
- **EN:** R7 10 kΩ to VDD_3V3, C23 1 µF.
- **USB-C:** J2 (A6/B6 D+, A7/B7 D−), CC 5.1 kΩ (R1/R2), **F1 PPTC 6 V/1 A** to VIN_5V, D14 PESDNC2FD5VB, D3/D4 PESDNC2FD3V3B on D±, L5 common-mode choke, **JP2/JP3 = USB_DU_N/P test pads**, PHD1 3 mm hole to GND.

**Dimension drawing `STAMP-S3A.pdf`:** body 24 mm + USB-C = 25.95 mm; width 18; height 4.7 (PCB ~1 mm); **M2 hole 8.5 mm from the bottom edge, 4.5 mm from the side** (back view); 3D antenna at the top edge, USB-C at the bottom.

**M5_Hardware repo** (github.com/m5stack/M5_Hardware):
- Symbol `M5STAMPS3` (pad: net): 1–10 G1–G10, 11 GND, 12 G11, **13 5V**, 14 G12, 15 G13 (SDA label), 16 G14, 17 G15 (SCL label), 18 GND, 19 G39, 20 G0, 21 G40, 22 EN, 23 G41, 24 G44 RX, 25 G42, 26 G43 TX, 27 G46, 28 3V3.
- Footprint `Stamp-S3-SMD.kicad_mod`: left pads 1–17 at x −8.6, y −10.16→+10.16 (1.27 mm pitch); right pads 18–28 at x +8.6, **bottom to top** y +10.16→−2.54; extra pads 29 (−7, +11.4), 30 (−5.5, +11.4), 31 (−2.33, −1.09, rectangular). Also `Stamp-S3-DIP`, `Stamp-S3_PIN1.27_Socket`, `Stamp-S3_PIN2.54_DIP`.
- Structure: `Products/S007-V033_Stamp-S3A/Structures/Stamp-S3A.stl`.

**Espressif:**
- **ESP32-S3-PICO-1** (datasheet v1.1): SiP with a **40 MHz crystal, 8 MB quad flash, up to 8 MB PSRAM**, decoupling and RF matching inside. Variants: **N8R2** (2 MB quad, −40–85 °C) and **N8R8** (8 MB **octal**, **−40–65 °C, or 85 °C with PSRAM ECC at 1/16 less capacity**). SPI voltage 3.3 V for both. 7 × 7 mm LGA-56.
- ESP32-S3 datasheet: **octal SPI uses five more GPIOs (GPIO33–37)** than quad.
- WROOM-1/1U lineup includes N4R8/N8R8/N16R8 and N16R16VA8 (1.8 V "V" type; G47/G48 at 1.8 V).

## 4. Design decisions (rev A0)
| # | Decision | Rationale |
|---|---|---|
| D1 | SoC = **ESP32-S3-PICO-1-N8R8** | Octal 8 MB, 3.3 V SPI, crystal and flash inside, fits the 26 × 18 mm board |
| D2 | Edge pads, footprint, outline, mounting hole, USB-C, button, LED, AW35122, ESD, π-net copied from the S3A | Full hardware compatibility |
| D3 | FPC connectors J1/J3 same part, position and pin order | Mechanical and electrical compatibility |
| D4 | **Display remap:** SCK→**G47**, MOSI→**G48**, RS→**G45**, BL stays **G38**; J1 pins 9–11 stay G16/G17/G18 | Only G38, G45, G47 and G48 are free; G16–18 belong to J1 |
| D5 | **DISP_RST from CHIP_PU via 1 kΩ** (no GPIO); firmware uses SWRESET | GPIO shortfall |
| D6 | **DISP_CS tied low via 0 Ω (default)**; option CS-G: 0 Ω to G18 (loses J1 pin 11 GPIO18) | GPIO shortfall; one device on the FPC bus; SPI mode 3 |
| D7 | **G45 10 kΩ pull-down** (strap: low = 3.3 V VDD_SPI); optional eFuse `espefuse.py set_flash_voltage 3.3V` (irreversible) | Boot safety with RS on a strap pin |
| D8 | Forbid "V" 1.8 V PSRAM parts | G47/G48 must stay 3.3 V |
| D9 | Buck: ~~JW5712~~ → **TPS62840YBGR** (rev B, 2026-12-02); VSET 267 k = 3.3 V; L4/EN as the S3A | The JW5712 has no public ball map and isn't stocked; TPS62840 is documented, stocked, 60 nA Iq |
| D10 | 4-layer, ~1.0 mm, ENIG, castellated 1.27 mm; π-net fitted 0 Ω/NC/NC, tuned on a VNA | PICO-1 has internal matching; antenna and housing need tuning |
| D11 | Firmware: PlatformIO `qio_opi`, 8 MB flash, `-DBOARD_HAS_PSRAM`, `-DSTAMP_S3B=1`; ESP-IDF `SPIRAM_MODE_OCT`, 80 MHz; display profile SCK 47 / MOSI 48 / DC 45 / CS −1 / RST −1 / BL 38, SPI mode 3, 40 MHz first | Firmware side of D4–D6 |
| D12 | Runtime S3A/S3B detection through PSRAM size (8 MB) | One firmware image for both |

**Compatibility statement:** edge-only firmware runs unchanged (plus PSRAM). Firmware that drives a display through the back FPC needs the S3B display profile. Full binary compatibility is only possible with quad PSRAM (N8R2, 2 MB), which was **rejected** in favour of octal 8 MB.

## 5. GPIO budget (N8R8)
- Available: 0–21, 38–48. **Internal: 26–37** (flash/PSRAM).
- Edge 23 (G0–15, 39–44, 46) + USB 2 (19/20) + LED 1 (21) + J1 aux 3 (16/17/18) = 29.
- Free: **G38, G45, G47, G48 (4)** for six display signals, so RST and CS are handled without a GPIO (D5/D6).

## 6. Open items (unverified)
1. ~~PICO-1 **LGA-56 pin numbers** and land pattern; confirm G16–18, G38, G45, G47 and G48 are bonded out on the N8R8. Get Espressif's KiCad library.~~ **Closed 2026-12-02.**
   - All seven are bonded out.
   - KiCad 7 symbol and footprint are in `hardware/lib`.
   - Findings are in `docs/stamp-s3b-pico1-and-measurements.md` §1.
2. Real S3A measurements: which FPC connector is fitted (J1/J3), its exact position and pin 1; antenna MPN and keep-out; **which regulator is fitted** (JW5712 vs MUN3CAD01-SC); what pads **29/30** connect to (USB D±?) and **31** (GND?).
3. **CS-tied-low** behaviour on the actual target panel (ST7789-class); SPI mode 3.
4. PlatformIO board ID `m5stack-stamps3` in the installed espressif32 version.
5. `espefuse set_flash_voltage` syntax for the S3 in the current esptool.
6. Sleep current with octal PSRAM (S3A reference: 6.84 µA from VIN_5V).
7. **PICO-1-N8R8 sourcing (checked 2026-12-02):**
   - Espressif's forum reports it isn't readily available at DigiKey, Mouser or LCSC. Distributors list 2,000-piece reels.
   - **Plan B:** bare **ESP32-S3R8**, QFN56 7×7 mm, octal PSRAM inside. LCSC/JLC C2913194, in stock (Extended part).
     - Needs an external quad flash and the S3A's 40 MHz crystal arrangement.
     - Same GPIO budget. G47/G48 at 3.3 V (not the R8V).
     - Only the U1 block of the schematic changes.
   - Castellation DFM at 1.27 mm still open.
8. 3V3 drop during Wi-Fi TX with PSRAM active on the 0.6 A buck.
9. No FCC/CE certification: personal/dev use unless tested.
10. ~~**JW5712 (U4):**~~ **Resolved:** replaced by TPS62840YBGR (D9 rev B). Old note: WLCSP8, 1.6 × 0.9 mm per JoulWatt.
    - Ball map not found in any datasheet we could reach. Schematic pin numbers 1–8 are placeholders.
    - Not found at LCSC.
    - Decide: get the datasheet, or switch to a stocked ultra-low-Iq buck (needs the owner's OK; changes D9).
11. ~~**AW35122FDR (U2):**~~ **Resolved 2026-12-02** from the Awinic datasheet (LCSC C5125911):
    - Terminals in top view: A1 OUT, A2 IN, B1 GND, B2 EN. EN has a 7.1 MΩ internal pull-down; VIH is 1.2 V.
    - Land: 4 × Ø0.23 mm NSMD pads at 0.5 mm pitch.
    - Footprint `Awinic_FCDFN-4_1x1mm_P0.5mm`.
    - Note: Awinic recommends C_OUT 0.1–1 µF, but the S3A fits C17 = 10 µF on BL_3V3. Kept as the S3A does [M5]; check the switch-on slew at bring-up.
    - **Cross-checked 2026-12-02 (Claudius)** against Awinic AW3512/AW35122 datasheet V1.0 (Jul 2019): pins, pads, 0.05 mm mask, 7.1 MΩ pull-down and VIH 1.2 V all match U2 and its footprint.
      - Extra: QOD 75 Ω typ (AW35122); t_R 165 µs at 3.6 V. M5 schematics using AW35122FDR (Stick S3, PaperMono) show the same A1/A2/B1/B2 map with 10 µF on the output [M5].
      - 10 µF inrush ≈ 10 µF × 3.3 V / 165 µs ≈ 0.2 A, well inside the 1.5 A rating; QOD discharges it with τ ≈ 0.75 ms [E].
12. **Footprints, updated 2026-12-02.** Now resolved from manufacturer drawings:
    - **J1/J3:** HDGC 0.5K-HX drawing; land table A/B/E/F per pin count.
    - **L5:** Sunlord SDCW2012-2-900TF (C54888). Land and windings (1)-(2), (4)-(3) per the Sunlord datasheet.
    - **S1:** XUNPU TS-1088-AR02016 (C720477, JLC basic), 4 × 3 × 2.0 mm.
    - Only **ANT1** is left. The S3A's 3D (PIFA-style) antenna looks M5-specific: measure it (item 5), or choose a stocked chip antenna in the antenna end.
    Earlier list: J1/J3 FPC (HDGC 0.5K-HX-8PWB C2919492 / -12PWB; need the drawing), L5 CMC, S1 button, ANT1, U2 AW35122 (LCSC C5125911; need the pin map).
    - J2 now has a footprint (HRO pattern, see 13). U4 and F1 now have footprints.
13. **Geometry derived from M5 files (spec §7.1).** Still [U]:
    - **USB-C MPN:** HRO pattern, but the S3A's tab slots are 0.4 mm wide where HRO uses 0.6 mm.
    - **M2 hole diameter.**
    - **Back-side FPC zone and orientation.**
    - **Antenna size and keep-out.** The top side is held free above y = −6.3.
      - Provisional split of the antenna end [E][U]: the antenna keep-out covers x ≥ −0.5, and S1 sits top-left (−3.8, −9.3).
      - J1 and J3 sit side by side on the bottom in M5's Eco1 zone; that's where 15.2 mm of width fits both.
    - **FPC pin-1 orientation and the exact J1/J3 positions:** measure.

14. **Claudius PCB review (df456e6), handled 2026-12-02:**
    - **Major: 23 parts on B.Cu.** The module must solder flat by its castellations, and a second assembly side costs more.
      - **Routing is held** until measurement item 11 (S3A underside) is done. If the underside is bare outside the FPC zone, move everything to the top.
      - **What-if run** (`S3B_ALL_TOP=1 scripts/gen_pcb.py`): at today's density **13 parts don't fit on the top**: F1, U4, C16, C22, C25, R9–R12, C17, R4, D1, R5.
      - So single-sided needs a density change: 0201 passives, fewer or larger output caps (e.g. 1 × 22 µF 0603 for C21/C22/C25), and dropping the DNP R11 CS option [E].
    - **Minor, done:**
      - Antenna keep-out rule area added: x −6.9…9.5, y −12.5…−7.7, all 4 copper layers; tracks, vias and pours forbidden [E][U: antenna size].
      - C16 moved to 0603.
      - The bottom side under J2 is now usable; only J2's tab and peg holes block it.
    - ~~**Still open:** the U2/J1/J3 footprints.~~ **Done 2026-12-02:** all three from manufacturer drawings (items 11, 12).

**Requests (Claudius / the owner), 2026-12-02.** ~~These need web access that waited on an approval.~~ **All three answered 2026-12-02** (items 11, 12):
1. AW35122FDR datasheet (LCSC C5125911, `lcsc.com/datasheet/C5125911.pdf`): pin numbers for VIN/VOUT/EN/GND and the FCDFN 1×1-4L land pattern.
2. HDGC 0.5K-HX-8PWB (C2919492) and 0.5K-HX-12PWB drawings: pad pitch/size, mounting tabs, body outline. Needed for the J3/J1 footprints.
3. An LCSC/JLC-stocked 0402 or 0603 USB 2.0 common-mode choke with its pin-out (L5), and a 4.0 × 3.0 × 2.0 mm tactile switch (S1).

## 7. Risks (top)
Host firmware expecting G33–37 for the display; CS-low incompatibility; G45 strap pulled high by a host; RF below the S3A; regulator discrepancy; PSRAM limited to 65 °C (fine for the S3A's 0–40 °C rating); castellation yield; PICO-1 sourcing.

## 8. Next actions (in order)
1. ~~Pull the Espressif PICO-1 KiCad symbol and footprint; resolve open item 1.~~ **Done 2026-12-02.** See `hardware/lib/README.md`; rebuild with `scripts/build_lib.sh`.
2. Measure a physical Stamp-S3A (open item 2); photograph both sides.
3. ~~KiCad schematic~~ **Done 2026-12-02 (rev A0).**
   - Files: `scripts/gen_schematic.py` → `hardware/Stamp-S3B.kicad_sch`.
   - Checked by `scripts/check_schematic.py` against the pinmap and spec §4–§6: 134 checks, 0 failures.
   - ~~Open: U2 pin numbers and the footprints in §6 item 12.~~ Done 2026-12-02.
   - Rev B: U4 is the TPS62840; the module edge footprint is derived; 188 checks pass.
4. ~~Footprint from M5's `Stamp-S3-SMD` + `Stamp-S3-DIP`~~ **In `hardware/lib`** (PR #2). The 2.54 mm DIP is `Stamp-S3_PIN2.54_DIP`.
5. 4-layer layout.
   - **Provisional placement done 2026-12-02** (`hardware/Stamp-S3B.kicad_pcb`, `scripts/gen_pcb.py`): 39/45 parts placed.
   - DRC: only the 2 J2 front-tab edge errors (§6 item 13) plus unrouted nets.
   - Next: S3A measurements → footprints in §6 item 12 → route → DRC → fab DFM → build 5 units.
6. Bring-up B1–B12 (§10 of the spec): continuity, rails, boot/USB, 8 MB PSRAM memtest + 3V3 under TX, 100× G45 strap test with a panel, FPC display at 40/80 MHz, option CS-G, LED/backlight, RF A/B vs the S3A, carrier fit (1.27 SMD, 2.54 DIP, M2), sleep current, 60-min thermal.

## 9. Files produced (this session)
- `Stamp-S3B_design_spec.md`: full rev A0 spec covering compatibility, architecture, edge pads, FPC remap, GPIO budget, circuit blocks, PCB, firmware profile, BOM, risks, bring-up B1–B12, sources.
- `Stamp-S3B_pinmap.csv`: every edge pad, FPC pin and on-board signal, with S3A GPIO vs S3B net.

## 10. Sources
- https://docs.m5stack.com/en/core/Stamp-S3A
- https://docs.m5stack.com/en/products/sku/S007-V033
- https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1150/Sch_StampS3_v0.3.3.pdf
- https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1150/STAMP-S3A.pdf
- https://github.com/m5stack/M5_Hardware
- https://www.espressif.com/sites/default/files/documentation/esp32-s3-pico-1_datasheet_en.pdf
- https://documentation.espressif.com/ESP32-S3_Datasheet_En.html
- https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/
