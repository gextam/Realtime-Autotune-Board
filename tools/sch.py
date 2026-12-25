"""Generate the KiCad schematic from the design database (circuit.py).

Style: one hierarchical sheet per functional block; every part is drawn next to the IC it supports and every pin is
tied to a named net label (global), so the netlist is explicit and can be compared 1:1 with the database.

    python sch.py <output dir>
"""
import os, sys, math, uuid, collections
import circuit
from core import CUSTOM
from kisym import flat_symbol, pins as sym_pins, getall, get
from sexpr import Sym, dump, q

PROJECT = "vt1"
NS = uuid.UUID("7d0c5f0e-6f1a-4b56-9a3e-5c1d2e3f4a5b")
G = 2.54
STUB = 2.54
ROW = 8.89
SHEETS = [("power", "Power supplies"), ("preamp", "Microphone input and preamplifier"), ("adc", "A/D converter and audio clock"),
          ("dac", "D/A converter and balanced output"), ("mcu", "Processor, controls, USB"), ("mech", "Test points and mounting")]
PAPERS = [("A3", 420, 297), ("A2", 594, 420), ("A1", 841, 594), ("A0", 1189, 841)]
DATE = "2026-12-25"
REV = "B"        # B: ON lamp moved out from under the display


def uid(*k):
    return str(uuid.uuid5(NS, "/".join(str(x) for x in k)))


