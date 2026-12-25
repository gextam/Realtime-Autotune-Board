"""Tie the routed board to the generated schematic and write the finished KiCad project.

    <KiCad python> link.py ../build/pcb/vt1_routed.kicad_pcb ../kicad ../build/vt1.net
"""
import os, sys, json, shutil
import pcbnew
from sexpr import parse, get, getall
import circuit
from sch import uid, SHEETS, DATE, REV
from pcb import under_display, world_box

src, out = sys.argv[1], sys.argv[2]
d = circuit.build()
titles = dict(SHEETS)
b = pcbnew.LoadBoard(src)
# pins the schematic marks "not connected" get KiCad's own single-pad net names, so board and schematic agree
tree, _ = parse(open(sys.argv[3], encoding="utf-8").read())
nc = {}
for net in getall(get(tree, "nets"), "net"):
    name = get(net, "name")[1]
    if name.startswith("unconnected-"):
        for node in getall(net, "node"):
            nc[(get(node, "ref")[1], str(get(node, "pin")[1]))] = name
n = m = 0
for f in b.GetFootprints():
    ref = f.GetReference()
    p = d.parts.get(ref)
    if p is None:                      # fiducials exist on the board only
        f.SetAttributes(f.GetAttributes() | pcbnew.FP_BOARD_ONLY)
        continue
    f.SetPath(pcbnew.KIID_PATH("/%s/%s" % (uid("sheet", p.sheet), uid("sym", ref, 1))))
    f.SetSheetname("/%s/" % titles[p.sheet])
    f.SetSheetfile(p.sheet + ".kicad_sch")
    n += 1
    f.SetValue(p.value)                       # keep the purchasing fields in step with the database
    for key, val in (("Description", p.desc), ("MPN", p.mpn), ("Manufacturer", p.mfr)):
        if val:
            f.SetField(key, val)
    for pad in f.Pads():
        name = nc.get((ref, pad.GetNumber()))
        if name and pad.GetNetCode() == 0:
            ni = b.FindNet(name)
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(b, name)
                b.Add(ni)
            pad.SetNet(ni)
            m += 1
boxes = []
for f in b.GetFootprints():
    if f.GetReference() in d.parts:
        fp, at = d.parts[f.GetReference()].fp, f.GetPosition()
        boxes.append((f.GetReference(), fp, world_box(fp, pcbnew.ToMM(at.x), pcbnew.ToMM(at.y), f.GetOrientationDegrees())))
hidden = under_display(boxes)
if hidden:
    print("NOT WRITTEN, these stand under the display:", ", ".join(hidden), flush=True)
    os._exit(1)
ds = b.GetDesignSettings()
ds.SetAuxOrigin(pcbnew.VECTOR2I(pcbnew.FromMM(0), pcbnew.FromMM(100)))      # lower-left board corner
tb = b.GetTitleBlock()
tb.SetTitle("VT-1 vocal pitch corrector pedal")
tb.SetRevision(REV)
tb.SetDate(DATE)
tb.SetComment(0, "4 layers, 1.6 mm, 150 x 100 mm")
os.makedirs(out, exist_ok=True)
dst = os.path.join(out, "vt1.kicad_pcb")
pcbnew.SaveBoard(dst, b)
base = os.path.splitext(src)[0]
pro = json.load(open(base + ".kicad_pro", encoding="utf-8"))
pro["meta"]["filename"] = "vt1.kicad_pro"
# the library comparison was switched off while building (no library tables on the build machine); the finished
# project uses KiCad's normal setting again
for k in ("lib_footprint_issues", "lib_footprint_mismatch"):
    pro["board"]["design_settings"]["rule_severities"][k] = "warning"
json.dump(pro, open(os.path.join(out, "vt1.kicad_pro"), "w", encoding="utf-8"), indent=2)
shutil.copyfile(base + ".kicad_dru", os.path.join(out, "vt1.kicad_dru"))
print("linked %d footprints, named %d unconnected pads, wrote %s" % (n, m, dst), flush=True)
sys.stdout.flush()
os._exit(0)
