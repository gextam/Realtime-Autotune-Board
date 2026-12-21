"""Compare the netlist exported from the generated schematic with the design database."""
import sys, re, collections
import circuit
from kisym import pins as sym_pins
from sch import libsym
from sexpr import parse, get, getall

d = circuit.build()
d.check()
t = open(sys.argv[1], encoding="utf-8").read()
tree, _ = parse(t)
sch = {}
for net in getall(get(tree, "nets"), "net"):
    name = get(net, "name")[1]
    for node in getall(net, "node"):
        sch[(get(node, "ref")[1], str(get(node, "pin")[1]))] = name
db = {}
for p in d.parts.values():
    sympins = {x["number"] for x in sym_pins(libsym(p.sym))}
    for num, net in p.nets.items():
        if num in sympins:
            db[(p.ref, num)] = net
bad = 0
for k, net in sorted(db.items()):
    s = sch.get(k)
    if net is None:
        ok = s is None or s.startswith("unconnected-")
    else:
        ok = (s == net) or (s == "/" + net)
    if not ok:
        bad += 1
        if bad <= 25:
            print("MISMATCH %s.%s  database=%s  schematic=%s" % (k[0], k[1], net, s))
extra = [k for k in sch if k not in db and not k[0].startswith("#")]
comps = {get(c, "ref")[1] for c in getall(get(tree, "components"), "comp")}
print("database pins %d, schematic pins %d, mismatches %d, pins only in schematic %d" % (len(db), len(sch), bad, len(extra)))
print("parts: database %d, schematic %d, missing %s, extra %s" % (len(d.parts), len(comps), sorted(set(d.parts) - comps)[:10], sorted(comps - set(d.parts))[:10]))
sys.exit(1 if bad or extra or set(d.parts) != comps else 0)
