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
    awinic_fcdfn4()
    for n in (8, 12):
        hdgc_hx(n)
    sunlord_sdcw2012()
    xunpu_ts1088()


def _fp(name, descr, tags, body, crt, pads, extra=()):
    L = [f'(footprint "{name}" (version 20221018) (generator pcbnew)', '  (layer "F.Cu")',
         f'  (descr "{descr}")', f'  (tags "{tags}")', '  (attr smd)',
         f'  (fp_text reference "REF**" (at 0 {f(-crt[1] - 0.6)}) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))) (tstamp {ts()}))',
         f'  (fp_text value "{name}" (at 0 {f(crt[1] + 0.6)}) (layer "F.Fab") (effects (font (size 0.4 0.4) (thickness 0.06))) (tstamp {ts()}))',
         f'  (fp_rect (start {f(-body[0])} {f(-body[1])}) (end {f(body[0])} {f(body[1])}) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (tstamp {ts()}))',
         f'  (fp_rect (start {f(-crt[0])} {f(-crt[1])}) (end {f(crt[0])} {f(crt[1])}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (tstamp {ts()}))']
    L += list(extra)
    for num, x, y, w, h in pads:
        L.append(f'  (pad "{num}" smd rect (at {f(x)} {f(y)}) (size {f(w)} {f(h)}) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp {ts()}))')
    L.append(')')
    with open(os.path.join(OUT, name + '.kicad_mod'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    print(f'hardware/lib/Stamp-S3B-Parts.pretty/{name}.kicad_mod written')


def sunlord_sdcw2012():
    """Sunlord SDCW2012 (0805) 2-line CMC, recommended land per Sunlord SDCW datasheet:
    4 pads 0.9 x 0.4 mm, 0.8 mm gap in x (2.6 overall), 0.4 mm gap in y (1.2 overall).
    Terminals (1) TL, (2) TR, (4) BL, (3) BR; windings (1)-(2) and (4)-(3), dots at (1) and (4).
    Pad names follow KiCad Device:L_Coupled: 1-2 = winding (1)-(2), 3-4 = winding (4)-(3), so
    pads 1 and 3 are the dotted ends."""
    _fp('Sunlord_SDCW2012_CMC_2.0x1.2mm',
        'Sunlord SDCW2012 common-mode choke (0805), land per Sunlord datasheet; pad 1=(1), 2=(2), 3=(4), 4=(3); dots at pads 1 and 3',
        'common mode choke CMC 0805 Sunlord SDCW2012', (1.0, 0.6), (1.55, 0.9),
        [('1', -0.85, -0.4, 0.9, 0.4), ('2', 0.85, -0.4, 0.9, 0.4), ('3', -0.85, 0.4, 0.9, 0.4), ('4', 0.85, 0.4, 0.9, 0.4)])


def xunpu_ts1088():
    """XUNPU TS-1088 4.0 x 3.0 mm tact switch, PCB welding drawing: 2 pads 1.05 x 2.00 mm,
    3.40 mm inner / 5.50 mm outer span; body 3.9 x 3.0 (5.0 with tabs), actuator dia 1.8."""
    _fp('XUNPU_TS-1088_4x3mm',
        'XUNPU TS-1088 SMD tact switch 3.9 x 3.0 mm (TS-1088-AR02016 = 2.0 mm high), land per XUNPU drawing',
        'switch tactile SMD 4x3 TS-1088', (1.95, 1.5), (3.0, 1.75),
        [('1', -2.225, 0, 1.05, 2.0), ('2', 2.225, 0, 1.05, 2.0)],
        extra=[f'  (fp_circle (center 0 0) (end 0.9 0) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (tstamp {ts()}))'])


# HDGC 0.5K-HX-xxPWB recommended PCB pattern (HDGC drawing 0.5K-HX-4PWB sheet 2, via LCSC C2919492):
# signal pads 0.30 x 0.80 at 0.5 pitch; mounting pads 0.80 tall, outer span F, inner span E;
# signal-pad top to mounting-pad bottom 3.30 (pad centres 2.50 apart); housing width A.
HDGC_DIMS = {8: dict(A=6.00, B=3.50, E=5.10, F=5.90), 12: dict(A=8.00, B=5.50, E=7.10, F=7.90)}


def hdgc_hx(n):
    d = HDGC_DIMS[n]
    mw = (d['F'] - d['E']) / 2            # mounting pad width 0.40
    mx = (d['E'] + d['F']) / 4            # mounting pad centre x
    name = f'HDGC_0.5K-HX-{n}PWB_1x{n:02d}-1MP_P0.50mm_Horizontal'
    L = [f'(footprint "{name}" (version 20221018) (generator pcbnew)',
         '  (layer "F.Cu")',
         f'  (descr "HDGC 0.5K-HX-{n}PWB FPC, 0.5 mm pitch, 1.0 mm high, dual contact, hinged lid. Land pattern per HDGC drawing '
         f'(sheet 2 table: A {d["A"]}, B {d["B"]}, E {d["E"]}, F {d["F"]}). Pin 1 at -x [E: confirm against the part]")',
         '  (tags "FPC FFC 0.5mm HDGC 0.5K-HX")',
         '  (attr smd)',
         f'  (fp_text reference "REF**" (at 0 -1.3) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))) (tstamp {ts()}))',
         f'  (fp_text value "{name}" (at 0 4.2) (layer "F.Fab") (effects (font (size 0.4 0.4) (thickness 0.06))) (tstamp {ts()}))',
         f'  (fp_rect (start {f(-d["A"] / 2)} -0.4) (end {f(d["A"] / 2)} 2.85) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (tstamp {ts()}))',
         f'  (fp_rect (start {f(-d["A"] / 2 - 0.25)} -0.65) (end {f(d["A"] / 2 + 0.25)} 3.75) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (tstamp {ts()}))',
         f'  (fp_circle (center {f(-d["B"] / 2 - 0.6)} -0.6) (end {f(-d["B"] / 2 - 0.5)} -0.6) (stroke (width 0.1) (type solid)) (fill solid) (layer "F.SilkS") (tstamp {ts()}))']
    for i in range(n):
        x = -d['B'] / 2 + 0.5 * i
        L.append(f'  (pad "{i + 1}" smd rect (at {f(x)} 0) (size 0.3 0.8) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp {ts()}))')
    for sx in (-1, 1):
        L.append(f'  (pad "MP" smd rect (at {f(sx * mx)} 2.5) (size {f(mw)} 0.8) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp {ts()}))')
    L.append(')')
    with open(os.path.join(OUT, name + '.kicad_mod'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    print(f'hardware/lib/Stamp-S3B-Parts.pretty/{name}.kicad_mod written')


def awinic_fcdfn4():
    """AW35122FDR FCDFN 1x1-4L per the Awinic datasheet (LCSC C5125911): body 1.0 x 1.0 x 0.55 mm,
    4 terminals dia 0.23 mm at 0.5 mm pitch; recommended land = 4 x dia 0.23 mm pads (NSMD),
    mask opening 0.05 mm around. Top view: A1 OUT (pin-1 corner, top-left), A2 IN, B1 GND, B2 EN."""
    L = ['(footprint "Awinic_FCDFN-4_1x1mm_P0.5mm" (version 20221018) (generator pcbnew)',
         '  (layer "F.Cu")',
         '  (descr "Awinic FCDFN 1x1-4L (AW35122FDR), 0.5 mm pitch, 4 x 0.23 mm NSMD pads; Awinic datasheet via LCSC C5125911")',
         '  (tags "FCDFN DFN 1x1 Awinic AW35122")',
         '  (attr smd)',
         f'  (fp_text reference "REF**" (at 0 -1.3) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))) (tstamp {ts()}))',
         f'  (fp_text value "Awinic_FCDFN-4_1x1mm_P0.5mm" (at 0 1.3) (layer "F.Fab") (effects (font (size 0.4 0.4) (thickness 0.06))) (tstamp {ts()}))',
         f'  (fp_rect (start -0.5 -0.5) (end 0.5 0.5) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (tstamp {ts()}))',
         f'  (fp_rect (start -0.75 -0.75) (end 0.75 0.75) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (tstamp {ts()}))',
         f'  (fp_circle (center -0.75 -0.75) (end -0.7 -0.75) (stroke (width 0.1) (type solid)) (fill solid) (layer "F.SilkS") (tstamp {ts()}))']
    for name, x, y in (('A1', -0.25, -0.25), ('A2', 0.25, -0.25), ('B1', -0.25, 0.25), ('B2', 0.25, 0.25)):
        L.append(f'  (pad "{name}" smd circle (at {x} {y}) (size 0.23 0.23) (layers "F.Cu" "F.Paste" "F.Mask") '
                 f'(solder_mask_margin 0.05) (tstamp {ts()}))')
    L.append(')')
    with open(os.path.join(OUT, 'Awinic_FCDFN-4_1x1mm_P0.5mm.kicad_mod'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    print('hardware/lib/Stamp-S3B-Parts.pretty/Awinic_FCDFN-4_1x1mm_P0.5mm.kicad_mod written')


if __name__ == '__main__':
    main()
