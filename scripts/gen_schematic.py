#!/usr/bin/env python3
"""Generate the Stamp-S3B rev A0 schematic (KiCad 7) from the design table below.

Outputs (paths relative to the repo root):
  hardware/lib/Stamp-S3B-Parts.kicad_sym   project symbols not in KiCad's stock library
  hardware/Stamp-S3B.kicad_sch             the schematic (single sheet, A3)
  hardware/Stamp-S3B.kicad_pro             minimal project file (KiCad fills in defaults)

Every connection is a local label on a pin end, so connectivity is exactly the PARTS
table. Pins not listed get a no-connect flag. Pin numbers are read from the symbol
libraries, never typed here. Check the result with scripts/check_schematic.py.

Sources for each block: docs/Stamp-S3B_design_spec.md (rev A0) §2-§6, docs/Stamp-S3B_pinmap.csv.
Tested with Python 3.12 + KiCad 7.0.11 stock libraries (/usr/share/kicad/symbols).
"""
import os
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from kicad10_to_kicad7 import parse, dump, find, Str  # noqa: E402

STOCK = os.environ.get('KICAD7_SYMBOL_DIR', '/usr/share/kicad/symbols')
HW = os.path.join(ROOT, 'hardware')
PROJECT = 'Stamp-S3B'


_RNG = __import__('random').Random(20261202)


def U():
    """Deterministic UUIDs: regenerating an unchanged table gives an identical file."""
    return str(uuid.UUID(int=_RNG.getrandbits(128), version=4))


# ------------------------------------------------------------ project symbols
def _pin(num, name, typ, x, y, ang, length=2.54):
    return ['pin', typ, 'line', ['at', str(x), str(y), str(ang)], ['length', str(length)],
            ['name', Str(name), ['effects', ['font', ['size', '1.27', '1.27']]]],
            ['number', Str(str(num)), ['effects', ['font', ['size', '1.27', '1.27']]]]]


def _sym(name, ref, value, descr, w, h, pins, fp='', ki_kw=''):
    """Rectangle symbol; pins = [(num, name, type, side, slot)] side in L/R/B/T, slot = index."""
    hw, hh = w / 2, h / 2
    gfx = ['symbol', Str(f'{name}_0_1'),
           ['rectangle', ['start', str(-hw), str(hh)], ['end', str(hw), str(-hh)],
            ['stroke', ['width', '0.254'], ['type', 'default']], ['fill', ['type', 'background']]]]
    pl = ['symbol', Str(f'{name}_1_1')]
    for num, pname, typ, side, slot in pins:
        if side == 'L':
            pl.append(_pin(num, pname, typ, -hw - 2.54, hh - 2.54 * (slot + 1), 0))
        elif side == 'R':
            pl.append(_pin(num, pname, typ, hw + 2.54, hh - 2.54 * (slot + 1), 180))
        elif side == 'B':
            pl.append(_pin(num, pname, typ, -hw + 2.54 * (slot + 1), -hh - 2.54, 90))
        else:
            pl.append(_pin(num, pname, typ, -hw + 2.54 * (slot + 1), hh + 2.54, 270))
    props = []
    for i, (k, v, hide) in enumerate([('Reference', ref, False), ('Value', value, False),
                                      ('Footprint', fp, True), ('Datasheet', '', True),
                                      ('Description', descr, True), ('ki_keywords', ki_kw, True)]):
        y = hh + 1.27 + (2.54 if k == 'Reference' else 0) if i < 2 else 0
        eff = ['effects', ['font', ['size', '1.27', '1.27']]]
        if hide:
            eff.append('hide')
        props.append(['property', Str(k), Str(v), ['id', str(i)], ['at', str(-hw), str(y), '0'], eff])
    return ['symbol', Str(name), ['in_bom', 'yes'], ['on_board', 'yes'], *props, gfx, pl]


