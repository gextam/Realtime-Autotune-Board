"""Sanity checks on the exported fabrication files."""
import csv, glob, os, re, sys, collections
import circuit
F = sys.argv[1]
ok = True
def check(cond, msg):
    global ok
    print(("ok   " if cond else "FAIL ") + msg)
    ok = ok and cond
# Gerber extents (format 4.6, mm)
for f in sorted(glob.glob(os.path.join(F, "gerbers", "vt1-*.g*"))):
    if f.endswith(".gbrjob"):
        continue
    t = open(f).read()
    fs = re.search(r"%FSLAX(\d)(\d)Y", t)
    div = 10.0 ** int(fs.group(2))
    xs = [int(m) / div for m in re.findall(r"X(-?\d+)", t)]
    ys = [int(m) / div for m in re.findall(r"Y(-?\d+)", t)]
    if not xs:
        print("     %-22s empty layer" % os.path.basename(f)); continue
    ext = (min(xs), min(ys), max(xs), max(ys))
    check(ext[0] >= -2.5 and ext[1] >= -2.5 and ext[2] <= 152.5 and ext[3] <= 102.5 and "%MOMM*%" in t,
          "%-22s x %.2f..%.2f  y %.2f..%.2f mm" % (os.path.basename(f), ext[0], ext[2], ext[1], ext[3]))
t = open(os.path.join(F, "gerbers", "vt1-Edge_Cuts.gm1")).read()
xs = [int(m) / 1e6 for m in re.findall(r"X(-?\d+)", t)]; ys = [int(m) / 1e6 for m in re.findall(r"Y(-?\d+)", t)]
check(abs(min(xs)) < 0.2 and abs(max(xs) - 150) < 0.2 and abs(min(ys)) < 0.2 and abs(max(ys) - 100) < 0.2,
      "outline is 150 x 100 mm with the origin at the lower-left corner (%.2f..%.2f, %.2f..%.2f)" % (min(xs), max(xs), min(ys), max(ys)))
# drill files
tot = collections.Counter()
for kind in ("PTH", "NPTH"):
    t = open(os.path.join(F, "gerbers", "vt1-%s.drl" % kind)).read()
    tools = {m.group(1): float(m.group(2)) for m in re.finditer(r"^(T\d+)C([\d.]+)", t, re.M)}
    cur = None
    for line in t.splitlines():
        if re.match(r"^T\d+$", line): cur = line
        elif line.startswith("X") and cur: tot[(kind, tools[cur])] += 1
    sizes = sorted({v for (k, v) in tot if k == kind})
    print("     %s: %d hits, sizes %s mm" % (kind, sum(n for (k, v), n in tot.items() if k == kind), sizes))
check(min(v for (k, v) in tot) >= 0.2, "smallest drill is %.2f mm" % min(v for (k, v) in tot))
# placement file against the database
d = circuit.build()
fitted = {p.ref for p in d.parts.values() if not p.dnp}
rows = list(csv.DictReader(open(os.path.join(F, "assembly", "VT1_pick_and_place.csv"), encoding="utf-8")))
refs = {r["Ref"] for r in rows}
check(refs == fitted, "placement file lists exactly the %d fitted parts (missing %s, extra %s)" % (len(fitted), sorted(fitted - refs)[:5], sorted(refs - fitted)[:5]))
px = [float(r["PosX"]) for r in rows]; py = [float(r["PosY"]) for r in rows]
check(min(px) >= 0 and max(px) <= 150 and min(py) >= 0 and max(py) <= 100, "placements inside the board: x %.1f..%.1f  y %.1f..%.1f" % (min(px), max(px), min(py), max(py)))
check({r["Side"] for r in rows} == {"top"}, "all parts on the top side")
bom = list(csv.DictReader(open(os.path.join(F, "assembly", "VT1_BOM.csv"), encoding="utf-8-sig")))
brefs = {x for r in bom for x in r["Designator"].split(",")}
check(brefs == fitted and sum(int(r["Qty"]) for r in bom) == len(fitted), "BOM designators match the placement file (%d parts, %d lines)" % (len(brefs), len(bom)))
print("ALL OK" if ok else "PROBLEMS FOUND")
