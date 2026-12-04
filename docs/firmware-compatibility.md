# Firmware compatibility plan: "conversion" and "interpreter"

**Decision (the owner, 2026-12-02 00:27 ET):** "Firmware mods are part of the plan. Any developments going forward
require 'conversion' or an interpreter."
**Clean room (the owner, 2026-12-02 00:30 ET):** "Clean-room approach."
**Status:** plan only [E]; nothing built or tested.

## Why firmware has to change
Octal PSRAM occupies GPIO33–37 [ESP], so the back-side FPC display moves to SCK G47, MOSI G48, RS G45 and BL G38,
with RST from CHIP_PU and CS tied low (spec §4, pin map). The GPIO matrix can route SPI to almost any pad, but it
can't give back G33–37 while octal PSRAM uses them. So the change has to be made in firmware: no wiring trick lets
an S3A display build drive the S3B panel.

## What an unmodified S3A binary should do on an S3B [E][U]
It doesn't enable PSRAM, so the PSRAM chip-select stays idle and the PSRAM should ignore the toggling on G33–37.
Nothing is wired to those pads on the S3B FPC, so the expected result is: **boots, runs, display blank**, no
damage. This must be confirmed at bring-up (spec §11) before anyone relies on it.

## Path 1: conversion (compile time), the primary path
- One build flag, `-DSTAMP_S3B=1`, selects the S3B display profile: SCK 47, MOSI 48, DC 45, CS −1, RST −1, BL 38,
  SPI mode 3, 40 MHz first (spec §8), plus `qio_opi` and `-DBOARD_HAS_PSRAM`.
- Each target firmware gets an `[env:*-s3b]` PlatformIO environment and a small, replayable patch that keeps the
  S3A pins as the default.
- No runtime cost, and the easiest to review. Needs the firmware's source.

## Path 2: interpreter (run time), one binary for both modules
- A board shim runs before the display driver starts: an 8 MB PSRAM size (or a PICO-1 chip/eFuse ID read) means
  S3B, so it uses the S3B pin profile; otherwise it uses the S3A pins (spec D12).
- Natural home: the display or board layer (an M5GFX/M5Unified board entry or a LovyanGFX config), so application
  code doesn't change.
- Needs source access to that layer and a firmware built with PSRAM support. Costs a few ms at boot [E].

## Path 3: clean-room reimplementation (closed firmware)
Closed firmware is **not patched or copied**. If an S3B equivalent of a closed firmware is wanted, it is rebuilt
clean-room:
- **Spec side:** a functional spec written only from the product's public docs, user-visible behaviour and
  observable interfaces (screens, menus, file formats, wire protocols). No disassembly or decompiled code goes
  into it.
- **Build side:** a separate session implements from that spec alone, with no access to the closed binary or any
  disassembly of it. It uses open libraries (M5GFX, M5Unified, ESP-IDF) under their own licences.
- **Provenance:** the spec, its sources and the hand-off between the two sides are kept in the repo, so the
  separation can be shown later.

Open-source firmware stays on Paths 1 and 2 under its own licence (credit kept; source published with any shared
GPL binary). Hardware sources are open too: `m5stack/M5_Hardware` is MIT-licensed, so its footprints and symbols
are reused with attribution.

## First targets
To be named by the owner. Each one becomes a row here: firmware, path (1, 2 or 3), owner repo, status.

| Firmware | Path | Owner repo | Status |
|---|---|---|---|
| — | — | — | — |
