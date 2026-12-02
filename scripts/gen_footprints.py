#!/usr/bin/env python3
"""Generate the Stamp-S3B module's own edge footprint (KiCad 7).

M5's Stamp-S3-SMD / -DIP / _PIN2.54_DIP are CARRIER land patterns: what a host board
uses to mount a Stamp. The S3B needs the module side: board outline, castellated
half-holes and the through-hole rows. Geometry below is taken from M5Stack files only:

  * Outline: the module outline drawn on F.SilkS of M5 Stamp-S3-SMD.kicad_mod
    (18 x 24 mm, 1 mm corner chamfers, two 2 x 1 mm notches at the antenna end). [M5]
  * Castellations: Stamp-S3.step board holes, dia 0.6 mm at x = +/-9.0 mm, 1.27 mm pitch.
    STEP y is mirrored relative to the footprint; pad numbering follows Stamp-S3-SMD. [M5]
  * Through holes at x = +/-7.62 mm: dia 0.85 mm on the 2.54 mm grid (= Stamp-S3_PIN2.54_DIP
    positions) and dia 0.55 mm in between (= Stamp-S3-DIP 1.27 mm positions). [M5 STEP]
  * Pads 29/30 (bottom, USB test pads) and 31 (bottom, 3 x 3 mm) at the Stamp-S3-SMD positions. [M5]
  * M2 hole centre (4.5, 3.5): silk circle in Stamp-S3-SMD + STEP hole. Diameter [U].
Copper sizes around those holes are engineering choices [E] for JLC 4-layer castellation.

Output: hardware/lib/Stamp-S3B-Parts.pretty/Stamp-S3B_Module.kicad_mod
Tested with Python 3.12, KiCad 7.0.11 (kicad-cli fp upgrade re-serialises and validates).
"""
import os
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'hardware', 'lib', 'Stamp-S3B-Parts.pretty')
_R = __import__('random').Random(1202)


def ts():
    return str(uuid.UUID(int=_R.getrandbits(128), version=4))


# Pad y positions (mm, KiCad y-down), numbering from M5 Stamp-S3-SMD [M5]
LEFT = {n: -10.16 + 1.27 * (n - 1) for n in range(1, 18)}           # pads 1..17, x = -9
RIGHT = {n: 10.16 - 1.27 * (n - 18) for n in range(18, 29)}         # pads 18..28, x = +9
BIG = {1, 3, 5, 7, 9, 11, 13, 15, 17, 18, 20, 22, 24, 26, 28}       # 2.54 mm DIP positions

OUTLINE = [(-8, -12), (-7, -12), (-7, -11), (-5, -11), (-5, -12), (5, -12), (5, -11), (7, -11),
           (7, -12), (8, -12), (9, -11), (9, 11), (8, 12), (-8, 12), (-9, 11), (-9, -11)]

CAST_DRILL, CAST_W, CAST_L = 0.6, 0.9, 2.4   # castellation: hole dia, pad width (along edge), pad length
CAST_OUT = 0.6                                # copper continues 0.6 mm past the edge: plated, then cut [E]
HOLE_PAD = {0.85: 1.15, 0.55: 0.85}           # drill -> annular pad dia (0.15 mm ring)
M2_DRILL = 2.2                                # [U] measure the S3A (STEP shows a 3.0 mm feature)


def f(v):
    return f'{v:.4f}'.rstrip('0').rstrip('.')


def main():
    os.makedirs(OUT, exist_ok=True)
    L = ['(footprint "Stamp-S3B_Module" (version 20221018) (generator pcbnew)',
         '  (layer "F.Cu")',
         '  (descr "Stamp-S3B module edge: outline, 28 castellations, 1.27/2.54 mm through-hole rows, '
         'bottom pads 29-31, M2 hole. Derived from M5Stack Stamp-S3-SMD + Stamp-S3.step; see scripts/gen_footprints.py")',
         '  (tags "Stamp-S3A Stamp-S3B castellated module")',
         '  (attr through_hole)',
         f'  (fp_text reference "REF**" (at 0 -13) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))) (tstamp {ts()}))',
         f'  (fp_text value "Stamp-S3B_Module" (at 0 13) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))) (tstamp {ts()}))']
    pts = OUTLINE + [OUTLINE[0]]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        L.append(f'  (fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width 0.1) (type solid)) '
                 f'(layer "Edge.Cuts") (tstamp {ts()}))')
        L.append(f'  (fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width 0.1) (type solid)) '
                 f'(layer "F.Fab") (tstamp {ts()}))')
    # M2 keep-out ring on F.SilkS as drawn by M5 (r = 2.2 around the hole) [M5]
    L.append(f'  (fp_circle (center 4.5 3.5) (end 6.7 3.5) (stroke (width 0.12) (type solid)) (fill none) '
             f'(layer "F.SilkS") (tstamp {ts()}))')

    for side, pads in ((-1, LEFT), (1, RIGHT)):
        for n, y in pads.items():
            # Castellation: KiCad "at" is the HOLE position (on the edge line, x = +/-9.0) and the
            # drill offset moves the COPPER: pad spans x = 7.2..9.6 (0.6 mm past the edge), so the
            # hole has a full ring before the fab cuts the board edge through it.
            cx = side * 9.0
            off = -side * (CAST_L / 2 - CAST_OUT)
            L.append(f'  (pad "{n}" thru_hole rect (at {f(cx)} {f(y)}) (size {f(CAST_L)} {f(CAST_W)}) '
                     f'(drill {f(CAST_DRILL)} (offset {f(off)} 0)) (property pad_prop_castellated) '
                     f'(layers "*.Cu" "*.Mask") (tstamp {ts()}))')
            d = 0.85 if n in BIG else 0.55
            L.append(f'  (pad "{n}" thru_hole circle (at {f(side * 7.62)} {f(y)}) (size {f(HOLE_PAD[d])} {f(HOLE_PAD[d])}) '
                     f'(drill {f(d)}) (layers "*.Cu" "*.Mask") (tstamp {ts()}))')
    # Bottom-side pads [M5 positions]; module-side sizes [E]
    L.append(f'  (pad "29" smd circle (at -7 11.4) (size 0.8 0.8) (layers "B.Cu" "B.Paste" "B.Mask") (tstamp {ts()}))')
    L.append(f'  (pad "30" smd circle (at -5.5 11.4) (size 0.8 0.8) (layers "B.Cu" "B.Paste" "B.Mask") (tstamp {ts()}))')
    L.append(f'  (pad "31" smd rect (at -2.328047 -1.0882) (size 3 3) (layers "B.Cu" "B.Mask") (tstamp {ts()}))')
    L.append(f'  (pad "" np_thru_hole circle (at 4.5 3.5) (size {f(M2_DRILL)} {f(M2_DRILL)}) (drill {f(M2_DRILL)}) '
             f'(layers "*.Cu" "*.Mask") (tstamp {ts()}))')
    L.append('  (model "${KIPRJMOD}/lib/Stamp-S3B.3dshapes/Stamp-S3.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    L.append(')')
    with open(os.path.join(OUT, 'Stamp-S3B_Module.kicad_mod'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    print('hardware/lib/Stamp-S3B-Parts.pretty/Stamp-S3B_Module.kicad_mod written')


if __name__ == '__main__':
    main()
