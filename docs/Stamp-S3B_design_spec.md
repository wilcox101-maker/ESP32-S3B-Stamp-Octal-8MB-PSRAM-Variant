# Stamp-S3B: a Stamp-S3A-compatible module with 8 MB octal PSRAM

**Design specification rev A0 · 2026-12-02 · standalone development, not tied to any existing project**

The Stamp-S3B is a drop-in hardware replacement for the M5Stack Stamp-S3A (SKU S007-V033). It uses the same outline, the same 28 edge pads at 1.27 mm, the same mounting hole, USB-C, button, RGB LED, both back-side LCD FPC footprints, and the same power and strap behaviour. It adds **8 MB of octal PSRAM** by replacing the ESP32-S3FN8 with an **ESP32-S3-PICO-1-N8R8**.

### Evidence tags
| Tag | Meaning |
|---|---|
| [M5] | Taken from M5Stack sources: the Stamp-S3A product page, the `Sch_StampS3_v0.3.3.pdf` schematic linked from it, the `STAMP-S3A.pdf` dimension drawing, and the `M5_Hardware` KiCad library (`M5STAMPS3` symbol, `Stamp-S3-SMD` footprint) |
| [ESP] | Taken from Espressif datasheets (ESP32-S3, ESP32-S3-PICO-1 v1.1) |
| [E] | Engineering decision or estimate |
| [U] | Unverified. Check before layout or fabrication |

---

## 1. Compatibility summary

| Interface | Stamp-S3A | Stamp-S3B | Compatible? |
|---|---|---|---|
| Outline and mounting | 24.0 × 18.0 mm PCB; 25.95 mm including the USB-C; 4.7 mm tall; M2 hole 8.5 mm from the bottom edge and 4.5 mm from the side [M5] | Same | **Yes** |
| 28 edge pads (1.27 mm, plus 2.54 mm DIP option) | Pinout in §3 [M5] | Identical nets and positions | **Yes** |
| USB-C (native USB on G19/G20, CDC/JTAG) | [M5] | Same | **Yes** |
| Button on G0, RGB LED (WS2812B-2020) on G21, LED powered from BL_3V3 | [M5] | Same | **Yes** |
| Strap pins G0 and G46 | G0 pulled up, G46 pulled down [M5] | Same, plus G45 pulled down (§5) | **Yes** |
| Back-side LCD FPC: J3 8-pin and J1 12-pin, 0.5 mm pitch | Pinout in §4 [M5] | **Same connectors, positions and pin order** | **Yes, electrically and mechanically** |
| FPC GPIO numbering | DISP_* on G33–G38 | Rerouted to G45, G47 and G48; G38 unchanged (§4) | **Firmware change only** |
| PSRAM | None | **8 MB octal** | New |

**Software:** any firmware that doesn't use the back-side FPC display runs unchanged, and gains PSRAM once PSRAM is enabled in the build. Firmware that drives a display through the FPC (for example on a Cardputer-class host) needs the S3B display pin profile in §8.

**Why the display pins must change:** octal PSRAM occupies **GPIO33–GPIO37** [ESP]: "Octal SPI occupies five more GPIOs (GPIO33∼GPIO37) than Quad SPI." On the S3A those five carry DISP_RST, DISP_RS, DISP_MOSI, DISP_SCK and DISP_CS [M5]. No layout can keep both octal PSRAM and those GPIO numbers, so the S3B reroutes the signals inside the module.

---

## 2. Architecture

