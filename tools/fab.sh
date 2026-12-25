#!/bin/sh
# Export everything a board house needs from the finished KiCad project into ../fab
KC="${KICAD_DIR:-$(cygpath -u "$LOCALAPPDATA")/Programs/KiCad/10.0}/bin/kicad-cli.exe"   # set KICAD_DIR if KiCad 10 is elsewhere
T="$(cd "$(dirname "$0")" && pwd)"; F="$T/../fab"; P="$T/../kicad/vt1.kicad_pcb"
run() { timeout 400 "$KC" "$@" 2>&1 | grep -v "^$" | tail -2; }
rm -rf "$F/gerbers" "$F/assembly" "$F/docs" "$F/VT1_gerbers.zip"; mkdir -p "$F/gerbers" "$F/assembly" "$F/docs"    # nothing old may survive
cd "$T"
python bom.py "$F/assembly"
# the exports do not depend on each other: first the quick ones together, then the 3D ones together
run pcb export gerbers -o "$F/gerbers/" -l "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" \
    --subtract-soldermask --use-drill-file-origin "$P" &
run pcb export drill -o "$F/gerbers/" --format excellon --drill-origin plot -u mm --excellon-zeros-format decimal \
    --excellon-separate-th --generate-map --map-format pdf "$P" &
run pcb export ipcd356 -o "$F/gerbers/vt1-netlist.d356" "$P" &
run pcb export pos -o "$F/assembly/VT1_pick_and_place.csv" --format csv --units mm --side both --use-drill-file-origin --exclude-dnp "$P" &
run pcb export pdf -o "$F/assembly/VT1_assembly_drawing.pdf" -l "F.Fab,F.Silkscreen,F.Courtyard" --cl "Edge.Cuts" --mode-multipage --black-and-white "$P" &
run pcb export pdf -o "$F/docs/VT1_board_layers.pdf" -l "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Silkscreen,F.Mask" --cl "Edge.Cuts" --mode-multipage "$P" &
run pcb export stats -o "$F/docs/VT1_board_statistics.txt" "$P" &
( cd "$T/../kicad" && run sch export pdf -o "$F/docs/VT1_schematic.pdf" vt1.kicad_sch ) &
wait
run pcb export step -o "$F/docs/VT1_board.step" --drill-origin --subst-models -f "$P" &
run pcb render -o "$F/docs/VT1_top.png" --side top -w 2400 -h 1700 --quality high --background opaque "$P" &
run pcb render -o "$F/docs/VT1_bottom.png" --side bottom -w 2400 -h 1700 --quality high --background opaque "$P" &
run pcb render -o "$F/docs/VT1_angle.png" --side top --rotate "-50,0,25" --perspective -w 2400 -h 1500 --quality high --background opaque "$P" &
wait
python - "$F" <<'PY'
# the zip to upload: layers, drill files, job file and test netlist, without the drill maps
import glob, os, sys, zipfile
with zipfile.ZipFile(os.path.join(sys.argv[1], "VT1_gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(glob.glob(os.path.join(sys.argv[1], "gerbers", "vt1-*"))):
        if not f.endswith(".pdf"):
            z.write(f, os.path.basename(f))
PY
cp "$T/../build/drc_final.rpt" "$F/docs/VT1_design_rule_check.txt"; cp "$T/../build/erc_final.rpt" "$F/docs/VT1_electrical_rule_check.txt"
python fabcheck.py "$F"
