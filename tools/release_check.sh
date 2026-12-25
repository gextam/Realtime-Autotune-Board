#!/bin/sh
# schematic -> checks -> linked board -> DRC with schematic parity and library comparison
KP="${KICAD_DIR:-$(cygpath -u "$LOCALAPPDATA")/Programs/KiCad/10.0}/bin"   # KiCad 10 folder; set KICAD_DIR if yours is elsewhere
T="$(cd "$(dirname "$0")" && pwd)"; B="$T/../build"
cd "$T"
sh schrun.sh 2>&1 | grep -v "FutureWarning\|warnings.warn\|^sheet" || exit 1
python projfix.py ../build/pcb >/dev/null
timeout 200 "$KP/python.exe" link.py ../build/pcb/vt1_routed.kicad_pcb ../kicad ../build/vt1.net > "$B/link.log" 2>&1 ||
  { tail -5 "$B/link.log"; echo "STOPPED: the finished board was not written"; exit 1; }
grep -v "memory leak" "$B/link.log" | tail -2
# check a copy that has library tables, so the library comparisons run too
mkdir -p "$B/libchk" && rm -f "$B/libchk/"* && cp ../kicad/* "$B/libchk/" && cp "$B/erc/fp-lib-table" "$B/erc/sym-lib-table" "$B/libchk/"
cd "$B/libchk" || exit 1
timeout 300 "$KP/kicad-cli.exe" pcb drc --schematic-parity --severity-all --format report -o "$B/drc_final.rpt" vt1.kicad_pcb 2>&1 | tail -4
timeout 200 "$KP/kicad-cli.exe" sch erc --severity-all --format report -o "$B/erc_final.rpt" vt1.kicad_sch 2>&1 | tail -2
cd "$T"
python drcsum.py "$B/drc_final.rpt" | tail -3
sed -n '/Footprint errors/,$p' "$B/drc_final.rpt" | grep "^\[" | sed 's/[A-Z]*[0-9][0-9]*/#/g' | sort | uniq -c | head
