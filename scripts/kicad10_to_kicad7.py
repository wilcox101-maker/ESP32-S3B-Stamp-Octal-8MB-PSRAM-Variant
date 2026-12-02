#!/usr/bin/env python3
"""Down-convert KiCad 9/10 symbol and footprint S-expressions to KiCad 7 syntax.

Written for the Stamp-S3B project library. It handles exactly what appears in
the Espressif ESP32-S3-PICO-1 symbol/footprint and the M5Stack Stamp-S3
footprints. It is not a general converter. Always re-open the output with
`kicad-cli sym upgrade` / `kicad-cli fp upgrade` (KiCad 7) so KiCad itself
re-serialises it, and check the result loads.

Usage:
  kicad10_to_kicad7.py sym  <in.kicad_sym> <symbol-name> <out.kicad_sym> [--rename NEW]
                            [--pin-type NUM=TYPE ...] [--pin-name NUM=NAME ...]
                            [--prop KEY=VALUE ...] [--show-pin NUM ...]
  kicad10_to_kicad7.py fp   <in.kicad_mod> <out.kicad_mod> [--name NEW] [--descr TEXT] [--model PATH]

Tested with: Python 3.12, kicad-cli 7.0.11 (Ubuntu 24.04 package).
"""
import argparse
import re
import sys
import uuid as uuidlib


# ---------------------------------------------------------------- s-expr I/O
TOKEN = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))')


def parse(text):
    stack, cur = [], []
    pos = 0
    while True:
        m = TOKEN.match(text, pos)
        if not m or m.end() == pos:
            break
        pos = m.end()
        if m.group(1):
            stack.append(cur)
            cur = []
        elif m.group(2):
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif m.group(3) is not None:
            cur.append(Str(m.group(3)[1:-1]))
        else:
            cur.append(m.group(4))
    if stack:
        raise ValueError("unbalanced parentheses")
    return cur[0]


class Str(str):
    """A quoted string atom."""


def dump(node, indent=0):
    if not isinstance(node, list):
        if isinstance(node, Str):
            # Str holds the raw text between the quotes (escapes kept as-is).
            return '"' + node + '"'
        return node
    pad = '\t' * indent
    simple = all(not isinstance(c, list) for c in node)
    if simple:
        return '(' + ' '.join(dump(c) for c in node) + ')'
    # Keep child order exactly: KiCad's parser is order-sensitive in places
    # (e.g. "(pin_names (offset 1.016) hide)"). Lists go on new lines, atoms stay inline.
    out = '('
    first = True
    for c in node:
        if isinstance(c, list):
            out += '\n' + pad + '\t' + dump(c, indent + 1)
        else:
            out += ('' if first else ' ') + dump(c)
        first = False
    return out + '\n' + pad + ')'


def head(n):
    return n[0] if isinstance(n, list) and n else None


def find(n, key):
    return [c for c in n if head(c) == key]


# Tokens KiCad 7 does not know (or that only carry new defaults).
DROP_SYM = {'exclude_from_sim', 'in_pos_files', 'duplicate_pin_numbers_are_jumpers',
            'show_name', 'do_not_autoplace', 'embedded_fonts', 'generator_version',
            'jumper_pin_groups', 'body_styles'}
# 'group' is dropped because its (members ...) list refers to the uuids removed below.
DROP_FP = {'embedded_fonts', 'generator_version', 'thermal_bridge_angle', 'uuid',
           'property', 'net_tie_pad_groups', 'zone_connect', 'teardrops', 'tenting',
           'group'}
FILL_MAP = {'yes': 'solid', 'no': 'none'}  # KiCad 9 boolean fill -> KiCad 7 keyword


def strip_hide_yes(n):
    """(hide yes) -> True, removed from node; (hide no) -> removed."""
    hidden = False
    keep = []
    for c in n:
        if head(c) == 'hide':
            hidden = hidden or (len(c) > 1 and c[1] == 'yes')
            continue
        keep.append(c)
    n[:] = keep
    return hidden


def clean(n, drop):
    if not isinstance(n, list):
        return n
    n[:] = [clean(c, drop) for c in n if head(c) not in drop]
    return n