```
 USB-C ─ CMC L5 ─ ESD ─┬─ D+/D− ───────────────────────────► G19/G20 (native USB)
   VBUS ─ PPTC 1 A ─ ESD ──► VIN_5V ◄────────── edge pad 13 (5V)
                              │
                              ▼
                 Buck 5 V → 3.3 V, 0.6 A (JW5712 class) ─► VDD_3V3 ─► edge pad 28 (3V3)
                              │                               │
                              │      EN: 10 kΩ / 1 µF RC ─────┼─► CHIP_PU ─► edge pad 22 (EN)
                              │                               │       └──(1 kΩ)──► DISP_RST (FPC)
                              ▼                               ▼
        ┌────────────── ESP32-S3-PICO-1-N8R8 (SiP, 7 × 7 mm LGA) ──────────────┐
        │  40 MHz crystal + 8 MB quad flash + 8 MB octal PSRAM inside           │
        │  GPIO26–37: internal flash/PSRAM bus (not routed)                     │
        └──┬────────┬───────────┬──────────┬────────────┬──────────────────────┘
           │        │           │          │            │
   edge pads    G21 ─► WS2812  G0 ─ button  LNA_IN ─ π-match ─ 3D antenna
   (23 GPIO)        (VDD = BL_3V3)  + 10 kΩ pull-up
           │
           │  FPC (J3 8-pin, J1 12-pin, back side)
           ├─ G47 ─► DISP_SCK      G48 ─► DISP_MOSI     G45 ─► DISP_RS (10 kΩ pull-down: strap)
           ├─ G38 ─► AW35122 load-switch EN ─► BL_3V3 ─► FPC pin 8 + WS2812 VDD
           ├─ DISP_CS: 0 Ω to GND (default)  |  0 Ω to G18 (option CS-G)
           ├─ DISP_RST: from CHIP_PU via 1 kΩ (default)  |  no GPIO left for it
           └─ J1 pins 9/10/11 ─ G16/G17/G18 (as on the S3A) ; pin 12 VIN_5V
```

---

## 3. Edge pads: identical to the Stamp-S3A [M5]

The positions are from the `Stamp-S3-SMD.kicad_mod` footprint, centred on the module origin. The left column is at x = −8.6 mm and the right at x = +8.6 mm, with a 1.27 mm pitch.

| Pad | y (mm) | Net | | Pad | y (mm) | Net |
|---|---|---|---|---|---|---|
| 1 | −10.16 | G1 | | 18 | +10.16 | GND |
| 2 | −8.89 | G2 | | 19 | +8.89 | G39 (MTCK) |
| 3 | −7.62 | G3 | | 20 | +7.62 | G0 (BOOT, button) |
| 4 | −6.35 | G4 | | 21 | +6.35 | G40 (MTDO) |
| 5 | −5.08 | G5 | | 22 | +5.08 | EN |
| 6 | −3.81 | G6 | | 23 | +3.81 | G41 (MTDI) |
| 7 | −2.54 | G7 | | 24 | +2.54 | G44 (U0RXD) |
| 8 | −1.27 | G8 | | 25 | +1.27 | G42 (MTMS) |
| 9 | 0.00 | G9 | | 26 | 0.00 | G43 (U0TXD, 510 Ω series) |
| 10 | +1.27 | G10 | | 27 | −1.27 | G46 (strap; must not be high at boot) |
| 11 | +2.54 | GND | | 28 | −2.54 | 3V3 |
| 12 | +3.81 | G11 | | 29 | (−7.0, +11.4) | USB_DU_N test pad (JP2) [U] |
| 13 | +5.08 | **5V (VIN_5V)** | | 30 | (−5.5, +11.4) | USB_DU_P test pad (JP3) [U] |
| 14 | +6.35 | G12 | | 31 | (−2.33, −1.09) | GND / thermal pad [U] |
| 15 | +7.62 | G13 | | | | |
| 16 | +8.89 | G14 | | | | |
| 17 | +10.16 | G15 | | | | |

- **Required:** copy the pads, castellations and DIP drill patterns **exactly** from M5's footprints, never re-drawn. The table above is for checking. All three are in `hardware/lib/Stamp-S3B.pretty/` [M5]:
  - `Stamp-S3-SMD`: castellations plus pads 29–31.
  - `Stamp-S3-DIP`: the **1.27 mm** 28-hole DIP, 0.55 mm drill.
  - `Stamp-S3_PIN2.54_DIP`: the **2.54 mm** pattern, 9 + 6 holes at 1.0 mm drill.
  - *(Correction 2026-12-02: rev A0 named `Stamp-S3-DIP` as the 2.54 mm source; that file is the 1.27 mm DIP.)*
- Pads 29–31 aren't named in M5's library. The USB D± assignment for 29/30 is inferred from JP2/JP3 in the schematic. Check continuity on a real S3A before relying on it.

---

## 4. Back-side LCD FPC: same connectors, rerouted GPIOs

**Connectors** [M5]: J3 = HDGC 0.5K-HX-8PWB and J1 = HDGC 0.5K-HX-12PWB, both 0.5 mm pitch, on the back, at the S3A positions. The schematic marks both "/NC" (footprint provided, fitting optional) [U: check which one a stock S3A has fitted].

