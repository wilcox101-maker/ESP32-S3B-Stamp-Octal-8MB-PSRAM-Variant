#!/usr/bin/env python3
"""Check the Stamp-S3B schematic netlist against the pin map and spec rev A0.

Independent of gen_schematic.py: it reads only the netlist KiCad exports and
docs/Stamp-S3B_pinmap.csv, plus the spec rules written out below.

  kicad-cli sch export netlist --format kicadxml -o /tmp/s3b.xml hardware/Stamp-S3B.kicad_sch
  python3 scripts/check_schematic.py /tmp/s3b.xml

Exit 0 = all checks pass. Tested with KiCad 7.0.11, Python 3.12.
"""
import csv
import os
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails, notes = [], []


def check(cond, msg):
    (notes if cond else fails).append(('PASS ' if cond else 'FAIL ') + msg)


def load(path):
    x = ET.parse(path).getroot()
    nets, pin2net, comps = {}, {}, {}
    for c in x.find('components'):
        fields = {f.get('name'): (f.text or '') for f in c.iter('field')}
        comps[c.get('ref')] = dict(value=c.findtext('value'), footprint=c.findtext('footprint') or '',
                                   dnp=any(p.get('name') == 'dnp' for p in c.iter('property')), **fields)
    for n in x.find('nets'):
        name = n.get('name').lstrip('/')
        nodes = [(nd.get('ref'), nd.get('pin')) for nd in n.findall('node')]
        nets[name] = nodes
        for nd in nodes:
            pin2net[nd] = name
    return nets, pin2net, comps