def project_symbols():
    syms = []
    # TPS62840YBG (WCSP-6): balls per TI SLVSEC6 pin-function table:
    # A1 GND, A2 VOS, B1 VIN, B2 SW, C1 EN, C2 VSET. Replaces JW5712 (no public ball map, not stocked).
    syms.append(_sym('TPS62840YBG', 'U', 'TPS62840YBGR',
                     'TI 60 nA Iq 750 mA buck, 1.8-6.5 V in, Vout by VSET resistor (267k = 3.3 V), DSBGA-6. '
                     'Balls per TI SLVSEC6.',
                     12.7, 10.16,
                     [('B1', 'VIN', 'power_in', 'L', 0), ('C1', 'EN', 'input', 'L', 1),
                      ('C2', 'VSET', 'passive', 'L', 2), ('B2', 'SW', 'output', 'R', 0),
                      ('A2', 'VOS', 'input', 'R', 2), ('A1', 'GND', 'power_in', 'B', 1)],
                     fp='Package_BGA:Texas_DSBGA-6_0.95x1.488mm_Layout2x3_P0.4mm'))
    # AW35122FDR: load switch, FCDFN 1x1-4L. Terminals per the Awinic datasheet (LCSC C5125911),
    # top view: A1 OUT, A2 IN, B1 GND, B2 EN (active high, 7.1 MOhm internal pull-down).
    syms.append(_sym('AW35122FDR', 'U', 'AW35122FDR',
                     'Awinic load switch, FCDFN 1x1-4L, 0.5 mm pitch. Terminals per Awinic datasheet '
                     '(LCSC C5125911): A1 OUT, A2 IN, B1 GND, B2 EN.',
                     10.16, 7.62,
                     [('A2', 'IN', 'power_in', 'L', 0), ('B2', 'EN', 'input', 'L', 1),
                      ('A1', 'OUT', 'power_out', 'R', 0), ('B1', 'GND', 'power_in', 'B', 1)],
                     fp='Stamp-S3B-Parts:Awinic_FCDFN-4_1x1mm_P0.5mm'))
    # Module edge: Stamp-S3-SMD footprint pads 1-31 [M5]; names per docs/Stamp-S3B_pinmap.csv.
    edge = {1: 'G1', 2: 'G2', 3: 'G3', 4: 'G4', 5: 'G5', 6: 'G6', 7: 'G7', 8: 'G8', 9: 'G9',
            10: 'G10', 11: 'GND', 12: 'G11', 13: '5V', 14: 'G12', 15: 'G13', 16: 'G14',
            17: 'G15', 18: 'GND', 19: 'G39', 20: 'G0', 21: 'G40', 22: 'EN', 23: 'G41',
            24: 'G44/RX', 25: 'G42', 26: 'G43/TX', 27: 'G46', 28: '3V3',
            29: 'USB_DU_N_TP', 30: 'USB_DU_P_TP', 31: 'PAD31'}
    pins = []
    for n, nm in edge.items():
        side, slot = ('L', n - 1) if n <= 17 else ('R', n - 18)
        pins.append((n, nm, 'passive', side, slot))
    syms.append(_sym('STAMP_S3_EDGE', 'M', 'Stamp-S3 edge (SMD)',
                     'Stamp-S3A-compatible module edge: 28 castellations + 1.27/2.54 mm hole rows (same pad numbers) + bottom pads 29-31 [M5].',
                     22.86, 45.72, pins, fp='Stamp-S3B-Parts:Stamp-S3B_Module'))
    return ['kicad_symbol_lib', ['version', '20220914'], ['generator', 'kicad_symbol_editor'], *syms]


# ---------------------------------------------------------------- design table
# Part: ref, lib_id, value, footprint, (x, y), {pin_number: net}, extra fields.
# Footprint '' = not chosen yet [U]. dnp=True for parts fitted only by option.
R0402, C0402, C0603 = 'Resistor_SMD:R_0402_1005Metric', 'Capacitor_SMD:C_0402_1005Metric', 'Capacitor_SMD:C_0603_1608Metric'
TVS = 'Diode_SMD:D_0402_1005Metric'