| FPC pin | Signal | S3A GPIO [M5] | **S3B net** | Notes |
|---|---|---|---|---|
| 1 | DISP_CS | G37 | **GND via 0 Ω (R_CS0)** — option CS-G: 0 Ω to **G18** | §5 |
| 2 | VDD_3V3 | — | VDD_3V3 | unchanged |
| 3 | DISP_SCK | G36 | **G47** | 3.3 V on the N8R8 |
| 4 | DISP_MOSI | G35 | **G48** | 3.3 V on the N8R8 |
| 5 | DISP_RS (D/C) | G34 | **G45** | strap pin; 10 kΩ pull-down keeps it low at boot |
| 6 | DISP_RST | G33 | **CHIP_PU via 1 kΩ (R_RST)** | display resets whenever the S3 resets |
| 7 | GND | — | GND | |
| 8 | BL_3V3 | AW35122 output, EN = G38 | **same: EN = G38** | also the WS2812 supply |
| J1-9 | GPIO16 | G16 | G16 | unchanged |
| J1-10 | GPIO17 | G17 | G17 | unchanged |
| J1-11 | GPIO18 | G18 | G18 | unchanged (default build) |
| J1-12 | VIN_5V | — | VIN_5V | unchanged |

**Mechanical:** connector part, position, orientation and pin 1 identical to the S3A. Take them from the S3A STL (`M5_Hardware/Products/S007-V033_Stamp-S3A/Structures/Stamp-S3A.stl`) and measure a real unit [U].

---

## 5. GPIO budget and the two decisions it forces

**GPIOs on the N8R8:** 0–21 and 38–48. GPIO26–37 are taken by the in-package flash and octal PSRAM bus [ESP].

| Use | GPIOs | Count |
|---|---|---|
| Edge pads | G0–G15, G39–G44, G46 | 23 |
| USB | G19, G20 | 2 |
| RGB LED | G21 | 1 |
| J1 auxiliary lines | G16, G17, G18 | 3 |
| **Free for display signals** | **G38, G45, G47, G48** | **4** |

The display needs six signals (CS, SCK, MOSI, RS, RST, BL) but only four GPIOs are free, so two signals are handled without a GPIO:

1. **DISP_RST comes from CHIP_PU (EN), not a GPIO.** The display resets on power-up, on any EN reset (pad 22, the USB auto-reset, the RC), and in firmware through the ST7789 `SWRESET` command (0x01). M5GFX and LovyanGFX support `pin_rst = -1`. A 1 kΩ series resistor isolates the EN net. [E]
2. **DISP_CS is tied low by default.** The FPC bus carries one device. ST7789 boards without a CS line run with CS tied low; set the SPI bus to **mode 3** [E][U: confirm with the actual host panel]. **Option CS-G:** fit R_CS1 (0 Ω to G18) instead of R_CS0 when the host doesn't use J1 pin 11. That gives a real chip-select and costs the J1 GPIO18 line.

**G45 is a strap pin** (it selects the VDD_SPI voltage). For the N8R8's 3.3 V flash and PSRAM it must be **low at reset** [ESP]. A 10 kΩ pull-down holds it low. The display's RS pin is a high-impedance input, so it can't pull G45 up. *Optional hardening:* fix VDD_SPI at 3.3 V in eFuse (`espefuse.py set_flash_voltage 3.3V`, which burns the VDD_SPI force/tie bits), after which G45's level at boot no longer matters. This is **irreversible**; decide per batch [E][U: confirm the command against the current esptool docs for the S3].

**Not used:** G33–G37 (PSRAM). **Avoid:** the "V" (1.8 V) PSRAM variants, which would put G47/G48 at 1.8 V and break SCK/MOSI.

---

## 6. Circuit blocks

