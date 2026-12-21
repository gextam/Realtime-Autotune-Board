#!/bin/sh
# generate the schematic, convert it to the current file format, then check it three ways
KP="${KICAD_DIR:-$(cygpath -u "$LOCALAPPDATA")/Programs/KiCad/10.0}"   # set KICAD_DIR if KiCad 10 is elsewhere
KC="$KP/bin/kicad-cli.exe"
cd "$(dirname "$0")"
python sch.py ../kicad || exit 1
( cd ../kicad && for f in vt1 power preamp adc dac mcu mech; do timeout 100 "$KC" sch upgrade $f.kicad_sch >/dev/null 2>&1 || echo "upgrade failed $f"; done )
rm -rf ../build/erc && mkdir -p ../build/erc && cp ../kicad/*.kicad_sch ../kicad/vtp.kicad_sym ../build/erc/
cp ../build/pcb/vt1_routed.kicad_pro ../build/erc/vt1.kicad_pro   # kicad-cli only reads library tables when a project file is present
python - "$KP" <<'PY'
import sys, re, glob, os
kp = sys.argv[1].replace("/c/", "C:/")
syms, fps = set(), set()
for f in glob.glob("../build/erc/*.kicad_sch"):
    t = open(f, encoding="utf-8").read()
    syms |= {m.split(":")[0] for m in re.findall(r'\(lib_id "([^"]+)"', t)}
    fps |= {m.split(":")[0] for m in re.findall(r'\(property "Footprint" "([^":]+):', t)}
with open("../build/erc/sym-lib-table", "w") as f:
    f.write("(sym_lib_table\n  (version 7)\n")
    for s in sorted(syms):
        uri = "${KIPRJMOD}/vtp.kicad_sym" if s == "vtp" else "%s/share/kicad/symbols/%s.kicad_sym" % (kp, s)
        f.write('  (lib (name "%s")(type "KiCad")(uri "%s")(options "")(descr ""))\n' % (s, uri))
    f.write(")\n")
with open("../build/erc/fp-lib-table", "w") as f:
    f.write("(fp_lib_table\n  (version 7)\n")
    for s in sorted(fps):
        f.write('  (lib (name "%s")(type "KiCad")(uri "%s/share/kicad/footprints/%s.pretty")(options "")(descr ""))\n' % (s, kp, s))
    f.write(")\n")
PY
( cd ../build/erc && timeout 150 "$KC" sch export netlist --format kicadsexpr -o ../vt1.net vt1.kicad_sch 2>&1 | tail -1
  timeout 150 "$KC" sch erc --severity-all --format report -o ../erc.rpt vt1.kicad_sch 2>&1 | tail -2 )
python schcheck.py ../build/vt1.net
python - <<'PY'
import re, collections
t = open("../build/erc.rpt", encoding="utf-8").read()
seen = collections.Counter()
for m in re.finditer(r"^\[(\w+)\]: (.*)\n((?:    .*\n)+)", t, re.M):
    k = m.group(1); seen[k] += 1
    if seen[k] <= 6: print(k, "|", m.group(2), "|", " ".join(x.strip() for x in m.group(3).splitlines())[:260])
print("ERC kinds:", dict(seen))
PY
( cd ../kicad && timeout 150 "$KC" sch export pdf -o ../build/vt1_sch.pdf vt1.kicad_sch 2>&1 | tail -1 )
