import sys, collections
sys.path.insert(0, ".")
import circuit
from kisym import flat_symbol, pins, getall, get
d = circuit.build()
seen = {}
for p in d.parts.values():
    seen.setdefault(p.sym, []).append(p.ref)
for sym, refs in seen.items():
    lib, name = sym.split(":")
    if lib == "vtp":
        print(sym, "CUSTOM", refs[:3]); continue
    s = flat_symbol(lib, name)
    ps = pins(s)
    units = sorted({q["unit"] for q in ps})
    xs = [q["x"] for q in ps]; ys = [q["y"] for q in ps]
    pos = collections.Counter((q["x"], q["y"]) for q in ps)
    st = sum(1 for v in pos.values() if v > 1)
    hid = sum(1 for q in ps if q["hidden"])
    et = collections.Counter(q["etype"] for q in ps)
    subs = [x[1] for x in getall(s, "symbol")]
    print("%-45s n=%3d units=%s x[%g..%g] y[%g..%g] stacked=%d hidden=%d %s subs=%s refs=%d" % (sym, len(ps), units, min(xs), max(xs), min(ys), max(ys), st, hid, dict(et), subs if len(subs) > 2 else len(subs), len(refs)))
