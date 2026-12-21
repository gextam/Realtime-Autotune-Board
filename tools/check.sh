#!/bin/sh
# usage: check.sh "<stages>" [drc kinds to show...]   stages e.g. "merge polish finish"
T="$(cd "$(dirname "$0")" && pwd)"; B="$T/../build/pcb"
KP="${KICAD_DIR:-$(cygpath -u "$LOCALAPPDATA")/Programs/KiCad/10.0}/bin"   # KiCad 10 folder; set KICAD_DIR if yours is elsewhere
STAGES="$1"; shift
cd "$T" || exit 1
python projfix.py ../build/pcb >/dev/null
for s in $STAGES; do
  [ "$s" = "merge" ] && rm -f "$B/vt1_polished.kicad_pcb"
  timeout 400 "$KP/python.exe" pcb.py $s ../build/pcb 2>&1 | grep -v "memory leak" | tail -12
done
python projfix.py ../build/pcb >/dev/null
cd "$B" && timeout 250 "$KP/kicad-cli.exe" pcb drc --severity-all --format report -o drc.rpt vt1_routed.kicad_pcb 2>&1 | tail -3
python "$T/drcsum.py" drc.rpt "$@"