### 6.1 SoC: ESP32-S3-PICO-1-N8R8 [ESP]
- System-in-package containing the ESP32-S3, a **40 MHz crystal, 8 MB quad SPI flash and 8 MB octal PSRAM**, plus decoupling and RF matching. **SPI voltage is 3.3 V.**
- Ambient temperature range: **−40 to 65 °C**, or **85 °C with PSRAM ECC enabled at the cost of 1/16 of the PSRAM capacity**. That covers the S3A's 0–40 °C rating [M5].
- Package: 7 × 7 mm LGA-56 with an exposed pad (pin 57 = GND), 0.96 mm nominal height, MSL 3 [ESP]. **Symbol and land pattern: `hardware/lib` (`ESP32-S3-PICO-1-N8R8`, `LGA-56-1EP_7x7mm_P0.4mm_EP4x4mm`), from Espressif's KiCad library** [ESP].
  - Pins used:
    - CHIP_PU 4, G0 5, G16/17/18 22/23/24, USB 25/26, G21 27, G38 43, G45 51, G47 37, G48 36, LNA_IN 1.
    - Supplies: VDD3P3 2/3, VDD3P3_RTC 20, VDD3P3_CPU 46, VDDA 55/56.
  - Pin 28 (G26) and pins 38–42 (G33–37) go to PSRAM.
  - Details in `docs/stamp-s3b-pico1-and-measurements.md` §1. *(Open item 1 closed 2026-12-02.)*
- Decoupling: 10 µF + 0.1 µF on 3V3 at the SiP [E]. The datasheet gives no per-pin values: its peripheral schematic shows 22 µF / 0.1 µF without pin assignments [ESP].
- No external crystal or flash network needed (all inside the SiP). This removes X1, C9, C14, L3, C26, C4, C5–C8 and the flash network from the S3A BOM.
- **VDD_SPI (pin 29)** is a power **output** (VDD3P3_RTC through RSPI ≈ 14 Ω) [ESP]. Espressif's KiCad symbol marked it no-connect; corrected in `hardware/lib`. Give it a 0402 cap footprint to GND, value per the PICO-1 reference design **[U]**: default 1 µF, DNP-able [E]. Nothing else connects to it.

