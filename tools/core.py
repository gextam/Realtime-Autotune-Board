"""Design database: parts, pins, nets. Single source of truth for schematic, PCB and BOM."""
import os, re, collections
from kisym import flat_symbol, pins as sym_pins, FPDIR

# ---------------------------------------------------------------- custom symbols
# name -> list of (number, name, etype, side)   side: L/R/T/B
CUSTOM = {}


def custom(name, pinlist, ref="U", fp=""):
    CUSTOM[name] = dict(pins=pinlist, ref=ref, fp=fp)


_fp_cache = {}


def fp_pads(fp):
    """Set of non-empty pad names of a library footprint 'Lib:Name'."""
    if fp not in _fp_cache:
        lib, name = fp.split(":")
        path = os.path.join(FPDIR, lib + ".pretty", name + ".kicad_mod")
        with open(path, encoding="utf-8") as f:
            t = f.read()
        _fp_cache[fp] = set(m for m in re.findall(r'\(pad "([^"]*)"', t) if m != "")
    return _fp_cache[fp]


class Part:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Design:
    def __init__(self):
        self.parts = collections.OrderedDict()
        self.counters = collections.Counter()
        self.errors = []
        self.warnings = []
        self.sheet = "misc"

    # -- symbol pin lookup
    def sympins(self, sym):
        lib, name = sym.split(":")
        if lib == "vtp":
            return [dict(number=str(n), name=nm, etype=et, unit=1) for n, nm, et, side in CUSTOM[name]["pins"]]
        return sym_pins(flat_symbol(lib, name))

    def autoref(self, prefix):
        self.counters[prefix] += 1
        return "%s%d" % (prefix, self.counters[prefix])

    def part(self, ref, value, sym, fp, conn, nc=(), mpn="", mfr="", desc="", near=None,
             pos=None, rot=0, side="F", dnp=False, extra=None, tht=False, noplace=False):
        if ref.endswith("?"):
            ref = self.autoref(ref[:-1])
        if ref in self.parts:
            self.errors.append("duplicate ref " + ref)
        pl = self.sympins(sym)
        numbers = {p["number"] for p in pl}
        byname = collections.defaultdict(list)
        for p in pl:
            byname[p["name"]].append(p["number"])
        nets = {}

        def assign(num, net, key):
            if num in nets and nets[num] != net:
                self.errors.append("%s pin %s assigned twice (%s / %s)" % (ref, num, nets[num], net))
            nets[num] = net

        for key, net in conn.items():
            key = str(key)
            if key in numbers:
                assign(key, net, key)
            elif key in byname:
                for n in byname[key]:
                    assign(n, net, key)
            else:
                self.errors.append("%s: no pin '%s' in %s" % (ref, key, sym))
        for key in nc:
            key = str(key)
            if key in numbers:
                assign(key, None, key)
            elif key in byname:
                for n in byname[key]:
                    assign(n, None, key)
            else:
                self.errors.append("%s: no pin '%s' (nc) in %s" % (ref, key, sym))
        for p in pl:
            if p["number"] not in nets:
                self.errors.append("%s: pin %s (%s) not connected and not marked NC" % (ref, p["number"], p["name"]))
        # footprint check
        if fp:
            pads = fp_pads(fp)
            for n in nets:
                if n not in pads:
                    self.errors.append("%s: symbol pin %s has no pad in %s" % (ref, n, fp))
            for pd in sorted(pads - set(nets)):
                if extra and pd in extra:
                    nets[pd] = extra[pd]
                else:
                    self.warnings.append("%s: pad %s of %s has no symbol pin (left unconnected)" % (ref, pd, fp))
        p = Part(ref=ref, value=value, sym=sym, fp=fp, nets=nets, mpn=mpn, mfr=mfr, desc=desc,
                 sheet=self.sheet, near=near, pos=pos, rot=rot, side=side, dnp=dnp, tht=tht,
                 noplace=noplace, pinnames={q["number"]: q["name"] for q in pl})
        self.parts[ref] = p
        return ref

    # -- net view
    def netmap(self):
        nm = collections.defaultdict(list)
        for p in self.parts.values():
            for num, net in p.nets.items():
                if net is not None:
                    nm[net].append((p.ref, num))
        return nm

    def check(self):
        nm = self.netmap()
        for net, pl in sorted(nm.items()):
            if len(pl) < 2:
                self.errors.append("net %s has a single pin: %s" % (net, pl))
        return nm
