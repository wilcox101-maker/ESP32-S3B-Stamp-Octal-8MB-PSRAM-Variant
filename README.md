# Stamp-S3B: ESP32-S3 Stamp with 8 MB octal PSRAM

A hardware-compatible variant of the M5Stack Stamp-S3A (S007-V033) built on the **ESP32-S3-PICO-1-N8R8**, which has 8 MB flash and **8 MB octal PSRAM**. It keeps the same outline, the 28 edge pads at 1.27 mm (plus the 2.54 mm DIP pattern), the M2 hole, USB-C, button, RGB LED and back-side LCD FPC footprints.

Octal PSRAM occupies GPIO33–37, so the FPC display signals are rerouted on the module: SCK→G47, MOSI→G48, RS→G45, BL stays on G38, RST follows CHIP_PU, and CS is tied low (with an option to use G18). See the spec for details.

**Status:** design spec rev A0. Not yet built or measured.

## Documents
| File | Contents |
|---|---|
| [`docs/Stamp-S3B_HANDOFF.md`](docs/Stamp-S3B_HANDOFF.md) | Session handoff: goal, verified source facts, decisions, open items, next actions |
| [`docs/Stamp-S3B_design_spec.md`](docs/Stamp-S3B_design_spec.md) | Full design spec rev A0: compatibility, architecture, pads, FPC remap, BOM, firmware profile, risks, bring-up |
| [`docs/Stamp-S3B_pinmap.csv`](docs/Stamp-S3B_pinmap.csv) | Every edge pad, FPC pin and on-board signal, Stamp-S3A vs Stamp-S3B |
| [`docs/stamp-s3b-pico1-and-measurements.md`](docs/stamp-s3b-pico1-and-measurements.md) | PICO-1 KiCad symbol/footprint check (LGA pin numbers) and the Stamp-S3A measurement checklist |

## Credits
Based on M5Stack's public Stamp-S3A documentation, schematic and KiCad library (`m5stack/M5_Hardware`) and on Espressif's ESP32-S3 / ESP32-S3-PICO-1 datasheets. Not affiliated with M5Stack or Espressif.
