#!/usr/bin/env python3
"""Build hardware/Stamp-S3B.kicad_pcb (rev A0 placement, KiCad 7) from the schematic netlist.

  kicad-cli sch export netlist --format kicadxml -o /tmp/s3b.xml hardware/Stamp-S3B.kicad_sch
  python3 scripts/gen_pcb.py /tmp/s3b.xml

What it does:
  * 4-layer board, 1.0 mm, JLC-capable rules (0.1 mm track/space, 0.45/0.2 mm vias). [E]
  * The module footprint (M1, Stamp-S3B_Module) carries the board outline, castellations,
    hole rows and bottom pads; it is placed at the board origin.
  * J2 (USB-C) goes at the position derived from M5's footprint markers: (0, 10.27). [M5]
  * Every other part with a footprint is placed near a target point on its side and moved
    (spiral search) until its courtyard clears the board edge, keep-outs and other parts.
  * Parts without a footprint yet ([U]: ANT1, J1, J3, L5, S1, U2) are reported, not placed.
Placement is PROVISIONAL: layout freeze waits for the Stamp-S3A measurements (handoff §6).
No routing. Run with system python3 (needs pcbnew from KiCad 7.0.x).
"""
import math
import os
import sys
import xml.etree.ElementTree as ET

import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOCK = os.environ.get('KICAD7_FOOTPRINT_DIR', '/usr/share/kicad/footprints')
LIBS = {'Stamp-S3B': os.path.join(ROOT, 'hardware', 'lib', 'Stamp-S3B.pretty'),
        'Stamp-S3B-Parts': os.path.join(ROOT, 'hardware', 'lib', 'Stamp-S3B-Parts.pretty')}
OX, OY = 100.0, 100.0          # board origin (module centre) in KiCad page coordinates
MM = pcbnew.FromMM

# Usable placement window (module frame, mm): inside the through-hole rows and away from edges.
X_LIM = 6.75                   # |x| <= 6.75: clears the 7.62 mm hole rows (pad r 0.575) [E]
X_LIM_TR = 8.6                 # top-right corner (y < -3.3): no castellations/holes on the right [M5]
Y_TOP_MIN = -6.3               # top side: y > -6.3 leaves the antenna end clear [E][U: antenna size]
Y_BOT_MIN = -11.0
Y_MAX = 5.3                    # top: stop above the USB-C SMD pads (y ~ 5.5) [M5-derived]
Y_MAX_B = 11.5                 # bottom: J2 is top-mount; only its tab/peg holes block the bottom
KEEPOUT = [('circle', 4.5, 3.5, 2.25),                         # M2 screw head ring [M5 silk]
           ('rect', -7.2, -12.5, -4.8, -10.8),                 # antenna-end notches + 0.2 mm [M5 outline]
           ('rect', 4.8, -12.5, 7.2, -10.8),
           ('rect', 7.8, -12.5, 9.5, -10.8)]                   # top-right chamfer
BOTTOM_KEEPOUT = [('rect', -3.98, -2.74, -0.68, 0.56),         # pad 31 (3 x 3 mm) + 0.15 mm
                  ('rect', -7.6, 10.8, -4.9, 12.0)]            # pads 29/30