def two(ref, lib, val, fp, at, n1, n2, **kw):
    return dict(ref=ref, lib=lib, value=val, fp=fp, at=at, pins={'1': n1, '2': n2}, **kw)


PARTS = [
    # ---- SoC [ESP] -----------------------------------------------------------------
    dict(ref='U1', lib='Stamp-S3B:ESP32-S3-PICO-1-N8R8', value='ESP32-S3-PICO-1-N8R8',
         fp='Stamp-S3B:LGA-56-1EP_7x7mm_P0.4mm_EP4x4mm', at=(210, 150),
         mpn='ESP32-S3-PICO-1-N8R8', ev='[ESP] D1; Plan B ESP32-S3R8 (QFN56) + quad flash if unobtainable',
         pins={'1': 'RF_LNA', '2': 'VDD_3V3', '3': 'VDD_3V3', '4': 'CHIP_PU', '20': 'VDD_3V3',
               '29': 'VDD_SPI', '46': 'VDD_3V3', '55': 'VDD_3V3', '56': 'VDD_3V3', '57': 'GND',
               **{str(n + 5): f'GPIO{n}' for n in range(0, 15)},          # G0-G14 on pins 5-19
               '21': 'GPIO15', '22': 'GPIO16', '23': 'GPIO17', '24': 'GPIO18',
               '25': 'USB_DU_N', '26': 'USB_DU_P', '27': 'GPIO21',
               '43': 'GPIO38', '44': 'GPIO39', '45': 'GPIO40', '47': 'GPIO41', '48': 'GPIO42',
               '49': 'GPIO43', '50': 'GPIO44', '51': 'GPIO45', '52': 'GPIO46',
               '36': 'GPIO48', '37': 'GPIO47'},
         nc_ok={'28', '38', '39', '40', '41', '42', '30', '31', '32', '33', '34', '35', '53', '54'}),
    two('C30', 'Device:C', '10uF', C0603, (250, 100), 'VDD_3V3', 'GND', ev='[E] SiP bulk (spec §6.1)'),
    two('C31', 'Device:C', '100nF', C0402, (258, 100), 'VDD_3V3', 'GND', ev='[E] SiP HF (spec §6.1)'),
    two('C32', 'Device:C', '1uF', C0402, (266, 100), 'VDD_SPI', 'GND', dnp=True,
        ev='[E] VDD_SPI output decoupling, value per PICO-1 ref design [U]'),
    two('R7', 'Device:R', '10k 1%', R0402, (150, 100), 'VDD_3V3', 'CHIP_PU', ev='[M5] EN RC'),
    two('C23', 'Device:C', '1uF', C0402, (158, 100), 'CHIP_PU', 'GND', ev='[M5] EN RC'),
    two('R8', 'Device:R', '10k 1%', R0402, (166, 100), 'GPIO45', 'GND',
        ev='[E] G45 strap pull-down: VDD_SPI 3.3 V (D7)'),
    # ---- Power: USB-C VBUS -> PPTC -> VIN_5V -> TPS62840 -> VDD_3V3 [M5 topology] -----------------
    dict(ref='J2', lib='Connector:USB_C_Receptacle_USB2.0_16P', value='HRO TYPE-C-31-M-12',
         fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', at=(40, 60), mpn='TYPE-C-31-M-12',
         ev='[M5] pattern: shell tabs (+/-4.32, 7.14/11.32) and pegs (+/-2.89, 7.67) match M5 Stamp-S3-SMD markers exactly',
         pins={'A1': 'GND', 'A12': 'GND', 'B1': 'GND', 'B12': 'GND', 'S1': 'GND',
               'A4': 'VBUS', 'A9': 'VBUS', 'B4': 'VBUS', 'B9': 'VBUS',
               'A5': 'CC1', 'B5': 'CC2', 'A6': 'USB_C_DP', 'B6': 'USB_C_DP',
               'A7': 'USB_C_DN', 'B7': 'USB_C_DN'}, nc_ok={'A8', 'B8'}),
    two('R1', 'Device:R', '5.1k 1%', R0402, (75, 40), 'CC1', 'GND', ev='[M5]'),
    two('R2', 'Device:R', '5.1k 1%', R0402, (90, 40), 'CC2', 'GND', ev='[M5]'),
    two('F1', 'Device:Polyfuse', 'PPTC 6V 1A', 'Fuse:Fuse_0805_2012Metric', (108, 40), 'VBUS', 'VIN_5V', ev='[M5] 6V/1A; 0805 size [E], MPN [U]'),
    two('D14', 'Device:D_TVS', 'PESDNC2FD5VB', TVS, (128, 40), 'VIN_5V', 'GND', ev='[M5]'),
    two('D3', 'Device:D_TVS', 'PESDNC2FD3V3B', TVS, (70, 75), 'USB_C_DP', 'GND', ev='[M5] ESD before choke'),
    two('D4', 'Device:D_TVS', 'PESDNC2FD3V3B', TVS, (70, 92), 'USB_C_DN', 'GND', ev='[M5] ESD before choke'),
    dict(ref='L5', lib='Device:L_Coupled', value='SDCW2012-2-900TF', fp='Stamp-S3B-Parts:Sunlord_SDCW2012_CMC_2.0x1.2mm',
         at=(115, 84), mpn='SDCW2012-2-900TF',
         ev='[M5] L5 function; part [E] Sunlord 90R@100MHz, LCSC C54888; windings (1)-(2),(4)-(3) per Sunlord DS',
         pins={'1': 'USB_C_DP', '2': 'USB_DU_P', '3': 'USB_C_DN', '4': 'USB_DU_N'}),
    dict(ref='U4', lib='Stamp-S3B-Parts:TPS62840YBG', value='TPS62840YBGR',
         fp='Package_BGA:Texas_DSBGA-6_0.95x1.488mm_Layout2x3_P0.4mm', at=(60, 130), mpn='TPS62840YBGR',
         ev='[E] replaces JW5712 (D9 rev B): ball map public (TI SLVSEC6), LCSC C2071139; 60 nA Iq',
         pins={'B1': 'VIN_5V', 'C1': 'BUCK_EN', 'C2': 'BUCK_VSET', 'B2': 'BUCK_SW', 'A2': 'VDD_3V3', 'A1': 'GND'}),
    two('R17', 'Device:R', '267k 1%', R0402, (40, 160), 'BUCK_VSET', 'GND', ev='[E] TI SLVSEC6 VSET table: 267k -> 3.3 V'),
    two('R16', 'Device:R', '100k 1%', R0402, (30, 120), 'VIN_5V', 'BUCK_EN', ev='[M5] buck EN'),
    two('C16', 'Device:C', '4.7uF 10V', C0603, (30, 140), 'VIN_5V', 'GND', ev='[E] TI SLVSEC6: 4.7 uF input cap; 0603 for DC-bias margin at 5 V (Claudius review)'),
    two('C18', 'Device:C', '100nF', C0402, (38, 140), 'VIN_5V', 'GND', ev='[M5] buck in'),
    two('L4', 'Device:L', '2.2uH MWTC201608S2R2', 'Inductor_SMD:L_Murata_DFE201610P', (90, 120),
        'BUCK_SW', 'VDD_3V3', ev='[M5] value; 2016 land per TI example DFE201612E [E]'),
    two('C21', 'Device:C', '10uF', C0603, (100, 140), 'VDD_3V3', 'GND', ev='[M5] buck out'),
    two('C22', 'Device:C', '10uF', C0603, (108, 140), 'VDD_3V3', 'GND', ev='[M5] buck out'),
    two('C25', 'Device:C', '10uF', C0603, (116, 140), 'VDD_3V3', 'GND', ev='[M5] buck out'),
    two('C15', 'Device:C', '1nF', C0402, (124, 140), 'VDD_3V3', 'GND', ev='[M5] buck out'),
    two('D2', 'Device:D_TVS', 'PESDNC2FD3V3B', TVS, (145, 140), 'VDD_3V3', 'GND', ev='[M5] 3V3 pad ESD'),
    # ---- Button, LED, backlight switch [M5] -----------------------------------------
    two('S1', 'Switch:SW_Push', 'TS-1088-AR02016', 'Stamp-S3B-Parts:XUNPU_TS-1088_4x3mm', (60, 200), 'GPIO0', 'GND',
        mpn='TS-1088-AR02016', ev='[M5] 4.0x3.0x2.0 button; part [E] XUNPU, JLC basic C720477; position [U]'),
    two('R4', 'Device:R', '10k 1%', R0402, (40, 190), 'VDD_3V3', 'GPIO0', ev='[M5] G0 pull-up'),
    two('D1', 'Device:D_TVS', 'PESDNC2FD3V3B', TVS, (60, 215), 'GPIO0', 'GND', ev='[M5]'),
    dict(ref='U2', lib='Stamp-S3B-Parts:AW35122FDR', value='AW35122FDR',
         fp='Stamp-S3B-Parts:Awinic_FCDFN-4_1x1mm_P0.5mm', at=(110, 200), mpn='AW35122FDR',
         ev='[M5] part; terminals + land per Awinic datasheet (LCSC C5125911)',
         pins={'A2': 'VDD_3V3', 'B2': 'GPIO38', 'A1': 'BL_3V3', 'B1': 'GND'}),
    two('C3', 'Device:C', '100nF', C0402, (90, 210), 'VDD_3V3', 'GND', ev='[M5]'),
    dict(ref='U3', lib='LED:WS2812B-2020', value='WS2812B-2020', fp='LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm',
         at=(150, 210), ev='[M5] VDD = BL_3V3', pins={'3': 'GPIO21', '4': 'BL_3V3', '2': 'GND'}, nc_ok={'1'}),
    two('C17', 'Device:C', '10uF', C0603, (130, 215), 'BL_3V3', 'GND', ev='[M5]'),
    # ---- Back-side FPC (spec §4) ----------------------------------------------------------
    two('R12', 'Device:R', '33R', R0402, (300, 60), 'GPIO47', 'DISP_SCK', ev='[E] SCK series 22-33 R'),
    two('R9', 'Device:R', '1k', R0402, (308, 60), 'CHIP_PU', 'DISP_RST', ev='[E] D5 RST from CHIP_PU'),
    two('R10', 'Device:R', '0R', R0402, (316, 60), 'DISP_CS', 'GND', ev='[E] D6 CS tied low (fitted)'),
    two('R11', 'Device:R', '0R', R0402, (324, 60), 'DISP_CS', 'GPIO18', dnp=True,
        ev='[E] D6 option CS-G (DNP; fit instead of R10)'),
    dict(ref='J3', lib='Connector_Generic_MountingPin:Conn_01x08_MountingPin', value='HDGC 0.5K-HX-8PWB',
         fp='Stamp-S3B-Parts:HDGC_0.5K-HX-8PWB_1x08-1MP_P0.50mm_Horizontal', at=(360, 70), mpn='0.5K-HX-8PWB',
         ev='[M5] part (LCSC C2919492); land per HDGC drawing; position + pin-1 orientation [U]',
         pins={'1': 'DISP_CS', '2': 'VDD_3V3', '3': 'DISP_SCK', '4': 'GPIO48', '5': 'GPIO45',
               '6': 'DISP_RST', '7': 'GND', '8': 'BL_3V3', 'MP': 'GND'}),
    dict(ref='J1', lib='Connector_Generic_MountingPin:Conn_01x12_MountingPin', value='HDGC 0.5K-HX-12PWB',
         fp='Stamp-S3B-Parts:HDGC_0.5K-HX-12PWB_1x12-1MP_P0.50mm_Horizontal', at=(360, 120), mpn='0.5K-HX-12PWB',
         ev='[M5] part (LCSC C2919494); land per HDGC drawing; position + pin-1 orientation [U]',
         pins={'1': 'DISP_CS', '2': 'VDD_3V3', '3': 'DISP_SCK', '4': 'GPIO48', '5': 'GPIO45',
               '6': 'DISP_RST', '7': 'GND', '8': 'BL_3V3', '9': 'GPIO16', '10': 'GPIO17',
               '11': 'GPIO18', '12': 'VIN_5V', 'MP': 'GND'}),
    # ---- RF pi-net (spec §6.5) ------------------------------------------------------------
    two('C40', 'Device:C', 'NC', C0402, (290, 200), 'RF_LNA', 'GND', dnp=True, ev='[E] pi shunt, tune on VNA'),
    two('L40', 'Device:R', '0R', R0402, (300, 200), 'RF_LNA', 'RF_ANT', ev='[E] pi series, 0R until tuned'),
    two('C41', 'Device:C', 'NC', C0402, (310, 200), 'RF_ANT', 'GND', dnp=True, ev='[E] pi shunt, tune on VNA'),
    dict(ref='ANT1', lib='Device:Antenna', value='2.4 GHz 3D antenna', fp='', at=(330, 190),
         ev='[M5] MPN/footprint [U] (measure S3A)', pins={'1': 'RF_ANT'}),
    # ---- Module edge + DIP + U0TXD series [M5] --------------------------------------------
    two('R5', 'Device:R', '510R 1%', R0402, (230, 250), 'GPIO43', 'U0TXD_PAD', ev='[M5] TX series'),
    dict(ref='M1', lib='Stamp-S3B-Parts:STAMP_S3_EDGE', value='Stamp-S3B module edge', fp='Stamp-S3B-Parts:Stamp-S3B_Module',
         at=(60, 260), ev='[M5] geometry from Stamp-S3-SMD + Stamp-S3.step; pads 29-31 nets [U]',
         pins={**{str(n): f'GPIO{n}' for n in range(1, 11)}, '11': 'GND', '12': 'GPIO11',
               '13': 'VIN_5V', '14': 'GPIO12', '15': 'GPIO13', '16': 'GPIO14', '17': 'GPIO15',
               '18': 'GND', '19': 'GPIO39', '20': 'GPIO0', '21': 'GPIO40', '22': 'CHIP_PU',
               '23': 'GPIO41', '24': 'GPIO44', '25': 'GPIO42', '26': 'U0TXD_PAD', '27': 'GPIO46',
               '28': 'VDD_3V3', '29': 'USB_DU_N', '30': 'USB_DU_P', '31': 'GND'}),
]


