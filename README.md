# Stamp-S3B: ESP32-S3 Stamp with 8 MB octal PSRAM

[![repo-check](https://github.com/wilcox101-maker/ESP32-S3B-Stamp-Octal-8MB-PSRAM-Variant/actions/workflows/repo-check.yml/badge.svg)](https://github.com/wilcox101-maker/ESP32-S3B-Stamp-Octal-8MB-PSRAM-Variant/actions/workflows/repo-check.yml)

A hardware-compatible variant of the M5Stack Stamp-S3A (S007-V033) built on the **ESP32-S3-PICO-1-N8R8**, which has 8 MB flash and **8 MB octal PSRAM**. It keeps the same outline, the 28 edge pads at 1.27 mm (plus the 2.54 mm DIP pattern), the M2 hole, USB-C, button, RGB LED and back-side LCD FPC footprints.

Octal PSRAM occupies GPIO33–37, so the FPC display signals are rerouted on the module: SCK→G47, MOSI→G48, RS→G45, BL stays on G38, RST follows CHIP_PU, and CS is tied low (with an option to use G18). See the spec for details.

**Status:** spec rev A0 · KiCad library · schematic rev A0. Layout not started; not yet built or measured. Security: see [`SECURITY.md`](SECURITY.md).

## Documents
| File | Contents |
|---|---|
| [`docs/Stamp-S3B_HANDOFF.md`](docs/Stamp-S3B_HANDOFF.md) | Session handoff: goal, verified source facts, decisions, open items, next actions |
| [`docs/Stamp-S3B_design_spec.md`](docs/Stamp-S3B_design_spec.md) | Full design spec rev A0: compatibility, architecture, pads, FPC remap, BOM, firmware profile, risks, bring-up |
| [`docs/Stamp-S3B_pinmap.csv`](docs/Stamp-S3B_pinmap.csv) | Every edge pad, FPC pin and on-board signal, Stamp-S3A vs Stamp-S3B |
| [`docs/stamp-s3b-pico1-and-measurements.md`](docs/stamp-s3b-pico1-and-measurements.md) | PICO-1 KiCad symbol/footprint check (LGA pin numbers) and the Stamp-S3A measurement checklist |

## Hardware
| Path | Contents |
|---|---|
| [`hardware/lib/`](hardware/lib/README.md) | KiCad 7 library: `ESP32-S3-PICO-1-N8R8` symbol (N8R8 pin corrections), PICO-1 LGA-56 land pattern, M5Stack Stamp-S3 SMD / 1.27 mm DIP / 2.54 mm DIP footprints, 3D model, S3A structure STL |
| [`hardware/Stamp-S3B.kicad_sch`](hardware/Stamp-S3B.kicad_sch) | **Schematic rev A0** (KiCad 7). Generated: edit [`scripts/gen_schematic.py`](scripts/gen_schematic.py), not the file. Every part carries an `Evidence` field |
| [`scripts/check_schematic.py`](scripts/check_schematic.py) | Checks KiCad's netlist against `docs/Stamp-S3B_pinmap.csv` and the spec (edge pads, FPC, straps, PSRAM pins, power) |
| `hardware/sym-lib-table`, `hardware/fp-lib-table` | Project library tables (`Stamp-S3B`, `Stamp-S3B-Parts`, footprints) |
| [`scripts/build_lib.sh`](scripts/build_lib.sh) | Rebuilds `hardware/lib` from pinned Espressif and M5Stack commits (needs `kicad-cli` 7.0.x) |
| [`scripts/kicad10_to_kicad7.py`](scripts/kicad10_to_kicad7.py) | KiCad 9/10 → 7 syntax down-converter used by the build |

**Toolchain:** KiCad 7.0.x (files open in 7 and later). Library verified with `kicad-cli` 7.0.11: every pad and pin was diffed against upstream.

## Credits
Based on M5Stack's public Stamp-S3A documentation, schematic and KiCad library (`m5stack/M5_Hardware`) and on Espressif's ESP32-S3 / ESP32-S3-PICO-1 datasheets. Not affiliated with M5Stack or Espressif.

Third-party library content in `hardware/lib`:
- From [espressif/kicad-libraries](https://github.com/espressif/kicad-libraries): CC-BY-SA 4.0, with KiCad's exception for designs that use the library.
- From [m5stack/M5_Hardware](https://github.com/m5stack/M5_Hardware): MIT, © 2021 M5Stack.

See `hardware/lib/README.md` for the per-file sources and changes.

## Licence
- **Hardware** (KiCad schematics, PCB layouts, project-specific symbols and footprints, mechanical files):
  [CERN-OHL-S-2.0](LICENSE). Source location: https://github.com/wilcox101-maker/ESP32-S3B-Stamp-Octal-8MB-PSRAM-Variant
- **Software** (scripts, firmware, build and CI files): [MIT](LICENSE-MIT).
- **Documentation**: CERN-OHL-S-2.0, together with the hardware it describes.
- **Third-party library parts keep their own licences:** Espressif symbols and footprints are CC-BY-SA-4.0, and
  M5Stack `M5_Hardware` parts are MIT. See [`hardware/lib/LICENSES/`](hardware/lib/LICENSES/).