# (ref -> side, target x, target y) in module frame; side 'F' top, 'B' bottom. [E]
# Bottom y < -4.5 is held free for the back-side FPC connectors J1/J3 (probable zone from the
# Eco1.User rectangle in M5 Stamp-S3-SMD: x -6.53..8.71, y -11.49..-4.64) [U: measure item 3].
PLACE = {
    # top: SoC, its local parts, RF feed, LED, USB-side protection
    'U1': ('F', -2.6, -2.2),
    'C31': ('F', 1.9, -1.2), 'C30': ('F', 1.9, 0.6), 'C32': ('F', -3.9, 2.4),
    'R7': ('F', -5.7, 1.4), 'C23': ('F', -5.7, 2.7), 'R8': ('F', 1.9, -3.2),
    'C40': ('F', -6.0, -6.8), 'L40': ('F', -4.6, -6.8), 'C41': ('F', -3.2, -6.8),
    'U3': ('F', 5.4, -5.3), 'D2': ('F', 1.2, 2.4),
    'R1': ('F', -1.2, 4.6), 'D14': ('F', -3.0, 4.7), 'F1': ('B', -5.1, 4.3),
    'J2': ('F', 0.0, 10.27),
    # bottom: buck, USB ESD, FPC series/option resistors, misc
    'U4': ('B', 4.2, -2.6), 'L4': ('B', 4.2, -0.6), 'C16': ('B', 2.4, -3.6), 'C18': ('B', 5.8, -3.6),
    'R16': ('B', 5.9, -2.0), 'R17': ('B', 2.4, -2.2),
    'C21': ('B', 2.6, 0.9), 'C22': ('B', 4.4, 1.3), 'C25': ('B', -2.0, 1.8), 'C15': ('B', 6.0, -0.8),
    'D3': ('B', -1.2, 6.4), 'D4': ('B', 1.2, 6.4), 'R2': ('B', -2.2, 8.2),
    'R9': ('B', -5.8, -3.6), 'R10': ('B', -5.8, -2.4), 'R11': ('B', -5.8, -1.2), 'R12': ('B', -5.8, 0.0),
    'C17': ('B', 0.8, -3.8), 'C3': ('B', 0.6, -1.6), 'R4': ('B', -5.8, 1.6), 'D1': ('B', -5.8, 2.8),
    'R5': ('B', 0.6, 2.6), 'U2': ('B', 1.6, -2.6),
    # back-side FPC connectors in the Eco1 zone (x -6.53..8.71, y -11.49..-4.64), side by side [M5][U position]
    'J1': ('B', -2.45, -7.0), 'J3': ('B', 5.38, -7.0),
    'L5': ('B', 1.8, 8.6), 'S1': ('F', -3.8, -9.3),
}
RF_YMIN = -7.6   # the pi-net may sit at the antenna boundary, next to LNA_IN [E]
ANT_KO = (-0.5, -12.5, 9.5, -7.7)   # antenna keep-out x0, y0, x1, y1 (module frame) [E]
# PROVISIONAL split of the antenna end [U: measure the S3A antenna + button]: antenna top-right,
# user button S1 top-left (near M5's Eco1 marker crosses at x -3.48 / -1.28).
BOT_FPC_YMIN = -4.5


def load(fpid):
    lib, name = fpid.split(':')
    path = LIBS.get(lib, os.path.join(STOCK, lib + '.pretty'))
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit(f'cannot load {fpid}')
    return fp


def bbox_mm(fp):
    """Courtyard bbox (fallback: pad bbox) in board mm."""
    fp.BuildCourtyardCaches()
    side = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    poly = fp.GetCourtyard(side)
    if poly.OutlineCount():
        b = poly.BBox()
    else:
        b = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(b.GetX()), pcbnew.ToMM(b.GetY()),
            pcbnew.ToMM(b.GetX() + b.GetWidth()), pcbnew.ToMM(b.GetY() + b.GetHeight()))


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def legal(box, side, ref=''):
    x0, y0, x1, y1 = (box[0] - OX, box[1] - OY, box[2] - OX, box[3] - OY)
    ymin = (RF_YMIN if ref in ('C40', 'L40', 'C41') else Y_TOP_MIN) if side == 'F' else BOT_FPC_YMIN
    ymax = Y_MAX if side == 'F' else Y_MAX_B
    xmax = X_LIM_TR if y1 < -3.3 else X_LIM   # right castellations stop at y = -2.54 [M5]
    if ref in ('J1', 'J3') or (ref == 'S1' and side == 'F'):
        ymin = -11.9                         # FPC connectors sit in the reserved FPC zone
    if x0 < -X_LIM or x1 > xmax or y0 < ymin or y1 > ymax:
        return False
    for k in KEEPOUT + (BOTTOM_KEEPOUT if side == 'B' else []):
        if k[0] == 'circle':
            _, cx, cy, r = k
            nx, ny = min(max(cx, x0), x1), min(max(cy, y0), y1)
            if (nx - cx) ** 2 + (ny - cy) ** 2 < r * r:
                return False
        elif overlaps((x0, y0, x1, y1), k[1:]):
            return False
    return True


