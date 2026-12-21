"""Write the parts list from fab/assembly into README.md, between the PARTS:START and PARTS:END marks.
python tools/readme_parts.py"""
import csv
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def rows(name):
    with open(os.path.join(ROOT, "fab", "assembly", name), encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def cell(text):
    return text.replace("|", "\\|").replace("\n", " ").strip()


bom = rows("VT1_BOM.csv")[1:]
off = rows("VT1_offboard_parts.csv")[1:]
out = ["**On the board: %d lines, %d parts**, all fitted by the assembly house.\n" % (len(bom), sum(int(r[2]) for r in bom)),
       "| # | Reference | Qty | Maker and part number | Description | Package | Substitute? |",
       "|--:|---|--:|---|---|---|---|"]
short = {"Equivalent of the same value, tolerance, rating, dielectric and size is acceptable": "Equivalent OK",
         "Substitute only with the same ratings and footprint": "Same ratings and footprint",
         "No substitution without approval": "No",
         "No substitution without approval. Supply polarity: centre pin negative": "No. Centre pin negative"}
for r in bom:
    out.append("| %s | %s | %s | %s<br>`%s` | %s | %s<br>%s | %s |" % (
        r[0], cell(r[1].replace(",", ", ")), r[2], cell(r[3]), cell(r[4]), cell(r[5]), cell(r[6]),
        {"Thru-Hole": "through-hole", "SMD": "surface-mount"}.get(r[7], cell(r[7])), short.get(r[8], cell(r[8]))))
out += ["", "**Bought separately: %d items**, not fitted by the assembly house.\n" % len(off),
        "| Item | Qty | Notes |", "|---|--:|---|"]
for r in off:
    out.append("| %s | %s | %s |" % (cell(r[0]), r[1], cell(r[2])))

path = os.path.join(ROOT, "README.md")
text = open(path, encoding="utf-8").read()
new, n = re.subn(r"(<!-- PARTS:START -->\n).*?(<!-- PARTS:END -->)", lambda m: m.group(1) + "\n".join(out) + "\n" + m.group(2),
                 text, flags=re.S)
if n != 1:
    raise SystemExit("README.md needs one PARTS:START ... PARTS:END block")
open(path, "w", encoding="utf-8", newline="\n").write(new)
print("%d board lines, %d off-board items written" % (len(bom), len(off)))