# ------------------------------------------------------------------- writer
def load_symbol(lib_id, local_libs):
    lib, name = lib_id.split(':')
    path = local_libs.get(lib) or os.path.join(STOCK, f'{lib}.kicad_sym')
    L = parse(open(path, encoding='utf-8').read())
    s = next(x for x in find(L, 'symbol') if x[1] == name)
    if find(s, 'extends'):
        raise SystemExit(f'{lib_id}: "extends" not supported by this generator')
    s = parse(dump(s))
    s[1] = Str(lib_id)
    return s


def pins_of(sym):
    out = {}
    for u in find(sym, 'symbol'):
        for p in find(u, 'pin'):
            num = str(find(p, 'number')[0][1])
            at = find(p, 'at')[0]
            out.setdefault(num, (float(at[1]), float(at[2]), int(float(at[3])), 'hide' in p))
    return out


def fmt(v):
    return f'{round(v, 4):g}'


def main():
    os.makedirs(os.path.join(HW, 'lib'), exist_ok=True)
    parts_lib = os.path.join(HW, 'lib', 'Stamp-S3B-Parts.kicad_sym')
    with open(parts_lib, 'w', encoding='utf-8') as f:
        f.write(dump(project_symbols()) + '\n')
    local = {'Stamp-S3B': os.path.join(HW, 'lib', 'Stamp-S3B.kicad_sym'), 'Stamp-S3B-Parts': parts_lib}

    root = U()
    libsyms, items, problems = {}, [], []
    for p in PARTS:
        if p['lib'] not in libsyms:
            libsyms[p['lib']] = load_symbol(p['lib'], local)
        sym = libsyms[p['lib']]
        pmap = pins_of(sym)
        X, Y = p['at']
        unknown = set(p['pins']) - set(pmap)
        if unknown:
            problems.append(f"{p['ref']}: pins {sorted(unknown)} not in {p['lib']}")
        inst = ['symbol', ['lib_id', Str(p['lib'])], ['at', fmt(X), fmt(Y), '0'], ['unit', '1'],
                ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'yes' if p.get('dnp') else 'no'], ['uuid', U()]]
        fields = [('Reference', p['ref'], False), ('Value', p['value'], False),
                  ('Footprint', p['fp'], True), ('Datasheet', '', True),
                  ('MPN', p.get('mpn', p['value']), True), ('Evidence', p.get('ev', ''), True)]
        for i, (k, v, hide) in enumerate(fields):
            eff = ['effects', ['font', ['size', '1.27', '1.27']]]
            if hide:
                eff.append('hide')
            dy = -6 if k == 'Reference' else (-3.5 if k == 'Value' else 0)
            inst.append(['property', Str(k), Str(v), ['at', fmt(X + 3), fmt(Y + dy), '0'], eff])
        for num in pmap:
            inst.append(['pin', Str(num), ['uuid', U()]])
        inst.append(['instances', ['project', Str(PROJECT),
                                   ['path', Str(f'/{root}'), ['reference', Str(p['ref'])], ['unit', '1']]]])
        items.append(inst)
        done = set()
        for num, (px, py, ang, hidden) in pmap.items():
            ex, ey = X + px, Y - py              # library y-up -> schematic y-down
            key = (round(ex, 3), round(ey, 3))
            net = p['pins'].get(num)
            if net:
                if key in done:
                    continue                      # stacked pins share one label
                done.add(key)
                lang = (ang + 180) % 360
                just = 'right' if lang == 180 else 'left' if lang == 0 else ('left' if lang == 90 else 'right')
                items.append(['label', Str(net), ['at', fmt(ex), fmt(ey), str(lang)],
                              ['fields_autoplaced'],
                              ['effects', ['font', ['size', '1.27', '1.27']], ['justify', just, 'bottom']],
                              ['uuid', U()]])
            elif not hidden and num not in p.get('nc_ok', set()):
                problems.append(f"{p['ref']} pin {num}: no net and not marked nc_ok")
                items.append(['no_connect', ['at', fmt(ex), fmt(ey)], ['uuid', U()]])
            elif not hidden:
                items.append(['no_connect', ['at', fmt(ex), fmt(ey)], ['uuid', U()]])
    if problems:
        raise SystemExit('design table problems:\n  ' + '\n  '.join(problems))

    title = ['title_block', ['title', Str('Stamp-S3B: Stamp-S3A-compatible module, 8 MB octal PSRAM')],
             ['date', Str('2026-12-02')], ['rev', Str('A0')],
             ['comment', '1', Str('Generated by scripts/gen_schematic.py from spec rev A0; do not hand-edit')],
             ['comment', '2', Str('Evidence tags per part in the hidden Evidence field: [M5] [ESP] [E] [U]')]]
    sch = ['kicad_sch', ['version', '20230121'], ['generator', 'eeschema'], ['uuid', Str(root)],
           ['paper', Str('A3')], title, ['lib_symbols', *libsyms.values()], *items,
           ['sheet_instances', ['path', Str('/'), ['page', Str('1')]]]]
    with open(os.path.join(HW, f'{PROJECT}.kicad_sch'), 'w', encoding='utf-8') as f:
        f.write(dump(sch) + '\n')
    pro = os.path.join(HW, f'{PROJECT}.kicad_pro')
    if not os.path.exists(pro):
        with open(pro, 'w', encoding='utf-8') as f:
            f.write('{\n  "meta": {\n    "filename": "%s.kicad_pro",\n    "version": 1\n  }\n}\n' % PROJECT)
    print(f'{len(PARTS)} parts written to hardware/{PROJECT}.kicad_sch')


if __name__ == '__main__':
    main()