def n(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def snap(v, g=G):
    return math.ceil(v / g - 1e-9) * g


def tr(px, py, rot):
    return {0: (px, -py), 90: (-py, -px), 180: (-px, py), 270: (py, px)}[rot]


# ---------------------------------------------------------------- library symbols
def S(*a):
    return [Sym(a[0])] + list(a[1:])


def _font(size=1.27, hide=False):
    e = S("effects", S("font", S("size", size, size)))
    if hide:
        e.append(S("hide", Sym("yes")))
    return e


def custom_symbol(name):
    """Box symbol for a part that has no KiCad library symbol; pins listed down the left and right sides."""
    pl = CUSTOM[name]["pins"]
    left = [p for p in pl if p[3] == "L"]
    right = [p for p in pl if p[3] == "R"]
    rows = max(len(left), len(right))
    top = snap(rows / 2.0) * 1.0
    wl = max(len(p[1]) for p in left) if left else 0
    wr = max(len(p[1]) for p in right) if right else 0
    half = snap((wl + wr) * 1.27 / 2 + 3.5)
    body = S("symbol", name + "_0_1", S("rectangle", S("start", -half, top + G), S("end", half, top - rows * G),
                                         S("stroke", S("width", 0.254), S("type", Sym("default"))), S("fill", S("type", Sym("background")))))
    pins = S("symbol", name + "_1_1")
    for side, lst in (("L", left), ("R", right)):
        for i, (num, pname, et, _) in enumerate(lst):
            x = -half - G if side == "L" else half + G
            pins.append(S("pin", Sym(et), Sym("line"), S("at", x, top - i * G, 0 if side == "L" else 180), S("length", G),
                          S("name", pname, _font()), S("number", str(num), _font())))
    sym = S("symbol", name, S("exclude_from_sim", Sym("no")), S("in_bom", Sym("yes")), S("on_board", Sym("yes")),
            S("property", "Reference", "U", S("at", -half, top + G + 1.27, 0), _font()),
            S("property", "Value", name, S("at", 0, top + G + 1.27, 0), _font()),
            S("property", "Footprint", "", S("at", 0, 0, 0), _font(hide=True)),
            S("property", "Datasheet", "", S("at", 0, 0, 0), _font(hide=True)),
            S("property", "Description", "", S("at", 0, 0, 0), _font(hide=True)),
            body, pins)
    return sym


_symcache = {}


def libsym(sym):
    """Parsed library symbol (derived symbols flattened), named for embedding as 'Lib:Name'."""
    if sym not in _symcache:
        lib, name = sym.split(":")
        s = custom_symbol(name) if lib == "vtp" else flat_symbol(lib, name)
        _symcache[sym] = s
    return _symcache[sym]


def units_of(sym):
    us = sorted({p["unit"] for p in sym_pins(libsym(sym))} - {0})
    return us or [1]


def _pts(e, out):
    for x in e:
        if isinstance(x, list) and x:
            if x[0] in ("start", "end", "mid", "xy", "at", "center") and len(x) >= 3:
                try:
                    out.append((float(x[1]), float(x[2])))
                except (TypeError, ValueError):
                    pass
            elif x[0] not in ("property", "name", "number", "effects"):
                _pts(x, out)


def geom(sym, unit):
    """Pins and body box of one unit: pins as dicts (lib coordinates), box as (x0, y0, x1, y1) in lib coordinates."""
    s = libsym(sym)
    pts = []
    for sub in getall(s, "symbol"):
        u = int(sub[1].rsplit("_", 2)[1])
        if u in (0, unit):
            for e in sub[2:]:
                if isinstance(e, list) and e and e[0] == "pin":
                    at = get(e, "at")
                    ln = float(get(e, "length")[1])
                    a = math.radians(float(at[3]))
                    pts.append((float(at[1]) + ln * math.cos(a), float(at[2]) + ln * math.sin(a)))
                elif isinstance(e, list) and e and e[0] == "circle":
                    c = get(e, "center")
                    r = float(get(e, "radius")[1])
                    pts += [(float(c[1]) - r, float(c[2]) - r), (float(c[1]) + r, float(c[2]) + r)]
                else:
                    _pts([e], pts)
    pl = [p for p in sym_pins(s) if p["unit"] in (0, unit)]
    if not pts:
        pts = [(p["x"], p["y"]) for p in pl] or [(0, 0)]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return pl, (min(xs), min(ys), max(xs), max(ys))


def lablen(net):
    if net is None:
        return 1.0
    if net == "GND":
        return 2.6
    return len(net) * 1.02 + 3.0


def textw(s, size=1.27):
    return len(s) * size * 0.86


# ---------------------------------------------------------------- one schematic page
class Page:
    def __init__(self, name, title, root_uuid):
        self.name, self.title = name, title
        self.uuid = uid("sheet", name)
        self.path = "/%s/%s" % (root_uuid, self.uuid)
        self.items = []
        self.libs = collections.OrderedDict()
        self.k = 0

    def _u(self, kind):
        self.k += 1
        return uid(self.name, kind, self.k)

    def wire(self, x1, y1, x2, y2):
        self.items.append('(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))'
                          % (n(x1), n(y1), n(x2), n(y2), self._u("w")))

    def label(self, net, x, y, d):
        ang, just = {(-1, 0): (180, "right"), (1, 0): (0, "left"), (0, 1): (270, "right"), (0, -1): (90, "left")}[d]
        self.items.append('(global_label %s (shape passive) (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s)) (uuid "%s"))'
                          % (q(net), n(x), n(y), ang, just, self._u("l")))

    def noconn(self, x, y):
        self.items.append('(no_connect (at %s %s) (uuid "%s"))' % (n(x), n(y), self._u("nc")))

    def text(self, s, x, y, size=1.27, bold=False, italic=False):
        f = "(size %s %s)" % (n(size), n(size)) + (" (bold yes)" if bold else "") + (" (italic yes)" if italic else "")
        self.items.append('(text %s (exclude_from_sim no) (at %s %s 0) (effects (font %s) (justify left bottom)) (uuid "%s"))'
                          % (q(s), n(x), n(y), f, self._u("t")))

    def box(self, x0, y0, x1, y1):
        self.items.append('(rectangle (start %s %s) (end %s %s) (stroke (width 0.15) (type dash)) (fill (type none)) (uuid "%s"))'
                          % (n(x0), n(y0), n(x1), n(y1), self._u("r")))

    def symbol(self, sym, x, y, rot, unit, ref, value, fields, refpos, valpos, uu, fp="", dnp=False, in_bom=True,
               hide_ref=False, hide_val=False, bold=False):
        self.libs[sym] = libsym(sym)

        def prop(name, val, pos, hide, big=False):
            px, py, just = pos
            ang = 90 if rot in (90, 270) else 0
            font = "(font (size 1.27 1.27)%s)" % (" (bold yes)" if big else "")
            j = (" (justify %s)" % just) if just else ""
            h = " (hide yes)" if hide else ""
            return '(property %s %s (at %s %s %d) (effects %s%s%s))' % (q(name), q(val), n(px), n(py), ang, font, j, h)

        out = ['(symbol (lib_id %s) (at %s %s %d) (unit %d) (exclude_from_sim no) (in_bom %s) (on_board yes) (dnp %s) (uuid "%s")'
               % (q(sym), n(x), n(y), rot, unit, "yes" if in_bom else "no", "yes" if dnp else "no", uu)]
        out.append(prop("Reference", ref, refpos, hide_ref, bold))
        out.append(prop("Value", value, valpos, hide_val))
        out.append(prop("Footprint", fp, (x, y, None), True))
        out.append(prop("Datasheet", "", (x, y, None), True))
        for k, v in fields:
            out.append(prop(k, v, (x, y, None), True))
        for p in sym_pins(self.libs[sym]):
            out.append('(pin %s (uuid "%s"))' % (q(p["number"]), uid(uu, "pin", p["number"])))
        out.append('(instances (project %s (path %s (reference %s) (unit %d)))))' % (q(PROJECT), q(self.path), q(ref), unit))
        self.items.append("\n\t\t".join(out))

    def write(self, path, paper, page_no, total):
        libs = "\n".join("\t\t" + dump([s[0], sym] + s[2:], 2) for sym, s in self.libs.items())
        body = "\n".join("\t" + it for it in self.items)
        txt = ('(kicad_sch (version 20250114) (generator "vt1gen") (generator_version "9.0")\n\t(uuid "%s")\n\t(paper "%s")\n'
               '\t(title_block (title %s) (date "%s") (rev "%s") (comment 1 "VT-1 vocal pitch corrector pedal") (comment 2 %s))\n'
               '\t(lib_symbols\n%s\n\t)\n%s\n)\n') % (self.uuid, paper, q(self.title), DATE, REV,
                                                  q("Generated from tools/circuit.py - edit the source, not this file"), libs, body)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(txt)


# ---------------------------------------------------------------- drawing parts
class Drawer:
    def __init__(self, design):
        self.d = design
        self.pwr = 0
        self.flg = 0
        self.problems = []

    def gnd(self, pg, x, y, d):
        self.pwr += 1
        rot = {(-1, 0): 270, (1, 0): 90, (0, 1): 0, (0, -1): 180}[d]
        ref = "#PWR%04d" % self.pwr
        pg.symbol("power:GND", x, y, rot, 1, ref, "GND", [], (x, y, None), (x, y, None), uid("pwr", ref), hide_ref=True, hide_val=True, in_bom=False)

    def layout(self, part, unit, rot):
        """Pins of one unit after rotation, and the box it needs including stubs and labels (relative to the origin)."""
        pl, (bx0, by0, bx1, by1) = geom(part.sym, unit)
        c = [tr(bx0, by0, rot), tr(bx1, by1, rot)]
        x0, x1 = min(p[0] for p in c), max(p[0] for p in c)
        y0, y1 = min(p[1] for p in c), max(p[1] for p in c)
        seen = {}
        pins = []
        for p in pl:
            net = part.nets.get(p["number"], "?")
            sx, sy = tr(p["x"], p["y"], rot)
            key = (round(sx, 3), round(sy, 3))
            if key in seen:
                if seen[key] != net:
                    self.problems.append("%s: stacked pins at %s carry different nets (%s / %s)" % (part.ref, key, seen[key], net))
                continue
            seen[key] = net
            a = math.radians(p["angle"])
            dx, dy = tr(-math.cos(a), -math.sin(a), rot)
            d = (int(round(dx)), int(round(dy)))
            pins.append((sx, sy, d, net))
            ln = STUB + lablen(net)
            ex, ey = sx + d[0] * ln, sy + d[1] * ln
            x0, x1 = min(x0, ex, sx - 1.3), max(x1, ex, sx + 1.3)
            y0, y1 = min(y0, ey, sy - 1.3), max(y1, ey, sy + 1.3)
        return pins, (x0, y0, x1, y1)

    def draw(self, pg, part, unit, x, y, rot, refpos, valpos, hide_val=False, bold=False):
        pins, _ = self.layout(part, unit, rot)
        fields = [("Description", part.desc)] + [(k, v) for k, v in (("MPN", part.mpn), ("Manufacturer", part.mfr)) if v]
        # test pads and mounting holes are board features, not purchased parts: keep them out of the parts list
        pg.symbol(part.sym, x, y, rot, unit, part.ref, part.value, fields, refpos, valpos, uid("sym", part.ref, unit),
                  fp=part.fp, in_bom=not part.dnp, hide_val=hide_val, bold=bold)
        for sx, sy, d, net in pins:
            px, py = x + sx, y + sy
            if net is None:
                pg.noconn(px, py)
                continue
            ex, ey = px + d[0] * STUB, py + d[1] * STUB
            pg.wire(px, py, ex, ey)
            if net == "GND":
                self.gnd(pg, ex, ey, d)
            else:
                pg.label(net, ex, ey, d)

    # -- a part with more than two pins, drawn upright with a heading
    def root_cell(self, part):
        us = units_of(part.sym)
        lay = [self.layout(part, u, 0) for u in us]
        head = 9.0
        widths = []
        for i, (pins, (x0, y0, x1, y1)) in enumerate(lay):
            w = x1 - x0
            if i == 0:
                w = max(w, textw(part.ref + "  " + part.value, 1.27) + 4, textw(part.desc, 1.0) * 0.9 if len(us) == 1 else 0)
            widths.append(snap(w + 2.54))
        top = max(-b[1] for _, b in lay)
        bot = max(b[3] for _, b in lay)
        W, H = sum(widths), snap(head + top + bot + 1.27)

        def render(pg, cx, cy):
            ox = cx
            for i, u in enumerate(us):
                pins, (x0, y0, x1, y1) = lay[i]
                sx = snap(ox - x0 + 1.27, 1.27)
                sy = snap(cy + head + top, 1.27)
                refpos = (ox + 1.0, cy + 3.2, "left")
                valpos = (ox + 1.0 + textw(part.ref + ("A" if len(us) > 1 else ""), 1.27) + 3.0, cy + 3.2, "left")
                self.draw(pg, part, u, sx, sy, 0, refpos, valpos, hide_val=(i > 0), bold=True)
                ox += widths[i]
            pg.text(part.desc, cx + 1.0, cy + 6.8, size=1.0, italic=True)
        return W, H, render

    # -- a one- or two-pin part drawn as a horizontal row: label - symbol - label
    def row_rot(self, part):
        pl, _ = geom(part.sym, 1)
        first = sorted(pl, key=lambda p: p["number"])[0]
        return int(round(-first["angle"])) % 360

    def row_extent(self, part):
        rot = self.row_rot(part)
        _, (x0, y0, x1, y1) = self.layout(part, 1, rot)
        return -x0, x1

    def draw_row(self, pg, part, x, y):
        rot = self.row_rot(part)
        self.draw(pg, part, 1, x, y, rot, (x, y - 2.8, None), (x, y + 2.8, None))


def build_groups(d, sheet):
    """Groups of parts for one sheet: [(root part or None, heading, [row parts])]."""
    parts = [p for p in d.parts.values() if p.sheet == sheet]
    npins = lambda p: len(p.nets)

    def is_root(p):
        return len({k for k in p.pinnames}) > 2

    def root_of(p):
        seen = set()
        while not is_root(p) and p.near and p.ref not in seen:
            seen.add(p.ref)
            p = d.parts[p.near.split(".")[0]]
        return p

    groups = collections.OrderedDict()
    for p in parts:
        if is_root(p):
            groups.setdefault(p.ref, [p, None, []])
    for p in parts:
        if is_root(p):
            continue
        r = root_of(p)
        if is_root(r) and r.sheet == sheet:
            groups[r.ref][2].append(p)
        elif is_root(r):
            key = "near:" + r.ref
            groups.setdefault(key, [None, "Parts placed at %s %s (sheet '%s')" % (r.ref, r.value, r.sheet), []])[2].append(p)
        else:
            groups.setdefault("misc", [None, "Indicators and other parts" if sheet != "mech" else "Test points and mounting holes", []])[2].append(p)
    return list(groups.values())


def flag_nets(d):
    """Nets that feed power-input pins without a power-output pin on them: they need a PWR_FLAG for ERC."""
    drv, need = set(), set()
    for p in d.parts.values():
        et = {x["number"]: x["etype"] for x in sym_pins(libsym(p.sym))}
        for num, net in p.nets.items():
            if net is None or num not in et:
                continue
            if et[num] == "power_out":
                drv.add(net)
            elif et[num] == "power_in":
                need.add(net)
    return sorted(need - drv)


def make_sheet(d, dr, sheet, title, root_uuid, flags):
    pg = Page(sheet, title, root_uuid)
    cells = []
    for root, heading, rows in build_groups(d, sheet):
        ext = [dr.row_extent(p) for p in rows] or [(0, 0)]
        lw, rw = snap(max(e[0] for e in ext) + 1.0), snap(max(e[1] for e in ext) + 1.0)
        colw = lw + rw
        if root is not None:
            RW, RH, rrender = dr.root_cell(root)
        else:
            RW, RH, rrender = 0, 7.62, None
        per = max(4, min(26, int((RH - 5) // ROW))) if root is not None else min(max(len(rows), 1), 22)
        ncol = int(math.ceil(len(rows) / float(per))) if rows else 0
        W = RW + ncol * colw + 2.54
        H = max(RH, (min(per, len(rows)) * ROW + (9.0 if root is None else 5.08)) if rows else 0) + 2.54
        if root is None:
            W = max(W, textw(heading, 1.27) + 6)

        def render(cx, cy, root=root, rows=rows, rrender=rrender, RW=RW, per=per, lw=lw, colw=colw, W=W, H=H, heading=heading):
            pg.box(cx, cy, cx + W - 2.54, cy + H - 2.54)
            if rrender:
                rrender(pg, cx, cy)
            else:
                pg.text(heading, cx + 1.0, cy + 3.2, size=1.27, bold=True)
            y0 = cy + (9.0 if root is None else 5.08)
            for i, p in enumerate(rows):
                c, r = divmod(i, per)
                dr.draw_row(pg, p, snap(cx + RW + c * colw + lw, 1.27), snap(y0 + r * ROW + 2.54, 1.27))
        cells.append((W, H, render))
    if flags:
        per = 12
        colw = snap(max(lablen(f) for f in flags) + 14)
        ncol = int(math.ceil(len(flags) / float(per)))
        W, H = ncol * colw + 2.54, min(per, len(flags)) * ROW + 9 + 2.54

        def render(cx, cy):
            pg.box(cx, cy, cx + W - 2.54, cy + H - 2.54)
            pg.text("Power flags (tell the rule check that these nets are driven)", cx + 1.0, cy + 3.2, size=1.27, bold=True)
            for i, net in enumerate(flags):
                c, r = divmod(i, per)
                x = snap(cx + c * colw + lablen(net) + 5, 1.27)
                y = snap(cy + 9 + r * ROW + 2.54, 1.27)
                dr.flg += 1
                ref = "#FLG%03d" % dr.flg
                pg.symbol("power:PWR_FLAG", x, y, 270, 1, ref, "PWR_FLAG", [], (x, y, None), (x + 6, y + 2.6, None), uid("flg", ref),
                          hide_ref=True, hide_val=True, in_bom=False)
                pg.wire(x, y, x - STUB, y)
                if net == "GND":
                    dr.gnd(pg, x - STUB, y, (-1, 0))
                else:
                    pg.label(net, x - STUB, y, (-1, 0))
        cells.append((max(W, 110), H, render))
    # pack: columns top to bottom, on the smallest paper that fits
    for paper, PW, PH in PAPERS:
        x, y, colw, ok, pos = 15.24, 15.24, 0, True, []
        ymax = PH - 45
        for W, H, render in cells:
            if y + H > ymax and y > 15.24:
                x += colw + 5.08
                y, colw = 15.24, 0
            if y + H > ymax + 30 or x + W > PW - 12:
                ok = False
                break
            pos.append((x, y))
            y += H + 2.54
            colw = max(colw, W)
        if ok:
            break
    else:
        raise SystemExit("sheet %s does not fit on A0" % sheet)
    for (x, y), (W, H, render) in zip(pos, cells):
        render(snap(x), snap(y))
    return pg, paper


def root_sheet(out, root_uuid, pages):
    items = []
    x = 25.4
    for i, (pg, paper) in enumerate(pages):
        w = 60.96
        cx, cy = x + (i % 3) * 76.2, 50.8 + (i // 3) * 40.64
        items.append('(sheet (at %s %s) (size %s 20.32) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) '
                     '(stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid "%s")\n'
                     '\t\t(property "Sheetname" %s (at %s %s 0) (effects (font (size 1.5 1.5) (bold yes)) (justify left bottom)))\n'
                     '\t\t(property "Sheetfile" %s (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left top)))\n'
                     '\t\t(instances (project %s (path "/%s" (page "%d")))))'
                     % (n(cx), n(cy), n(w), pg.uuid, q(pg.title), n(cx), n(cy - 0.8), q(pg.name + ".kicad_sch"), n(cx), n(cy + 21.2),
                        q(PROJECT), root_uuid, i + 2))
    notes = [
        "VT-1  vocal pitch corrector pedal",
        "",
        "Signal path:  XLR in -> bypass relay K1 -> 48 V phantom feed -> blocking capacitors -> two-stage input protection",
        "  -> PGA2500 preamp (gain set by the processor) -> OPA1632 differential driver -> PCM4220 A/D converter (both channels in parallel)",
        "  -> I2S -> STM32H743 (pitch detection and correction) -> I2S -> PCM1794A D/A converter",
        "  -> four OPA1612 current-to-voltage stages -> OPA1612 summing stage -> output clamp -> mic/line level relay K2",
        "  -> DC blocking capacitors -> bypass relay K3 -> XLR out.",
        "",
        "With power removed the relays connect XLR in straight to XLR out (true bypass).",
        "One 12.288 MHz oscillator clocks the A/D converter, the D/A converter and the processor.",
        "Supply: 9-12 V DC, centre NEGATIVE, 1 A.",
        "",
        "Every net is joined by name: a label with the same text is the same wire on every sheet.",
    ]
    for j, s in enumerate(notes):
        items.append('(text %s (exclude_from_sim no) (at 25.4 %s 0) (effects (font (size %s %s)%s) (justify left bottom)) (uuid "%s"))'
                     % (q(s), n(142.24 + j * 3.81), "2.5" if j == 0 else "1.6", "2.5" if j == 0 else "1.6", " (bold yes)" if j == 0 else "", uid("rootnote", j)))
    items.append('(sheet_instances (path "/" (page "1")))')
    txt = ('(kicad_sch (version 20250114) (generator "vt1gen") (generator_version "9.0")\n\t(uuid "%s")\n\t(paper "A4")\n'
           '\t(title_block (title "VT-1 vocal pitch corrector pedal") (date "%s") (rev "%s"))\n\t(lib_symbols)\n%s\n)\n'
           % (root_uuid, DATE, REV, "\n".join("\t" + it for it in items)))
    with open(os.path.join(out, PROJECT + ".kicad_sch"), "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)


def write_vtp_lib(out):
    syms = "\n".join("\t" + dump(custom_symbol(name), 1) for name in CUSTOM)
    with open(os.path.join(out, "vtp.kicad_sym"), "w", encoding="utf-8", newline="\n") as f:
        f.write('(kicad_symbol_lib (version 20241209) (generator "vt1gen") (generator_version "9.0")\n%s\n)\n' % syms)
    with open(os.path.join(out, "sym-lib-table"), "w", encoding="utf-8", newline="\n") as f:
        f.write('(sym_lib_table\n  (version 7)\n  (lib (name "vtp")(type "KiCad")(uri "${KIPRJMOD}/vtp.kicad_sym")(options "")(descr "VT-1 project symbols"))\n)\n')


def main(out):
    os.makedirs(out, exist_ok=True)
    d = circuit.build()
    d.check()
    assert not d.errors, d.errors
    dr = Drawer(d)
    root_uuid = uid("root")
    flags = flag_nets(d)
    pages = []
    for i, (sheet, title) in enumerate(SHEETS):
        pg, paper = make_sheet(d, dr, sheet, title, root_uuid, flags if sheet == "power" else [])
        pg.write(os.path.join(out, sheet + ".kicad_sch"), paper, i + 2, len(SHEETS) + 1)
        pages.append((pg, paper))
        print("sheet %-7s %s  %d items" % (sheet, paper, len(pg.items)))
    root_sheet(out, root_uuid, pages)
    write_vtp_lib(out)
    for p in dr.problems:
        print("PROBLEM:", p)
    print("power flags:", " ".join(flags))
    print("%d problems" % len(dr.problems))


if __name__ == "__main__":
    main(sys.argv[1])
