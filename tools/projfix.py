"""Project-level DRC settings that live outside the board file."""
import json, sys, os
out = sys.argv[1]
import shutil
for extra in ("vt1_routed", "vt1_polished"):
    shutil.copyfile(os.path.join(out, "vt1.kicad_pro"), os.path.join(out, extra + ".kicad_pro"))
for name in ("vt1", "vt1_routed", "vt1_polished"):
    p = os.path.join(out, name + ".kicad_pro")
    if not os.path.exists(p):
        continue
    j = json.load(open(p, encoding="utf-8"))
    sev = j.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rule_severities", {})
    for k in ("lib_footprint_issues", "lib_footprint_mismatch"):
        sev[k] = "ignore"
    json.dump(j, open(p, "w", encoding="utf-8"), indent=2)
    open(os.path.join(out, name + ".kicad_dru"), "w", encoding="utf-8").write(
        '(version 1)\n(rule "usb-c shell pegs"\n  (condition "A.memberOfFootprint(\'J6\') && B.memberOfFootprint(\'J6\')")\n  (constraint hole_clearance (min 0.15mm)))\n')
print("ok")