def main(netlist):
    x = ET.parse(netlist).getroot()
    comps = {c.get('ref'): (c.findtext('footprint') or '', c.findtext('value')) for c in x.find('components')}
    pin_net = {}
    for n in x.find('nets'):
        for nd in n.findall('node'):
            pin_net[(nd.get('ref'), nd.get('pin'))] = n.get('name').lstrip('/')

    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(MM(1.0))
    ds.m_TrackMinWidth = MM(0.1)
    ds.m_MinClearance = MM(0.1)
    ds.m_ViasMinSize = MM(0.4)
    ds.m_MinThroughDrill = MM(0.2)
    ds.m_CopperEdgeClearance = MM(0.2)
    nc = ds.m_NetSettings.m_DefaultNetClass
    nc.SetClearance(MM(0.1)); nc.SetTrackWidth(MM(0.15)); nc.SetViaDiameter(MM(0.45)); nc.SetViaDrill(MM(0.2))

    nets = {}

    def netcode(name):
        if name not in nets:
            ni = pcbnew.NETINFO_ITEM(board, name)
            board.Add(ni)
            nets[name] = ni
        return nets[name]

    placed, skipped, boxes = [], [], {'F': [], 'B': []}
    order = ['M1', 'J2', 'U1'] + [r for r in PLACE if r not in ('J2', 'U1')]
    for ref in order + sorted(set(comps) - set(order)):
        fpid, value = comps.get(ref, ('', ''))
        if not fpid:
            skipped.append(ref)
            continue
        fp = load(fpid)
        fp.SetReference(ref)
        fp.SetValue(value)
        board.Add(fp)
        for pad in fp.Pads():
            net = pin_net.get((ref, pad.GetNumber()))
            if net and not net.startswith('unconnected-'):
                pad.SetNet(netcode(net))
        if ref == 'M1':
            fp.SetPosition(pcbnew.VECTOR2I(MM(OX), MM(OY)))
            placed.append(ref)
            continue
        side, tx, ty = PLACE.get(ref, ('B', 0.0, 0.0))
        if os.environ.get('S3B_ALL_TOP'):
            side = 'F'   # what-if: single-sided assembly (Claudius review)
        if side == 'B':
            fp.Flip(fp.GetPosition(), False)
        fixed = ref == 'J2'
        ok = False
        for step in range(0, 4000):
            # spiral: radius grows 0.05 mm per turn-quarter
            a = step * 0.5
            r = 0.0 if step == 0 else 0.05 * math.sqrt(step) * 2
            px, py = tx + r * math.cos(a), ty + r * math.sin(a)
            fp.SetPosition(pcbnew.VECTOR2I(MM(OX + px), MM(OY + py)))
            box = bbox_mm(fp)
            if fixed or (legal(box, side, ref) and not any(overlaps(box, b) for b in boxes[side])):
                ok = True
                break
        boxes[side].append(bbox_mm(fp))
        if ref == 'J2':      # on the bottom only its shell-tab holes and pegs exist (+0.2 mm)
            for pad in fp.Pads():
                if pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                    bb = pad.GetBoundingBox()
                    boxes['B'].append((pcbnew.ToMM(bb.GetX()) - 0.2, pcbnew.ToMM(bb.GetY()) - 0.2,
                                       pcbnew.ToMM(bb.GetRight()) + 0.2, pcbnew.ToMM(bb.GetBottom()) + 0.2))
        placed.append(ref if ok else ref + '(NO-FIT)')

    # Antenna keep-out [E][U: antenna MPN/size]: no tracks, vias or pours on any copper layer at the
    # antenna end, right of the left hole row and above the RF pi-net. Footprints/pads stay allowed
    # so ANT1 can be placed inside it once its footprint is known.
    ko = pcbnew.ZONE(board)
    ko.SetIsRuleArea(True)
    ko.SetDoNotAllowTracks(True); ko.SetDoNotAllowVias(True); ko.SetDoNotAllowCopperPour(True)
    ko.SetDoNotAllowPads(False); ko.SetDoNotAllowFootprints(False)
    cu = pcbnew.LSET()
    for lyr in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        cu.AddLayer(lyr)
    ko.SetLayerSet(cu)                  # the board's 4 copper layers only
    ko.SetZoneName('ANTENNA_KEEPOUT')
    ol = ko.Outline()
    ol.NewOutline()
    for kx, ky in ((ANT_KO[0], ANT_KO[1]), (ANT_KO[2], ANT_KO[1]), (ANT_KO[2], ANT_KO[3]), (ANT_KO[0], ANT_KO[3])):
        ol.Append(MM(OX + kx), MM(OY + ky))
    board.Add(ko)

    out = os.environ.get('S3B_PCB_OUT') or os.path.join(ROOT, 'hardware', 'Stamp-S3B.kicad_pcb')
    board.Save(out)
    nofit = [p for p in placed if p.endswith('(NO-FIT)')]
    print(f'placed {len(placed)} footprints; not fitted: {nofit or "none"}; no footprint yet: {skipped}')
    return 1 if nofit else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/s3b.xml'))
