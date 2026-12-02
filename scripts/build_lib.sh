#!/usr/bin/env bash
# Rebuild hardware/lib (Stamp-S3B KiCad library) from pinned upstream sources.
#
# Requires: git, python3, kicad-cli 7.0.x (tested with 7.0.11, Ubuntu 24.04 package).
# Output is KiCad 7 format, so it opens in KiCad 7 and every later version.
#
# Upstream sources (pinned):
#   Espressif kicad-libraries  d5b68fd9269c639b3a60681e00b91df33b4db4a3 (CC-BY-SA 4.0 + KiCad design exception)
#   M5Stack M5_Hardware        98f478a296bf1cd28f1adf86e13a711c9ebe02fa (MIT)
set -euo pipefail

ESP_SHA=d5b68fd9269c639b3a60681e00b91df33b4db4a3
M5_SHA=98f478a296bf1cd28f1adf86e13a711c9ebe02fa

ROOT=$(cd "$(dirname "$0")/.." && pwd)
LIB="$ROOT/hardware/lib"
CONV="python3 -I $ROOT/scripts/kicad10_to_kicad7.py"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

fetch() {  # fetch <url> <sha> <dir> <paths...>
  local url=$1 sha=$2 dir=$3; shift 3
  git init -q "$dir"
  git -C "$dir" fetch -q --depth 1 --filter=blob:none "$url" "$sha"
  git -C "$dir" checkout -q FETCH_HEAD -- "$@"
}

fetch https://github.com/espressif/kicad-libraries.git "$ESP_SHA" "$WORK/esp" \
  symbols/Espressif.kicad_sym \
  footprints/Espressif.pretty/LGA-56-1EP_7x7mm_P0.4mm_EP4x4mm.kicad_mod
fetch https://github.com/m5stack/M5_Hardware.git "$M5_SHA" "$WORK/m5" \
  KiCad/Footprints/M5Stack.pretty/Stamp-S3-SMD.kicad_mod \
  KiCad/Footprints/M5Stack.pretty/Stamp-S3-DIP.kicad_mod \
  KiCad/Footprints/M5Stack.pretty/Stamp-S3_PIN2.54_DIP.kicad_mod \
  KiCad/3D/M5Stack.3dshapes/Stamp-S3.step \
  Products/S007-V033_Stamp-S3A/Structures/Stamp-S3A.stl

ESP="$WORK/esp"; M5P="$WORK/m5/KiCad/Footprints/M5Stack.pretty"
mkdir -p "$WORK/sym" "$WORK/in.pretty"

# --- Symbol: ESP32-S3-PICO-1 -> ESP32-S3-PICO-1-N8R8 with N8R8 corrections --------
#  * GPIO26 (SPICS1) and GPIO33-37 go to the octal PSRAM on N8R8 (datasheet Table 2-1
#    note 4): typed no_connect so ERC flags any wire to them.
#  * VDD_SPI (pin 29) is a power output (datasheet Table 2-1); upstream types it no_connect
#    and hides it. Made visible so its optional decoupling footprint can be wired.
$CONV sym "$ESP/symbols/Espressif.kicad_sym" ESP32-S3-PICO-1 "$WORK/sym/Stamp-S3B.kicad_sym" \
  --rename ESP32-S3-PICO-1-N8R8 \
  --pin-type 28=no_connect --pin-name "28=GPIO26/PSRAM_CS" \
  --pin-type 38=no_connect --pin-name "38=GPIO33/PSRAM" \
  --pin-type 39=no_connect --pin-name "39=GPIO34/PSRAM" \
  --pin-type 40=no_connect --pin-name "40=GPIO35/PSRAM" \
  --pin-type 41=no_connect --pin-name "41=GPIO36/PSRAM" \
  --pin-type 42=no_connect --pin-name "42=GPIO37/PSRAM" \
  --pin-type 29=power_out --show-pin 29 \
  --prop "Value=ESP32-S3-PICO-1-N8R8" \
  --prop "Footprint=Stamp-S3B:LGA-56-1EP_7x7mm_P0.4mm_EP4x4mm" \
  --prop "ki_keywords=ESP32-S3-PICO-1-N8R8 ESP32-S3 SiP octal PSRAM" \
  --prop "Description=ESP32-S3-PICO-1-N8R8 SiP: 8 MB quad flash, 8 MB octal PSRAM, VDD_SPI 3.3 V. Derived from Espressif kicad-libraries ${ESP_SHA:0:8} (CC-BY-SA 4.0). GPIO26/33-37 typed no_connect (PSRAM); VDD_SPI pin 29 typed power_out per datasheet Table 2-1."

# --- Footprints ------------------------------------------------------------------
$CONV fp "$ESP/footprints/Espressif.pretty/LGA-56-1EP_7x7mm_P0.4mm_EP4x4mm.kicad_mod" \
  "$WORK/in.pretty/LGA-56-1EP_7x7mm_P0.4mm_EP4x4mm.kicad_mod"
$CONV fp "$M5P/Stamp-S3_PIN2.54_DIP.kicad_mod" "$WORK/in.pretty/Stamp-S3_PIN2.54_DIP.kicad_mod"
cp "$M5P/Stamp-S3-SMD.kicad_mod" "$M5P/Stamp-S3-DIP.kicad_mod" "$WORK/in.pretty/"   # already KiCad 7 format
# Point M5's module model at the copy shipped in this repo (project lives in hardware/).
sed -i 's#${KICAD_M5STACK}/M5KiCad.3d/M5STAMP-S3.step#${KIPRJMOD}/lib/Stamp-S3B.3dshapes/Stamp-S3.step#' \
  "$WORK"/in.pretty/*.kicad_mod

# --- Let KiCad 7 itself load and re-save everything (fails if any file is invalid) --
rm -rf "$LIB/Stamp-S3B.kicad_sym" "$LIB/Stamp-S3B.pretty"
mkdir -p "$LIB/Stamp-S3B.3dshapes" "$LIB/mechanical"
kicad-cli sym upgrade --force -o "$LIB/Stamp-S3B.kicad_sym" "$WORK/sym/Stamp-S3B.kicad_sym"
kicad-cli fp upgrade --force -o "$LIB/Stamp-S3B.pretty" "$WORK/in.pretty"
test "$(ls "$LIB/Stamp-S3B.pretty" | wc -l)" -eq 4 || { echo "footprint count wrong" >&2; exit 1; }

cp "$WORK/m5/KiCad/3D/M5Stack.3dshapes/Stamp-S3.step" "$LIB/Stamp-S3B.3dshapes/"
cp "$WORK/m5/Products/S007-V033_Stamp-S3A/Structures/Stamp-S3A.stl" "$LIB/mechanical/"
echo "hardware/lib rebuilt from Espressif ${ESP_SHA:0:8} + M5Stack ${M5_SHA:0:8}"
