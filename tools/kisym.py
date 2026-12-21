"""Read symbols out of KiCad .kicad_sym libraries (handles 'extends')."""
import os, re
from sexpr import parse, find_block, get, getall, Sym

KICAD = os.environ.get("KICAD_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0")
SYMDIR = os.path.join(KICAD, "share", "kicad", "symbols")
FPDIR = os.path.join(KICAD, "share", "kicad", "footprints")
_cache = {}
_text = {}

def _libtext(lib, libdir=None):
    key = (lib, libdir)
    if key not in _text:
        p = os.path.join(libdir or SYMDIR, lib + ".kicad_sym")
        with open(p, encoding="utf-8") as f:
            _text[key] = f.read()
    return _text[key]

def raw_symbol(lib, name, libdir=None):
    """Return parsed s-expr of the top-level symbol 'name' in library 'lib'."""
    key = (lib, name, libdir)
    if key in _cache:
        return _cache[key]
    t = _libtext(lib, libdir)
    m = re.search(r'\n\s*\(symbol "%s"\s' % re.escape(name), t)
    if not m:
        raise KeyError("%s:%s not found" % (lib, name))
    start = t.index('(', m.start())
    end = find_block(t, start)
    obj, _ = parse(t[start:end])
    _cache[key] = obj
    return obj

def flat_symbol(lib, name, libdir=None):
    """Return symbol with 'extends' resolved: parent's units/graphics, child's properties."""
    s = raw_symbol(lib, name, libdir)
    ext = get(s, 'extends')
    if not ext:
        return s
    parent = flat_symbol(lib, ext[1], libdir)
    out = [Sym('symbol'), name]
    props = {p[1]: p for p in getall(parent, 'property')}
    for p in getall(s, 'property'):
        props[p[1]] = p
    for x in parent[2:]:
        if isinstance(x, list) and x[0] in ('property', 'symbol'):
            continue
        out.append(x)
    out.extend(props.values())
    for sub in getall(parent, 'symbol'):
        new = list(sub)
        new[1] = name + sub[1][len(parent[1]):]
        out.append(new)
    return out

def pins(sym):
    """List of dicts: number, name, etype, unit, x, y, angle, length, hidden."""
    res = []
    for sub in getall(sym, 'symbol'):
        m = re.match(r'.*_(\d+)_(\d+)$', sub[1])
        unit = int(m.group(1)) if m else 0
        style = int(m.group(2)) if m else 1
        if style > 1:
            continue
        for p in getall(sub, 'pin'):
            at = get(p, 'at')
            hidden = any(x == 'hide' for x in p) or (get(p, 'hide') is not None and get(p, 'hide')[1] == 'yes')
            res.append(dict(number=str(get(p, 'number')[1]), name=str(get(p, 'name')[1]),
                            etype=str(p[1]), unit=unit,
                            x=float(at[1]), y=float(at[2]), angle=float(at[3]) if len(at) > 3 else 0.0,
                            length=float(get(p, 'length')[1]), hidden=hidden))
    return res

def prop(sym, key):
    for p in getall(sym, 'property'):
        if p[1] == key:
            return p[2]
    return None

if __name__ == "__main__":
    import sys
    for arg in sys.argv[1:]:
        lib, name = arg.split(":")
        s = flat_symbol(lib, name)
        ps = pins(s)
        print("== %s  fp=%s  filters=%s  units=%s" % (arg, prop(s, "Footprint"), prop(s, "ki_fp_filters"), sorted({p['unit'] for p in ps})))
        def k(p):
            try: return (0, int(p['number']))
            except ValueError: return (1, p['number'])
        print("  " + "  ".join("%s=%s%s" % (p['number'], p['name'], ('/u%d' % p['unit']) if p['unit'] > 1 else '') for p in sorted(ps, key=k)))