# ------------------------------------------------------------------- symbols
def convert_symbol(src, name, out, rename=None, pin_types=None, pin_names=None, props=None,
                   show_pins=None):
    lib = parse(open(src, encoding='utf-8').read())
    sym = next(s for s in find(lib, 'symbol') if s[1] == name)
    clean(sym, DROP_SYM)
    new = rename or name
    sym[1] = Str(new)
    pid = 0
    for p in find(sym, 'property'):
        hidden = strip_hide_yes(p)
        eff = find(p, 'effects')
        if hidden and eff:
            eff[0].append('hide')
        # KiCad 7 properties carry an (id N) after the value.
        p.insert(3, ['id', str(pid)])
        pid += 1
    for k, v in (props or {}).items():
        existing = [p for p in find(sym, 'property') if p[1] == k]
        if existing:
            existing[0][2] = Str(v)
        else:
            sym.insert(len(find(sym, 'property')) + 2,
                       ['property', Str(k), Str(v), ['id', str(pid)], ['at', '0', '0', '0'],
                        ['effects', ['font', ['size', '1.27', '1.27']], 'hide']])
            pid += 1
    for unit in find(sym, 'symbol'):
        unit[1] = Str(unit[1].replace(name, new, 1))
        new_pins = []
        for c in list(unit):
            if head(c) != 'pin':
                continue
            if strip_hide_yes(c):
                c.append('hide')
            num = find(c, 'number')[0]
            m = re.fullmatch(r'\[(.+)\]', num[1])
            if m:
                # Stacked pins: KiCad 10 syntax. KiCad 7 uses one pin per number at
                # the same position; extras are passive + hidden so that no hidden
                # power_in pin creates an implicit global net.
                nums = [x.strip() for x in m.group(1).split(',')]
                num[1] = Str(nums[0])
                for extra in nums[1:]:
                    dup = parse(dump(c))
                    dup[1] = 'passive'
                    find(dup, 'number')[0][1] = Str(extra)
                    if 'hide' not in dup:
                        dup.append('hide')
                    new_pins.append(dup)
        unit.extend(new_pins)
        for c in find(unit, 'pin'):
            n = find(c, 'number')[0][1]
            if pin_types and n in pin_types:
                c[1] = pin_types[n]
            if pin_names and n in pin_names:
                find(c, 'name')[0][1] = Str(pin_names[n])
            if show_pins and n in show_pins and 'hide' in c:
                c.remove('hide')
    outlib = ['kicad_symbol_lib', ['version', '20220914'], ['generator', 'kicad_symbol_editor'], sym]
    with open(out, 'w', encoding='utf-8') as f:
        f.write(dump(outlib) + '\n')


# ---------------------------------------------------------------- footprints
def convert_footprint(src, out, name=None, descr=None, model=None):
    fp = parse(open(src, encoding='utf-8').read())
    ref_val = {}
    for p in find(fp, 'property'):
        if p[1] in ('Reference', 'Value'):
            ref_val[p[1]] = p
    clean(fp, DROP_FP)
    if name:
        fp[1] = Str(name)
    for c in fp:
        if head(c) == 'version':
            c[1] = '20221018'
        if head(c) == 'generator':
            c[1] = 'pcbnew'
        if head(c) == 'descr' and descr:
            c[1] = Str(descr)
    # Footprint-level (property "Reference"/"Value") is KiCad 8+; KiCad 7 uses fp_text.
    texts = []
    for kind, key, default_layer in (('reference', 'Reference', 'F.SilkS'), ('value', 'Value', 'F.Fab')):
        if any(head(t) == 'fp_text' and t[1] == kind for t in fp):
            continue
        p = ref_val.get(key)
        at = find(p, 'at')[0] if p else ['at', '0', '0']
        layer = find(p, 'layer')[0] if p else ['layer', Str(default_layer)]
        text = 'REF**' if kind == 'reference' else Str(fp[1])
        texts.append(['fp_text', kind, Str(text), at, layer,
                      ['effects', ['font', ['size', '1', '1'], ['thickness', '0.15']]],
                      ['tstamp', str(uuidlib.uuid4())]])
    insert_at = next(i for i, c in enumerate(fp) if head(c) in ('attr', 'fp_line', 'fp_text', 'pad', 'fp_rect', 'fp_circle', 'fp_arc', 'fp_poly'))
    fp[insert_at:insert_at] = texts
    for c in fp:
        if head(c) in ('fp_line', 'fp_rect', 'fp_circle', 'fp_arc', 'fp_poly', 'fp_text'):
            if not find(c, 'tstamp'):
                c.append(['tstamp', str(uuidlib.uuid4())])
            for e in find(c, 'effects'):
                strip_hide_yes(e)
            if strip_hide_yes(c) and head(c) == 'fp_text':
                c.append('hide')
            for s in find(c, 'stroke'):
                for t in find(s, 'type'):
                    if t[1] == 'default':
                        t[1] = 'solid'
            for fl in find(c, 'fill'):
                fl[1] = FILL_MAP.get(fl[1], fl[1])
        if head(c) == 'pad':
            # KiCad 9: (remove_unused_layers yes|no); KiCad 7: bare flag when true.
            for flag in ('remove_unused_layers', 'keep_end_layers'):
                for f in find(c, flag):
                    c.remove(f)
                    if len(f) > 1 and f[1] == 'yes':
                        c.append(flag)
            c.append(['tstamp', str(uuidlib.uuid4())])
        if head(c) == 'model' and model is not None:
            c[1] = Str(model)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(dump(fp) + '\n')


def kv(items):
    out = {}
    for it in items or []:
        k, v = it.split('=', 1)
        out[k] = v
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('sym')
    s.add_argument('src'); s.add_argument('name'); s.add_argument('out')
    s.add_argument('--rename'); s.add_argument('--pin-type', action='append')
    s.add_argument('--pin-name', action='append'); s.add_argument('--prop', action='append')
    s.add_argument('--show-pin', action='append', help='un-hide this pin number')
    f = sub.add_parser('fp')
    f.add_argument('src'); f.add_argument('out'); f.add_argument('--name'); f.add_argument('--descr')
    f.add_argument('--model', help='replace the (model "...") path')
    a = ap.parse_args()
    if a.cmd == 'sym':
        convert_symbol(a.src, a.name, a.out, a.rename, kv(a.pin_type), kv(a.pin_name), kv(a.prop),
                       set(a.show_pin or []))
    else:
        convert_footprint(a.src, a.out, a.name, a.descr, a.model)


if __name__ == '__main__':
    sys.exit(main())
