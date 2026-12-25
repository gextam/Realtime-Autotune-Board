"""Sanity checks on the exported fabrication files."""
import csv, glob, os, re, sys, collections, zipfile
import circuit
F = sys.argv[1]
ok = True
def check(cond, msg):
    global ok
    print(("ok   " if cond else "FAIL ") + msg)
    ok = ok and cond
# everything is there, and the zip holds the same files as the folder
want = ["gerbers/vt1-" + n for n in ("F_Cu.gtl", "In1_Cu.g1", "In2_Cu.g2", "B_Cu.gbl", "F_Mask.gts", "B_Mask.gbs", "F_Paste.gtp", "B_Paste.gbp",
        "F_Silkscreen.gto", "B_Silkscreen.gbo", "Edge_Cuts.gm1", "PTH.drl", "NPTH.drl", "job.gbrjob", "netlist.d356")]
more = ["gerbers/vt1-PTH-drl_map.pdf", "gerbers/vt1-NPTH-drl_map.pdf"] + ["assembly/VT1_" + n for n in (
        "BOM.csv", "BOM.xlsx", "pick_and_place.csv", "assembly_drawing.pdf", "offboard_parts.csv")] + ["docs/VT1_" + n for n in (
        "board.step", "board_layers.pdf", "schematic.pdf", "board_statistics.txt", "design_rule_check.txt", "electrical_rule_check.txt",
        "top.png", "bottom.png", "angle.png")]
gone = [n for n in want + more if not os.path.isfile(os.path.join(F, n)) or not os.path.getsize(os.path.join(F, n))]
check(not gone, "all %d files written %s" % (len(want + more), gone or ""))
with zipfile.ZipFile(os.path.join(F, "VT1_gerbers.zip")) as z:
    same = sorted(z.namelist()) == sorted(os.path.basename(n) for n in want) and all(
        z.read(os.path.basename(n)) == open(os.path.join(F, n), "rb").read() for n in want)
check(same, "VT1_gerbers.zip holds the same %d layer, drill, job and netlist files" % len(want))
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
# every position against the board file itself (there, y runs downwards from the back edge)
at = {}
for blk in open(os.path.join(F, "..", "kicad", "vt1.kicad_pcb"), encoding="utf-8").read().split("\n\t(footprint ")[1:]:
    m = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", blk)
    at[re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)] = (float(m.group(1)), 100 - float(m.group(2)), float(m.group(3) or 0))
off = [r["Ref"] for r in rows if abs(float(r["PosX"]) - at[r["Ref"]][0]) > 0.001 or abs(float(r["PosY"]) - at[r["Ref"]][1]) > 0.001
       or abs((float(r["Rot"]) - at[r["Ref"]][2] + 180) % 360 - 180) > 0.01]
check(not off, "all %d placements agree with the board file %s" % (len(rows), off[:8] or ""))
bom = list(csv.DictReader(open(os.path.join(F, "assembly", "VT1_BOM.csv"), encoding="utf-8-sig")))
brefs = {x for r in bom for x in r["Designator"].split(",")}
check(brefs == fitted and sum(int(r["Qty"]) for r in bom) == len(fitted), "BOM designators match the placement file (%d parts, %d lines)" % (len(brefs), len(bom)))
print("ALL OK" if ok else "PROBLEMS FOUND")