### 6.2 Power [M5]
- **Buck 5 V → 3.3 V:** the schematic shows a **JW5712** (U4), IOUT 0–0.6 A, L4 = MWTC201608S2R2 (2.2 µH, 2016), C16 10 µF + C18 100 nF in, C21/C22/C25 3 × 10 µF + C15 1 nF out, EN = VIN through R16 100 kΩ, VSEL1–3 tied to VIN_5V. The M5 product listing for S007-V033 names a **MUN3CAD01-SC**. **Discrepancy [U]:** the schematic is labelled for the Stamp-S3 and may predate the S3A's regulator change. S3B rev A0 uses the JW5712 circuit, which is fully documented; keep an alternate footprint if space allows.
- **Rev B change (2026-12-02, D9): U4 = TI TPS62840YBGR** (WCSP-6, LCSC C2071139) replaces the JW5712.
  - Why: the JW5712's ball map isn't published anywhere we could reach, and LCSC doesn't stock it.
  - The TPS62840 has typical 60 nA Iq, a 750 mA output, 1.8–6.5 V input, and a public ball map (TI SLVSEC6):
    A1 GND, A2 VOS, B1 VIN, B2 SW, C1 EN, C2 VSET.
  - **VSET = 267 kΩ → 3.3 V** (R17).
  - Inductor and EN stay as the S3A: L4 2.2 µH; EN = VIN through R16 100 kΩ (the chip's internal ~450 kΩ pull-down sets about 4.1 V on EN).
  - C16 is now **4.7 µF** per TI.
  - Output caps C21/C22/C25 3 × 10 µF + C30 at the SiP stay. That's within TI's 3–40 µF effective C_OUT after DC-bias derating [E]; check it at bring-up B2.
- **Load:** S3 Wi-Fi TX peak ~350 mA + octal PSRAM active (tens of mA) + backlight and LED load through the AW35122 [E]. That fits within 0.6 A, but **measure the drop at the 3V3 pad during TX with PSRAM active** (bring-up B4).
- **EN/CHIP_PU:** R7 10 kΩ to VDD_3V3, C23 1 µF to GND [M5]. Also drives DISP_RST through R_RST 1 kΩ.
- **Sleep current:** the S3A specifies 6.84 µA in sleep from VIN_5V [M5]. The octal PSRAM adds retention current in light sleep. In deep sleep VDD_SPI can switch off [E]. Measure and publish the S3B figures; don't assume the S3A's.

### 6.3 USB-C [M5]
- J2 USB-C (USB 2.0 pins only), CC1/CC2 5.1 kΩ to GND (R1/R2), F1 PPTC 6 V/1 A in VBUS → VIN_5V, D14 PESDNC2FD5VB on VIN_5V, D3/D4 PESDNC2FD3V3B on D+/D−, L5 common-mode choke, JP2/JP3 USB_DU test pads. Copy unchanged.
- Route D+/D− as a 90 Ω differential pair, choke next to the connector, ESD before the choke.

### 6.4 Button, LED, ESD [M5]
- S1 (S3A: 4.0 × 3.0 × 2.0 mm tactile switch) from G0 to GND; R4 10 kΩ pull-up; D1 ESD on G0.
- U3 WS2812B-2020: DI = G21, **VDD = BL_3V3** (only powered when G38 enables the AW35122). C17 10 µF.
- U2 AW35122FDR load switch: VIN = VDD_3V3, EN = DISP_BL (G38), VOUT = BL_3V3; C3 100 nF.
- D2 ESD on the 3V3 pad; R5 510 Ω in series with U0TXD (pad 26).

### 6.5 RF
- The S3A uses a **2.4 GHz 3D antenna** with a "better signal reception" layout [M5]; the MPN isn't published [U]. The S3 schematic's π network is ANT1 – L6 0 Ω / C19 / C20 NC / C2 2.2 pF / L1 2.7 nH / C1 1.8 pF – LNA_IN [M5].
- The PICO-1 already contains RF matching to 50 Ω [ESP]. Keep a **π-network footprint (0402) between LNA_IN and the antenna**, fitted at first as 0 Ω / NC / NC, then tuned with a VNA for the chosen antenna and housing.
- Antenna in the same corner as the S3A (top edge, opposite the USB-C). Keep-out: no copper on any layer under or beside the antenna, per the antenna datasheet.

---

## 7. PCB

| Item | Spec |
|---|---|
| Stack-up | 4-layer, 1.0 mm finished (the S3A PCB measures ~1 mm on the drawing [M5]) [E] |
| L1 | SiP, antenna, button, LED, USB-C, buck |
| L2 | Solid GND (no splits under the SiP or USB pair) |
| L3 | 3V3 / VIN_5V pours + slow signals |
| L4 (back) | FPC connectors J1/J3, edge-pad escapes, AW35122 |
| Edge | Castellated half-holes at 1.27 mm matching the S3A (fab check: minimum castellation hole and pitch). Gold finish (ENIG) |
| SiP | EPAD with stitching vias to L2 (filled, or covered with solder-mask dams). Stencil per Espressif |
| FPC lines | SCK and MOSI short and matched ±2 mm, 22–33 Ω series on SCK at the SiP [E] |
| Height | Fits the S3A envelope (4.7 mm with shell). The PICO-1 is thinner than the FN8 + crystal + passives cluster it replaces [E] |
| Fab | JLCPCB or PCBWay: 4-layer, castellated holes, ENIG, SiP assembly (check the PICO-1 is stocked or consigned) |

---

### 7.1 Module geometry and placement (rev A0, provisional)
M5's `Stamp-S3-SMD`/`-DIP` are **carrier** land patterns. The S3B's own edge is `Stamp-S3B-Parts:Stamp-S3B_Module`, generated by `scripts/gen_footprints.py`:
- **Outline:** 18 × 24 mm with 1 mm chamfers and two 2 × 1 mm notches at the antenna end, as drawn on M5's footprint silk [M5].
- **Castellations:** Ø0.6 mm at x = ±9.0 mm, from `Stamp-S3.step` [M5]. Copper runs 0.6 mm past the edge so the fab plates and then cuts the hole [E].
- **Through-hole rows at x = ±7.62 mm:** Ø0.85 mm on the 2.54 mm grid and Ø0.55 mm between, so the same module takes 1.27 and 2.54 mm headers [M5 STEP].
- **Bottom pads 29/30/31:** at M5's positions [M5]; nets [U].
- **M2 hole:** at (4.5, 3.5) [M5]; diameter **[U]**. The STEP shows a 3.0 mm feature; 2.2 mm is used for now.
- **USB-C (J2):** the shell-tab and peg markers in M5's footprint, (±4.32, 7.135/11.315) and (±2.89, 7.665), match the **HRO TYPE-C-31-M-12** pattern placed at (0, 10.27) exactly [M5].
  - **But** the STEP shows 0.4 mm-wide tab slots, where HRO uses 0.6 mm. The actual MPN is **[U]** (measure).
  - The front tab copper crosses the board edge by 0.12 mm, as on the S3A. That is the only DRC error.
- **Probable back-side FPC zone:** the Eco1 rectangle in M5's footprint, x −6.5…8.7, y −11.5…−4.6 [U]. It's kept free on the bottom.
- **Placement:** `scripts/gen_pcb.py` places the 39 parts that have footprints, with no courtyard overlaps [E]. U1 and its local parts, the RF π-net, the LED and the USB-side ESD are on top; the buck, USB ESD and FPC resistors are on the bottom.
- **Not routed;** layout freeze waits for the S3A measurements.
- **Antenna keep-out:** rule area `ANTENNA_KEEPOUT`, x −0.5…9.5 (narrowed from −6.9 so S1 fits top-left; provisional), y −12.5…−7.7 in the module frame, on all copper layers. No tracks, vias or pours; pads allowed for ANT1 [E][U: antenna size].
- **Back-side FPC:** J1 (12P) and J3 (8P) sit side by side in the Eco1 zone (x −6.5…8.7). It's 15.2 mm wide and they need 14.0 mm. The right castellations stop at y = −2.54, which frees the top-right corner [M5].
  - Footprints follow HDGC's recommended land: 0.30 × 0.80 signal pads, mounting pads (F − E)/2 = 0.40 wide and 2.50 behind the row.
  - Pin-1 side **[E]**: confirm on the part.
- **Parts chosen 2026-12-02 [E], each with its manufacturer drawing:**
  - U2 AW35122FDR (Awinic DS).
  - L5 Sunlord SDCW2012-2-900TF (C54888).
  - S1 XUNPU TS-1088-AR02016 (C720477).
  - J1/J3 HDGC 0.5K-HX-12/8PWB (C2919494/C2919492).
- **Assembly sides:** the S3A solders flat by its castellations. If the S3A underside is bare (measurement item 11), the S3B must be single-sided. That means denser top-side parts; see handoff §6 item 14 [U].

## 8. Firmware profile (S3B)

**PlatformIO (Arduino):**
```ini
[env:stamp-s3b]
platform = espressif32
board = m5stack-stamps3          ; [U] confirm the board ID in your espressif32 platform version
framework = arduino
board_build.arduino.memory_type = qio_opi
board_build.flash_mode = qio
board_build.flash_size = 8MB
board_build.partitions = default_8MB.csv
build_flags =
    -DBOARD_HAS_PSRAM
    -DSTAMP_S3B=1
    -DARDUINO_USB_CDC_ON_BOOT=1
```

**ESP-IDF (`sdkconfig.defaults`):**
```
CONFIG_ESPTOOLPY_FLASHMODE_QIO=y
CONFIG_ESPTOOLPY_FLASHSIZE_8MB=y
CONFIG_SPIRAM=y
CONFIG_SPIRAM_MODE_OCT=y
CONFIG_SPIRAM_SPEED_80M=y
CONFIG_SPIRAM_USE_MALLOC=y
```

**FPC display pins (LovyanGFX / M5GFX custom panel):**
```cpp
// Stamp-S3B FPC display mapping (ST7789-class panel)
static constexpr int S3B_LCD_SCK  = 47;
static constexpr int S3B_LCD_MOSI = 48;
static constexpr int S3B_LCD_DC   = 45;   // strap pin: firmware only drives it after boot
static constexpr int S3B_LCD_CS   = -1;   // tied low (default); 18 if option CS-G fitted
static constexpr int S3B_LCD_RST  = -1;   // hardware: follows CHIP_PU; use SWRESET
static constexpr int S3B_LCD_BL   = 38;   // AW35122 EN; also powers the WS2812

// LovyanGFX bus config:
//   cfg.spi_host = SPI2_HOST; cfg.spi_mode = 3; cfg.freq_write = 40000000; // try 80 MHz after B6
//   cfg.pin_sclk = S3B_LCD_SCK; cfg.pin_mosi = S3B_LCD_MOSI; cfg.pin_miso = -1; cfg.pin_dc = S3B_LCD_DC;
// Panel config: cfg.pin_cs = S3B_LCD_CS; cfg.pin_rst = S3B_LCD_RST;
// Backlight: pinMode(38, OUTPUT); digitalWrite(38, HIGH);
```
- **Board detection:** the S3B identifies itself through `esp_psram_get_size() == 8 MB` together with the flash ID, so one firmware image can choose between the S3A and S3B display mappings at runtime [E].
- **G45:** never configure it as an input with a pull-up, and never drive it high before boot completes.

---

## 9. BOM (rev A0)

| Ref | Part | Value / note | Source |
|---|---|---|---|
| U1 | ESP32-S3-PICO-1-N8R8 | 8 MB flash, 8 MB octal PSRAM, 3.3 V | [ESP] |
| U4 | **TPS62840YBGR** (rev B; was JW5712) | 5 V → 3.3 V, 0.75 A, 60 nA Iq; LCSC C2071139 | [E] TI SLVSEC6 |
| R17 | 267 kΩ 1 % | VSET → 3.3 V | [E] TI SLVSEC6 |
| L4 | MWTC201608S2R2 | 2.2 µH, 2016 | [M5] |
| C16 | 4.7 µF 10 V 0402 | buck in | [E] TI SLVSEC6 |
| C21, C22, C25 | 10 µF 10 V 0603 | buck out | [M5] |
| C18 / C15 | 100 nF 25 V / 1 nF 25 V | | [M5] |
| R16 | 100 kΩ 1 % | buck EN | [M5] |
| R7 / C23 | 10 kΩ 1 % / 1 µF | CHIP_PU RC | [M5] |
| C_SiP | 10 µF + 100 nF | 3V3 at the SiP | [U] datasheet §4 |
| U2 | AW35122FDR | backlight/LED load switch | [M5] |
| C3 | 100 nF | | [M5] |
| U3 | WS2812B-2020 | DI = G21, VDD = BL_3V3 | [M5] |
| C17 | 10 µF | | [M5] |
| S1 | tactile switch 4.0 × 3.0 × 2.0 mm | G0 | [M5] |
| R4 | 10 kΩ 1 % | G0 pull-up | [M5] |
| R5 | 510 Ω 1 % | U0TXD series | [M5] |
| **R_G45** | **10 kΩ 1 %** | **G45 pull-down (strap)** | [E] |
| **R_RST** | **1 kΩ** | CHIP_PU → DISP_RST | [E] |
| **R_CS0 / R_CS1** | **0 Ω 0402** | CS to GND (fitted) / CS to G18 (not fitted) | [E] |
| **R_SCK** | **22–33 Ω** | SCK series | [E] |
| J2 | USB-C 16-pin | as S3A | [M5] |
| R1, R2 | 5.1 kΩ 1 % | CC pull-downs | [M5] |
| F1 | PPTC 6 V / 1 A | VBUS | [M5] |
| L5 | USB common-mode choke | | [M5] |
| D3, D4 | PESDNC2FD3V3B | D+/D− ESD | [M5] |
| D14 | PESDNC2FD5VB | VIN_5V ESD | [M5] |
| D1, D2 | PESDNC2FD3V3B | G0, 3V3 ESD | [M5] |
| J3 / J1 | HDGC 0.5K-HX-8PWB / 12PWB | back FPC, optional fit | [M5] |
| ANT1 | 2.4 GHz 3D antenna | MPN [U] | [M5] |
| π-net | 0402 ×3 | fitted 0 Ω / NC / NC at first, tune on a VNA | [E] |

---

## 10. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Host firmware assumes FPC display on G33–37 | Blank display on FPC hosts | S3B display profile (§8); runtime detection; document clearly |
| CS tied low doesn't work with a specific host panel | Display won't initialise | Option CS-G (G18); SPI mode 3; confirm on the actual panel at bring-up |
| G45 strap pulled high by the host at reset | Wrong VDD_SPI → flash/PSRAM fail to boot | 10 kΩ pull-down; host RS is an input only; optional VDD_SPI_FORCE eFuse |
| RF performance below the S3A | Shorter Wi-Fi range | Copy the antenna placement; π-net tuning; RSSI A/B test |
| Buck discrepancy (JW5712 vs MUN3CAD01-SC) | Sleep current or regulator part different from the S3A | Measure Iq; alternate footprint |
| PSRAM thermal limit 65 °C | Errors in hot hosts | Within the S3A's 0–40 °C rating; ECC option raises it to 85 °C at 7/8 capacity |
| 1.27 mm castellation yield | Opens or shorts on the carrier | Fab DFM review; first-article inspection |
| PICO-1 sourcing | Build delay. Not readily available at DigiKey/Mouser/LCSC; reels of 2,000 (checked 2026-12-02) | Plan B: ESP32-S3R8 (QFN56, LCSC C2913194, in stock) + external quad flash + 40 MHz crystal, as on the S3A. Only the U1 block changes |
| ~~JW5712 ball map / stock~~ | — | **Resolved rev B:** TPS62840YBGR (documented, stocked) |
| No certification | Can't be sold as an RF module | Personal/dev use only, unless FCC/CE tested |

---

## 11. Bring-up and validation

| Step | Test | Pass |
|---|---|---|
| B1 | Unpowered: continuity of all 28 edge pads and both FPC footprints against §3/§4 | 100 % match |
| B2 | Power from 5V pad, then USB-C: 3V3 rail, ripple, Iq (TPS62840 60 nA typ.) | 3.30 V ±3 %; sleep current recorded |
| B3 | Boot and download mode (G0), USB-CDC enumeration, flash 8 MB | Normal boot; flash ID read |
| B4 | PSRAM: `esp_psram_get_size()` = 8 MB, full memtest at 80 MHz; 3V3 drop under Wi-Fi TX + PSRAM load | 8 MB, no errors; 3V3 ≥ 3.1 V |
| B5 | G45 strap: power-cycle 100× with an FPC panel attached | 100/100 boots |
| B6 | FPC display (ST7789 240×135 class): init with RST = −1 and CS low; 40 then 80 MHz; full-screen fps | Stable picture at 40 MHz; record 80 MHz result |
| B7 | Option CS-G build (CS on G18) | Same as B6 |
| B8 | LED and backlight: G38 enables BL_3V3; WS2812 on G21 only when BL_3V3 is on | As the S3A |
| B9 | RF: RSSI and iperf vs a stock S3A, same position and channel | Within ~3 dB |
| B10 | Fit: drop-in on 1.27 mm SMD, 2.54 mm DIP and the M2 mounting boss of an S3A carrier | Mechanical and electrical fit |
| B11 | Sleep: deep sleep and light sleep current from VIN_5V | Recorded; compared with the S3A's 6.84 µA |
| B12 | Thermal: 60 min Wi-Fi + PSRAM stress in a closed host | No PSRAM errors |

---

## 12. Next steps
1. Get Espressif's PICO-1 KiCad symbol and footprint; confirm the LGA-56 pin numbers and that G16–G18, G38, G45, G47 and G48 are bonded out on the N8R8.
2. Measure a real Stamp-S3A: FPC connector part, position and pin 1; antenna MPN and position; which regulator is fitted (JW5712 vs MUN3CAD01-SC); USB test pads 29/30.
3. ~~Schematic in KiCad from §2/§6~~ **Done (rev A0):**
   - `hardware/Stamp-S3B.kicad_sch`, generated by `scripts/gen_schematic.py`.
   - Verified by `scripts/check_schematic.py`.
   - Reference designators follow the S3A schematic where it gives them; new parts are numbered from R8, C30 and C40.
   - Footprints are in `hardware/lib`.
4. Layout per §7; DRC; DFM check with the fab for castellations.
5. Build 5 units; run B1–B12.

## Sources
- M5Stack Stamp-S3A product page: https://docs.m5stack.com/en/core/Stamp-S3A
- M5Stack schematic (linked from the S3A page): https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1150/Sch_StampS3_v0.3.3.pdf
- M5Stack S3A dimension drawing: https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1150/STAMP-S3A.pdf
- M5Stack hardware library: https://github.com/m5stack/M5_Hardware (`KiCad/Symbols/M5Stack_Symbols.kicad_sym` → `M5STAMPS3`; `KiCad/Footprints/M5Stack.pretty/Stamp-S3-SMD.kicad_mod`, `Stamp-S3-DIP.kicad_mod`; `Products/S007-V033_Stamp-S3A/Structures/Stamp-S3A.stl`)
- M5Stack S007-V033 spec (DC-DC part): https://docs.m5stack.com/en/products/sku/S007-V033
- Espressif ESP32-S3-PICO-1 datasheet v1.1: https://www.espressif.com/sites/default/files/documentation/esp32-s3-pico-1_datasheet_en.pdf
- Espressif ESP32-S3 datasheet (octal SPI uses GPIO33–37): https://documentation.espressif.com/ESP32-S3_Datasheet_En.html
- Espressif ESP32-S3 hardware design guidelines: https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/