def main(path):
    nets, pin2net, comps = load(path)
    net = lambda ref, pin: pin2net.get((ref, str(pin)))  # noqa: E731

    def between(ref, a, b):
        """Two-pin part ref connects nets a and b (either orientation)."""
        return {net(ref, 1), net(ref, 2)} == {a, b}

    # 1. Edge pads (M1) and 2.54 DIP (M2) against docs/Stamp-S3B_pinmap.csv
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'docs', 'Stamp-S3B_pinmap.csv'))))
    for r in rows:
        if r['interface'] != 'edge':
            continue
        pad, want = r['pin'], r['stamp_s3b_net']
        got = net('M1', pad)
        if pad == '26':     # G43 via 510R [M5]
            check(got == 'U0TXD_PAD' and between('R5', 'GPIO43', 'U0TXD_PAD'),
                  f'edge 26 -> R5 510R -> GPIO43 (got {got})')
        else:
            check(got == want, f'edge {pad} {r["signal"]}: {want} (got {got})')
    check(net('M1', 31) == 'GND', 'edge pad 31 -> GND [U: measure]')

    # 2. FPC J3 (8P) and J1 (12P) against pinmap fpc rows + spec §4 options
    fpc = {'1': 'DISP_CS', '2': 'VDD_3V3', '3': 'DISP_SCK', '4': 'GPIO48', '5': 'GPIO45',
           '6': 'DISP_RST', '7': 'GND', '8': 'BL_3V3'}
    for j, extra in (('J3', {}), ('J1', {'9': 'GPIO16', '10': 'GPIO17', '11': 'GPIO18', '12': 'VIN_5V'})):
        for pin, want in {**fpc, **extra}.items():
            check(net(j, pin) == want, f'{j}-{pin}: {want} (got {net(j, pin)})')
    check(between('R12', 'GPIO47', 'DISP_SCK'), 'DISP_SCK <- series R from GPIO47 (pinmap: GPIO47)')
    check(between('R9', 'CHIP_PU', 'DISP_RST') and comps['R9']['value'].startswith('1k'), 'DISP_RST <- 1k from CHIP_PU')
    check(between('R10', 'DISP_CS', 'GND') and not comps['R10']['dnp'], 'DISP_CS -> 0R to GND fitted (default)')
    check(between('R11', 'DISP_CS', 'GPIO18') and comps['R11']['dnp'], 'DISP_CS -> 0R to GPIO18 DNP (option CS-G)')
    check(between('R8', 'GPIO45', 'GND') and comps['R8']['value'].startswith('10k'), 'G45 strap: 10k pull-down')
    check(net('U2', 'B2') == 'GPIO38' and net('U2', 'A1') == 'BL_3V3' and net('U2', 'A2') == 'VDD_3V3'
          and net('U2', 'B1') == 'GND', 'AW35122 IN A2=3V3, EN B2=G38, OUT A1=BL_3V3, GND B1 (Awinic DS)')
    check(net('U3', 4) == 'BL_3V3' and net('U3', 3) == 'GPIO21', 'WS2812 VDD=BL_3V3, DIN=G21')

    # 3. SoC: PSRAM pins untouched, power pins, every used GPIO lands on the right LGA pin
    for p in ('28', '38', '39', '40', '41', '42'):
        n = net('U1', p)
        check(n is None or n.startswith('unconnected-') or len(nets.get(n, [])) == 1,
              f'U1 pin {p} (G26/G33-37, PSRAM) not connected')
    for p in ('2', '3', '20', '46', '55', '56'):
        check(net('U1', p) == 'VDD_3V3', f'U1 supply pin {p} on VDD_3V3')
    check(net('U1', 57) == 'GND', 'U1 EP 57 on GND')
    vspi = nets.get(net('U1', 29), [])
    check(len(vspi) == 2 and any(r == 'C32' for r, _ in vspi) and comps['C32']['dnp'],
          'VDD_SPI (29) only to C32 (DNP)')
    lga = {0: 5, **{n: n + 5 for n in range(1, 15)}, 15: 21, 16: 22, 17: 23, 18: 24, 21: 27, 38: 43,
           39: 44, 40: 45, 41: 47, 42: 48, 43: 49, 44: 50, 45: 51, 46: 52, 47: 37, 48: 36}   # [ESP] pin table
    for g, p in lga.items():
        check(net('U1', p) == f'GPIO{g}', f'GPIO{g} on U1 pin {p}')
    check(net('U1', 25) == 'USB_DU_N' and net('U1', 26) == 'USB_DU_P', 'USB D-/D+ on U1 25/26')
    check(net('U1', 4) == 'CHIP_PU', 'CHIP_PU on U1 pin 4')

    # 4. Power, reset, straps, USB [M5]
    check(between('R7', 'VDD_3V3', 'CHIP_PU') and between('C23', 'CHIP_PU', 'GND'), 'EN RC 10k/1uF')
    check(between('R4', 'VDD_3V3', 'GPIO0') and between('S1', 'GPIO0', 'GND'), 'G0 pull-up + button to GND')
    pulls46 = [r for r, _ in nets.get('GPIO46', []) if r not in ('U1', 'M1')]
    check(not pulls46, f'G46: nothing on-module pulls it (got {pulls46})')
    check(between('F1', 'VBUS', 'VIN_5V'), 'VBUS -> PPTC -> VIN_5V')
    check(between('R1', 'CC1', 'GND') and between('R2', 'CC2', 'GND'), 'CC1/CC2 5.1k to GND')
    check({net('J2', 'A6'), net('J2', 'B6')} == {'USB_C_DP'} and {net('J2', 'A7'), net('J2', 'B7')} == {'USB_C_DN'},
          'USB-C D+/D- pairs joined')
    check(between('D3', 'USB_C_DP', 'GND') and between('D4', 'USB_C_DN', 'GND'), 'USB ESD before choke')
    check(net('L5', 1) == 'USB_C_DP' and net('L5', 2) == 'USB_DU_P' and net('L5', 3) == 'USB_C_DN'
          and net('L5', 4) == 'USB_DU_N', 'CMC between connector and SoC')
    check(net('U4', 'B1') == 'VIN_5V' and net('U4', 'A2') == 'VDD_3V3' and net('U4', 'A1') == 'GND'
          and net('U4', 'B2') == 'BUCK_SW', 'TPS62840 VIN B1 / VOS A2 / GND A1 / SW B2 (TI SLVSEC6)')
    check(between('R17', 'BUCK_VSET', 'GND') and net('U4', 'C2') == 'BUCK_VSET'
          and comps['R17']['value'].startswith('267k'), 'VSET 267k to GND -> 3.3 V (TI SLVSEC6)')
    check(between('R16', 'VIN_5V', 'BUCK_EN') and net('U4', 'C1') == 'BUCK_EN', 'buck EN via 100k from VIN')
    check(between('L4', 'BUCK_SW', 'VDD_3V3'), 'L4 2.2uH SW -> VDD_3V3')
    out_caps = sum(1 for r in ('C21', 'C22', 'C25') if between(r, 'VDD_3V3', 'GND'))
    check(out_caps == 3 and between('C15', 'VDD_3V3', 'GND'), 'buck out 3x10uF + 1nF')
    check(between('L40', 'RF_LNA', 'RF_ANT') and net('ANT1', 1) == 'RF_ANT', 'LNA_IN -> pi -> antenna')

    # 5. Hygiene: no single-node nets except the PSRAM/no-connect ones
    singles = [n for n, nodes in nets.items() if len(nodes) == 1 and not n.startswith('unconnected-')]
    check(not singles, f'no single-node named nets ({singles})')
    # 6. Footprints: each assigned footprint exists and has a pad for every connected pin
    fpdirs = {'Stamp-S3B': os.path.join(ROOT, 'hardware', 'lib', 'Stamp-S3B.pretty'),
              'Stamp-S3B-Parts': os.path.join(ROOT, 'hardware', 'lib', 'Stamp-S3B-Parts.pretty')}
    stock = os.environ.get('KICAD7_FOOTPRINT_DIR', '/usr/share/kicad/footprints')
    import re
    for ref, c in sorted(comps.items()):
        if not c['footprint']:
            continue
        lib, name = c['footprint'].split(':')
        path = os.path.join(fpdirs.get(lib, os.path.join(stock, lib + '.pretty')), name + '.kicad_mod')
        if not os.path.exists(path):
            check(False, f'{ref}: footprint {c["footprint"]} not found')
            continue
        pads = set(re.findall(r'\(pad "?([^"\s()]*)"?\s', open(path, encoding='utf-8').read()))  # quoted or legacy unquoted
        used = {p for (r, p) in pin2net if r == ref and not pin2net[(r, p)].startswith('unconnected-')}
        missing = sorted(used - pads)
        check(not missing, f'{ref}: {name} has pads for all connected pins{" (missing " + str(missing) + ")" if missing else ""}')
    mod = open(os.path.join(fpdirs['Stamp-S3B-Parts'], 'Stamp-S3B_Module.kicad_mod'), encoding='utf-8').read()
    for n in range(1, 29):
        holes = re.findall(r'\(pad "%d" thru_hole' % n, mod)
        check(len(holes) == 2, f'module pad {n}: castellation + through-hole row ({len(holes)} found)')
    check(len(re.findall(r'pad_prop_castellated', mod)) == 28, 'module: 28 castellated pads')
    unknown_fp = sorted(r for r, c in comps.items() if not c['footprint'])
    notes.append(f'INFO parts with footprint still [U]: {", ".join(unknown_fp)}')
    notes.append(f'INFO {len(comps)} parts, {len(nets)} nets')

    print('\n'.join(notes + fails))
    print(f'\n{len(fails)} failures')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/s3b.xml'))
