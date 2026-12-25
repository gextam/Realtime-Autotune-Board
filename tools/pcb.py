"""VT-1 board generator: placement, planes, rules -> KiCad board + Specctra DSN; then imports the routed session.

  python pcb.py place  <outdir>     build board, place parts, write vt1.kicad_pcb + vt1.dsn
  python pcb.py shift  <outdir>     a fixed position changed after routing: move those parts and lead their tracks along
  python pcb.py finish <outdir>     import vt1.ses, add outer ground pours and labels, fill, save
"""
import os, sys, math, json, collections
import pcbnew
from kisym import FPDIR
from circuit import build
from sch import REV

W, H = 150.0, 100.0
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))

# ---------------------------------------------------------------- fixed positions (x, y, rotation)
POS = {
    "H1": (4.5, 4.5, 0), "H2": (145.5, 4.5, 0), "H3": (4.5, 95.5, 0), "H4": (145.5, 95.5, 0),
    # back edge connectors
    "J2": (18.0, 15.7, 90), "J3": (57.0, 20.8, 180), "J1": (100.0, 14.0, 180), "J6": (135.0, 2.6, 180),
    # microphone input chain (left column, flows towards the front edge)
    "K1": (16.0, 26.0, 0), "Q1": (30.0, 30.0, 0), "U9": (14.0, 66.0, 0), "U10": (30.0, 74.0, 0), "U11": (12.5, 80.5, 180),
    "U12": (28.0, 88.0, 270), "U5": (46.0, 86.0, 0), "Y1": (39.0, 96.6, 0), "U7": (50.5, 96.0, 0),
    # analogue rails
    "U4": (45.0, 56.0, 0), "U6": (45.0, 69.5, 0),
    # output chain (flows back towards the output connector)
    "U13": (62.0, 84.0, 90), "U14": (55.5, 71.0, 0), "U15": (69.5, 71.0, 0), "U16": (62.0, 57.0, 0),
    "K2": (62.0, 26.0, 0), "K3": (44.0, 26.0, 0),
    # power conversion (top right)
    "U3": (88.0, 31.0, 0), "U1": (114.0, 32.0, 0), "U2": (136.0, 22.0, 0), "U8": (136.0, 39.0, 0), "U18": (135.0, 11.5, 0),
    # digital + user interface
    "U17": (122.0, 61.0, 0), "J7": (143.0, 52.0, 90), "J8": (147.5, 59.0, 0), "SW3": (140.5, 63.0, 0), "SW2": (140.5, 71.0, 0),
    "SW1": (120.0, 82.0, 0), "J4": (92.0, 72.0, 90), "J5": (70.7, 95.0, 0),
    "TP16": (70.0, 5.0, 0), "TP17": (146.5, 78.0, 0),
}
# indicator LEDs are found by their anode net (their reference numbers move when diodes are added elsewhere)
LED_POS = {"LED48_A": (78.0, 56.0, 0), "LED_CLIP_A": (78.0, 64.0, 0), "LED_FLAT_A": (86.0, 64.0, 0), "LED_TUNE_A": (93.0, 64.0, 0),
           "LED_SHARP_A": (100.0, 64.0, 0), "LED_ACTIVE_A": (78.0, 95.0, 0)}
# the small parts of the footswitch and of the ON lamp stay where they were routed (found by their nets, like the LEDs)
NET_POS = {("+3V3", "FSW_R"): (71.2, 90.6, 0), ("FSW_R", "FOOTSW"): (75.2, 90.6, 0), ("FOOTSW", "GND"): (73.6, 88.2, 180),
           ("LED_ACTIVE", "LED_ACTIVE_A"): (87.27, 94.2, 270)}
TP_NEAR = {"TP1": "U1.3", "TP2": "U1.1", "TP3": "U2.1", "TP4": "U3.23", "TP5": "U3.15", "TP6": "U4.1", "TP7": "U6.1", "TP8": "U5.1",
           "TP9": "U7.5", "TP10": "Q1.2", "TP11": "Y1.3", "TP12": "U12.33", "TP13": "U12.34", "TP14": "U12.32", "TP15": "U13.5"}
FIDUCIALS = [(90.0, 3.5), (11.0, 97.2), (139.0, 97.2)]
OLED_OUTLINE = (82.3, 70.5, 109.3, 97.5)      # module body above the board (drawn on the fabrication layer)
FLAT = ("_0603_", "_0805_", "_1206_", "SOT-23", "SOIC", "SSOP", "QFN", "QFP", "TestPoint", "Fiducial")   # parts that fit under it

NETCLASSES = {   # name: (track, clearance, via dia, via drill, nets)
    # rails end on 0.5 mm pitch pins, so they are routed at pad width; the wide class only touches large pads
    "Power": (0.25, 0.2, 0.6, 0.3, "+5V0 +3V3 +7V -7V +7V_F -7V_F +5VA -5VA +4VA +3V3A +5V0_F +5VA_DAC +3V3_OSC +3V3_MCUA U3_VIN U8_VIN "
                                  "USB_VBUS RLY_BYP_D RLY_LVL_D SW_BST SW_INV"),
    "PowerIn": (0.6, 0.25, 0.8, 0.4, "VIN_JACK VIN_F VIN_P VIN SW_5V SW_3V3"),
    "HV": (0.3, 0.4, 0.6, 0.3, "+48V V50 V50_F SW_48 PH_BASE PH_CLAMP LED48_A PRE_HOT PRE_COLD XIN_HOT XIN_COLD BYP_HOT BYP_COLD "
                               "XOUT_HOT XOUT_COLD DCB_HOT DCB_COLD PGA_C_P PGA_C_N LVL_HOT LVL_COLD"),
    "GND": (0.25, 0.2, 0.6, 0.3, "GND"),
}
GAP = 0.6          # minimum spacing between courtyards
EDGE = 1.2         # keep courtyards this far from the board edge


def rot_xy(lx, ly, rot):
    t = math.radians(rot)
    c, s = math.cos(t), math.sin(t)
    return (lx * c + ly * s, -lx * s + ly * c)


# ---------------------------------------------------------------- footprint geometry
_geo = {}


def load_fp(fp):
    lib, name = fp.split(":")
    return pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)


def geometry(fp):
    if fp not in _geo:
        f = load_fp(fp)
        t = pcbnew.ToMM
        xs, ys = [], []
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.F_CrtYd:
                bb = g.GetBoundingBox()
                xs += [t(bb.GetLeft()), t(bb.GetRight())]
                ys += [t(bb.GetTop()), t(bb.GetBottom())]
        pads = collections.defaultdict(list)
        for q in f.Pads():
            pads[q.GetNumber()].append((t(q.GetPosition().x), t(q.GetPosition().y)))
            if not xs or True:
                bb = q.GetBoundingBox()
                pxs = [t(bb.GetLeft()) - 0.25, t(bb.GetRight()) + 0.25]
                pys = [t(bb.GetTop()) - 0.25, t(bb.GetBottom()) + 0.25]
                if not any(g.GetLayer() == pcbnew.F_CrtYd for g in f.GraphicalItems()):
                    xs += pxs
                    ys += pys
        _geo[fp] = dict(box=(min(xs), min(ys), max(xs), max(ys)), pads=dict(pads))
    return _geo[fp]


def world_box(fp, x, y, rot):
    x0, y0, x1, y1 = geometry(fp)["box"]
    if any(k in fp for k in ("QFP", "QFN", "SSOP", "SOIC", "SOT")):      # room for fan-out vias around ICs
        x0, y0, x1, y1 = x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5
    pts = [rot_xy(a, b, rot) for a in (x0, x1) for b in (y0, y1)]
    return (x + min(p[0] for p in pts), y + min(p[1] for p in pts), x + max(p[0] for p in pts), y + max(p[1] for p in pts))


def world_pads(fp, x, y, rot):
    out = {}
    for num, pl in geometry(fp)["pads"].items():
        out[num] = [(x + rot_xy(a, b, rot)[0], y + rot_xy(a, b, rot)[1]) for a, b in pl]
    return out


def under_display(parts):
    """Lamps and tall parts that reach under the display module, which stands on J4 about 11 mm above the board.
    parts: [(ref, footprint, box)]. The design-rule check cannot see this: the module is not a part of the board."""
    x0, y0, x1, y1 = OLED_OUTLINE
    return [ref for ref, fp, bx in parts if ref != "J4" and not any(k in fp for k in FLAT)
            and bx[0] < x1 + 0.5 and bx[2] > x0 - 0.5 and bx[1] < y1 + 0.5 and bx[3] > y0 - 0.5]


# ---------------------------------------------------------------- placer
class Placer:
    CELL = 6.0

    def __init__(self, design):
        self.d = design
        self.placed = {}                     # ref -> (x, y, rot)
        self.boxes = {}                      # ref -> box
        self.grid = collections.defaultdict(list)
        self.netpads = collections.defaultdict(list)   # net -> [(x, y)]
        nm = design.netmap()
        self.globalnets = {n for n, pl in nm.items() if len(pl) > 8}
        self.offsets = sorted(((dx * 0.4, dy * 0.4) for dx in range(-90, 91) for dy in range(-90, 91)), key=lambda p: p[0] ** 2 + p[1] ** 2)

    def cells(self, box):
        c = self.CELL
        for i in range(int(box[0] // c), int(box[2] // c) + 1):
            for j in range(int(box[1] // c), int(box[3] // c) + 1):
                yield (i, j)

    def collides(self, box, ignore=None):
        if box[0] < EDGE or box[1] < EDGE or box[2] > W - EDGE or box[3] > H - EDGE:
            return "edge"
        for cell in self.cells(box):
            for ref, b in self.grid[cell]:
                if ref != ignore and box[0] < b[2] + GAP and box[2] > b[0] - GAP and box[1] < b[3] + GAP and box[3] > b[1] - GAP:
                    return ref
        return None

    def commit(self, ref, x, y, rot):
        p = self.d.parts[ref]
        box = world_box(p.fp, x, y, rot)
        self.placed[ref] = (x, y, rot)
        self.boxes[ref] = box
        for cell in self.cells(box):
            self.grid[cell].append((ref, box))
        for num, pl in world_pads(p.fp, x, y, rot).items():
            net = p.nets.get(num)
            if net:
                self.netpads[net] += pl

    def anchor(self, near):
        """-> (x, y, net) of an anchor 'REF' or 'REF.PAD', or None when the anchor part is not placed yet."""
        ref, _, pad = near.partition(".")
        if ref not in self.placed:
            return None
        p = self.d.parts[ref]
        x, y, rot = self.placed[ref]
        if pad:
            wp = world_pads(p.fp, x, y, rot)
            if pad not in wp:
                # pad given by pin name
                nums = [n for n, nm in p.pinnames.items() if nm == pad]
                pad = nums[0]
            px, py = wp[pad][0]
            return (px, py, p.nets.get(pad))
        b = self.boxes[ref]
        return ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, None)

    def auto(self, ref, near):
        p = self.d.parts[ref]
        a = self.anchor(near)
        if a is None:
            return False
        ax, ay, anet = a
        geo = geometry(p.fp)
        rmax = max(math.hypot(px, py) for pl in geo["pads"].values() for px, py in pl) + 0.01
        best = None
        for dx, dy in self.offsets:
            dist = math.hypot(dx, dy)
            if best is not None and dist - rmax > best[0]:
                break
            for rot in (0, 90, 180, 270):
                x, y = ax + dx, ay + dy
                wp = world_pads(p.fp, x, y, rot)
                # anchor term: the pad that shares the anchor's net should sit next to the anchor
                cands = [q for num, pl in wp.items() if anet and p.nets.get(num) == anet for q in pl]
                if cands:
                    cost = min(math.hypot(qx - ax, qy - ay) for qx, qy in cands)
                else:
                    cost = dist
                if best is not None and cost >= best[0]:
                    continue
                # attraction of the other pads to pads already placed on the same (local) net
                for num, pl in wp.items():
                    net = p.nets.get(num)
                    if not net or net in self.globalnets or net == anet:
                        continue
                    others = self.netpads.get(net)
                    if others:
                        qx, qy = pl[0]
                        cost += 0.35 * min(math.hypot(qx - ox, qy - oy) for ox, oy in others)
                if best is not None and cost >= best[0]:
                    continue
                if self.collides(world_box(p.fp, x, y, rot)):
                    continue
                best = (cost, x, y, rot)
        if best is None:
            raise RuntimeError("no room for %s near %s" % (ref, near))
        self.commit(ref, round(best[1], 3), round(best[2], 3), best[3])
        return True

    def run(self):
        d = self.d
        problems = []
        for ref, p in d.parts.items():
            if "LED_D3.0mm" in p.fp:
                POS[ref] = LED_POS[[n for n in p.nets.values() if n in LED_POS][0]]
            elif tuple(p.nets.values()) in NET_POS:
                POS[ref] = NET_POS[tuple(p.nets.values())]
        for ref, (x, y, rot) in POS.items():
            hit = self.collides(world_box(d.parts[ref].fp, x, y, rot))
            if hit and not (hit == "edge" and ref[0] in "JH"):
                problems.append("%s collides with %s" % (ref, hit))
            self.commit(ref, x, y, rot)
        for i, (fx, fy) in enumerate(FIDUCIALS):
            box = (fx - 1.6, fy - 1.6, fx + 1.6, fy + 1.6)
            for cell in self.cells(box):
                self.grid[cell].append(("FID%d" % (i + 1), box))
        todo = []
        for ref, p in d.parts.items():
            if ref in POS:
                continue
            near = p.near or TP_NEAR.get(ref)
            if not near:
                problems.append("%s has neither a position nor an anchor" % ref)
                continue
            anchor_net = None
            aref, _, apad = near.partition(".")
            if apad and aref in d.parts:
                anchor_net = d.parts[aref].nets.get(apad)
            nets = set(n for n in p.nets.values() if n)
            decoup = ref[0] == "C" and "GND" in nets and anchor_net in nets and anchor_net != "GND"
            small = "0603" in p.fp
            prio = 0 if (decoup and small) else 1 if decoup else 3 if ref.startswith("TP") else 2
            todo.append((prio, len(todo), ref, near))
        todo.sort()
        pending = [(r, n) for _, _, r, n in todo]
        while pending:
            rest = [(r, n) for r, n in pending if not self.auto(r, n)]
            if len(rest) == len(pending):
                problems.append("unresolved anchors: %s" % rest)
                break
            pending = rest
        problems += ["%s stands under the display" % r for r in under_display([(r, d.parts[r].fp, bx) for r, bx in self.boxes.items()])]
        return problems


# ---------------------------------------------------------------- board construction
def make_board(path, design, placed):
    b = pcbnew.NewBoard(path)
    b.SetCopperLayerCount(4)
    b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_MIXED)
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_MinClearance = mm(0.15)
    ds.m_ViasMinSize = mm(0.5)
    ds.m_ViasMinAnnularWidth = mm(0.13)
    ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.25)
    ds.m_MinThroughDrill = mm(0.2)
    ds.m_MinResolvedSpokes = 1
    ds.m_TentViasFront = True
    ds.m_TentViasBack = True
    ns = ds.m_NetSettings
    dflt = ns.GetDefaultNetclass()
    dflt.SetTrackWidth(mm(0.2))
    dflt.SetClearance(mm(0.2))
    dflt.SetViaDiameter(mm(0.6))
    dflt.SetViaDrill(mm(0.3))
    for name, (tw, cl, vd, vh, nets) in NETCLASSES.items():
        nc = pcbnew.NETCLASS(name)
        nc.SetTrackWidth(mm(tw))
        nc.SetClearance(mm(cl))
        nc.SetViaDiameter(mm(vd))
        nc.SetViaDrill(mm(vh))
        ns.SetNetclass(name, nc)
        for n in nets.split():
            ns.SetNetclassPatternAssignment(n, name)

    nets = {}

    def net(n):
        if n not in nets:
            ni = pcbnew.NETINFO_ITEM(b, n)
            b.Add(ni)
            nets[n] = ni
        return nets[n]

    for ref, p in design.parts.items():
        x, y, rot = placed[ref]
        f = load_fp(p.fp)
        f.SetReference(ref)
        f.SetValue(p.value)
        f.SetPosition(V(x, y))
        f.SetOrientationDegrees(rot)
        lib, name = p.fp.split(":")
        f.SetFPID(pcbnew.LIB_ID(lib, name))
        for key, val in (("MPN", p.mpn), ("Manufacturer", p.mfr), ("Description", p.desc)):
            if val:
                try:
                    f.SetField(key, val)
                    f.GetField(key).SetVisible(False)
                except Exception:
                    pass
        if p.dnp:
            f.SetAttributes(f.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        small = ref[0] in "RCLF" or (ref[0] == "D" and "LED" not in p.fp) or ref[0] == "Q"
        r = f.Reference()
        r.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        r.SetTextThickness(mm(0.12))
        if small:
            r.SetLayer(pcbnew.F_Fab)
        if ref.startswith("TP") or ref.startswith("H"):
            r.SetVisible(False)
        b.Add(f)
        for pad in f.Pads():
            n = p.nets.get(pad.GetNumber())
            if n:
                pad.SetNet(net(n))
            if "ThermalVias" in p.fp or "MountingHole" in p.fp:
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    # verify my pad transform against KiCad's
    worst = 0.0
    for f in b.GetFootprints():
        ref = f.GetReference()
        p = design.parts[ref]
        wp = world_pads(p.fp, *placed[ref])
        for pad in f.Pads():
            px, py = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
            worst = max(worst, min(math.hypot(px - qx, py - qy) for qx, qy in wp[pad.GetNumber()]))
    print("pad transform check: worst deviation %.4f mm" % worst)

    for x, y in FIDUCIALS:
        f = load_fp("Fiducial:Fiducial_1mm_Mask2mm")
        f.SetReference("FID%d" % (FIDUCIALS.index((x, y)) + 1))
        f.Reference().SetVisible(False)
        f.SetPosition(V(x, y))
        f.SetAttributes(f.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        b.Add(f)

    # outline with rounded corners
    r = 3.0

    def seg(x0, y0, x1, y1):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(x0, y0))
        s.SetEnd(V(x1, y1))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        b.Add(s)

    def arc(cx, cy, a0):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        t0, t1, tm = math.radians(a0), math.radians(a0 + 90), math.radians(a0 + 45)
        s.SetArcGeometry(V(cx + r * math.cos(t0), cy + r * math.sin(t0)), V(cx + r * math.cos(tm), cy + r * math.sin(tm)),
                         V(cx + r * math.cos(t1), cy + r * math.sin(t1)))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        b.Add(s)

    seg(r, 0, W - r, 0); seg(W, r, W, H - r); seg(W - r, H, r, H); seg(0, H - r, 0, r)
    arc(r, r, 180); arc(W - r, r, 270); arc(W - r, H - r, 0); arc(r, H - r, 90)

    add_zone(b, nets["GND"], pcbnew.In1_Cu, 0.25)
    return b


def add_zone(b, netinfo, layer, clearance, prio=0):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(netinfo)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((0.2, 0.2), (W - 0.2, 0.2), (W - 0.2, H - 0.2), (0.2, H - 0.2)):
        o.Append(mm(x), mm(y))
    z.SetMinThickness(mm(0.2))
    z.SetLocalClearance(mm(clearance))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.3))
    z.SetThermalReliefSpokeWidth(mm(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(prio)
    b.Add(z)
    return z


def text(b, s, x, y, size=1.0, layer=None, rot=0, bold=False):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(pcbnew.F_SilkS if layer is None else layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(rot)
    b.Add(t)
    return t


def export_dsn(b, out):
    """Specctra export; signal classes are kept off the inner power-routing layer."""
    path = os.path.join(out, "vt1.dsn")
    ok = pcbnew.ExportSpecctraDSN(b, path)
    t = open(path, encoding="utf-8").read()
    res, n = [], 0
    blocks = t.split("\n    (class ")
    for i, blk in enumerate(blocks):
        if i and blk.split(None, 1)[0] in ("kicad_default", "HV"):
            blk = blk.replace("(circuit\n", "(circuit\n        (use_layer F.Cu B.Cu)\n", 1)
            n += 1
        res.append(blk)
    open(path, "w", encoding="utf-8").write("\n    (class ".join(res))
    return ok, n


def stage_merge(out):
    path = os.path.join(out, "vt1.kicad_pcb")
    b = pcbnew.LoadBoard(path)
    print("ses import", pcbnew.ImportSpecctraSES(b, os.path.join(out, "vt1.ses")), "tracks+vias", len(b.GetTracks()))
    # The router occasionally reports a link on the plane layer as a zero-width track; these are rebuilt in 'polish'.
    bad = [t for t in b.GetTracks() if t.GetClass() != "PCB_VIA" and (t.GetWidth() < mm(0.1) or t.GetLayer() == pcbnew.In1_Cu)]
    links = []
    for t in bad:
        links.append([t.GetNetname(), pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)])
        b.Remove(t)
    json.dump(links, open(os.path.join(out, "links.json"), "w"))
    print("removed %d degenerate tracks" % len(bad))
    pcbnew.SaveBoard(path, b)
    print("dsn export", export_dsn(b, out))


def run_drc(b, out):
    """In-process DRC -> list of (kind, [(x, y, description), ...])."""
    import re, shutil, subprocess
    rpt = os.path.join(out, "_polish.rpt")
    tmp = os.path.join(out, "_polish.kicad_pcb")
    pcbnew.SaveBoard(tmp, b)
    for ext in (".kicad_pro", ".kicad_dru"):
        if os.path.exists(os.path.join(out, "vt1" + ext)):
            shutil.copyfile(os.path.join(out, "vt1" + ext), os.path.join(out, "_polish" + ext))
    cli = os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe")
    subprocess.run([cli, "pcb", "drc", "--severity-all", "--format", "report", "-o", rpt, tmp], capture_output=True, timeout=300)
    t = open(rpt, encoding="utf-8").read()
    res = []
    for blk in re.split(r"\n(?=\[)", t):
        if blk.startswith("["):
            kind = blk.split("]")[0][1:]
            items = [(float(x), float(y), dsc) for x, y, dsc in re.findall(r"@\(([-\d.]+) mm, ([-\d.]+) mm\): (.*)", blk)]
            res.append((kind, items))
    return res


def stage_polish(out):
    """Widen supply tracks where there is room and add ground stitching vias; DRC is the judge of what fits."""
    path = os.path.join(out, "vt1.kicad_pcb")
    b = pcbnew.LoadBoard(path)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    key = lambda x, y: (round(x, 3), round(y, 3))
    ERR = lambda v: v[0] not in ("unconnected_items", "silk_overlap", "silk_over_copper", "silk_edge_clearance", "lib_footprint_issues",
                                 "lib_footprint_mismatch", "starved_thermal", "isolated_copper", "track_dangling", "via_dangling")
    # 1. rebuild the links the router left on the plane layer, on the first layer where they fit
    lp = os.path.join(out, "links.json")
    chains = collections.defaultdict(list)
    for net, x0, y0, x1, y1 in (json.load(open(lp)) if os.path.exists(lp) else []):
        chains[net].append((x0, y0, x1, y1))
    for net, segs in chains.items():
        done = None
        for layer in (pcbnew.B_Cu, pcbnew.F_Cu, pcbnew.In2_Cu):
            added = []
            for x0, y0, x1, y1 in segs:
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(V(x0, y0)); t.SetEnd(V(x1, y1)); t.SetLayer(layer); t.SetWidth(mm(0.3)); t.SetNet(b.FindNet(net))
                b.Add(t)
                added.append(t)
            starts = {key(sg[0], sg[1]) for sg in segs}
            hits = [v for v in run_drc(b, out) if ERR(v) and any(dsc.startswith("Track [%s]" % net) and key(x, y) in starts for x, y, dsc in v[1])]
            if not hits:
                done = b.GetLayerName(layer)
                break
            for t in added:
                b.Remove(t)
        print("plane-layer link %s (%d segments): %s" % (net, len(segs), "rebuilt on " + done if done else "FAILED"))
    # 2. close any connection the router gave up on with a direct or L-shaped track, if one fits
    import re
    width_of = {n: v[0] for v in NETCLASSES.values() for n in v[4].split()}
    for kind, items in [v for v in run_drc(b, out) if v[0] == "unconnected_items"]:
        (xa, ya, da), (xb, yb, db) = items[:2]
        net = re.search(r"\[([^\]]+)\]", da).group(1)
        layer = pcbnew.F_Cu if ("on F.Cu" in da and "on F.Cu" in db) else pcbnew.B_Cu if ("on B.Cu" in da and "on B.Cu" in db) else None
        done = False
        if layer is not None and net != "GND":
            for path in ([(xa, ya), (xb, yb)], [(xa, ya), (xb, ya), (xb, yb)], [(xa, ya), (xa, yb), (xb, yb)]):
                added = []
                for (x0, y0), (x1, y1) in zip(path, path[1:]):
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(V(x0, y0)); t.SetEnd(V(x1, y1)); t.SetLayer(layer); t.SetWidth(mm(width_of.get(net, 0.2))); t.SetNet(b.FindNet(net))
                    b.Add(t)
                    added.append(t)
                starts = {key(*pt) for pt in path[:-1]}
                hits = [v for v in run_drc(b, out) if ERR(v) and any(dsc.startswith("Track [%s]" % net) and key(x, y) in starts for x, y, dsc in v[1])]
                if not hits:
                    done = True
                    break
                for t in added:
                    b.Remove(t)
        print("unrouted %s (%.2f,%.2f)-(%.2f,%.2f): %s" % (net, xa, ya, xb, yb, "closed by hand-placed track" if done else "STILL OPEN"))
    power = set(NETCLASSES["Power"][4].split())
    wide = {}
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetNetname() in power and t.GetWidth() < mm(0.5) and t.GetLength() > mm(0.6):
            wide.setdefault(key(pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)), []).append((t, t.GetWidth()))
            t.SetWidth(mm(0.5))
    total = sum(len(v) for v in wide.values())
    # stitching vias on a grid, away from parts
    d = build()
    placed = json.load(open(os.path.join(out, "placement.json")))
    boxes = [world_box(d.parts[r].fp, *placed[r]) for r in placed]
    gnd = b.FindNet("GND")
    vias = {}
    step = 4.0
    y = 3.0
    while y < H - 2.5:
        x = 3.0
        while x < W - 2.5:
            if not any(bx[0] - 0.8 < x < bx[2] + 0.8 and bx[1] - 0.8 < y < bx[3] + 0.8 for bx in boxes):
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(V(x, y))
                v.SetWidth(pcbnew.F_Cu, mm(0.6))
                v.SetDrill(mm(0.3))
                v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                v.SetNet(gnd)
                b.Add(v)
                vias[key(x, y)] = v
            x += step
        y += step
    nv = len(vias)
    for it in range(8):
        viol = [v for v in run_drc(b, out) if ERR(v)]
        print("   kinds:", dict(collections.Counter(v[0] for v in viol)))
        n = 0
        for kind, items in viol:
            for x, y, dsc in items:
                k = key(x, y)
                if dsc.startswith("Via") and k in vias:
                    b.Remove(vias.pop(k))
                    n += 1
                elif dsc.startswith("Track") and k in wide:
                    for t, w in wide.pop(k):
                        t.SetWidth(w)
                        n += 1
        print("polish pass %d: %d violations, %d items reverted" % (it, len(viol), n))
        if not n:
            for kind, items in viol[:10]:
                print("  left:", kind, items[:2])
            break
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    print("widened %d of %d supply segments, kept %d of %d stitching vias" % (sum(len(v) for v in wide.values()), total, len(vias), nv))
    pcbnew.SaveBoard(os.path.join(out, "vt1_polished.kicad_pcb"), b)


def stage_place(out):
    d = build()
    pl = Placer(d)
    problems = pl.run()
    for pr in problems:
        print("PLACEMENT PROBLEM:", pr)
    json.dump(pl.placed, open(os.path.join(out, "placement.json"), "w"), indent=0)
    path = os.path.join(out, "vt1.kicad_pcb")
    b = make_board(path, d, pl.placed)
    pcbnew.SaveBoard(path, b)
    ok = export_dsn(b, out)
    print("placed %d parts, %d problems, dsn export %s" % (len(pl.placed), len(problems), ok))


def stage_shift(out):
    """Move parts whose fixed position changed after routing, and lead their tracks to the new pads. 'finish' comes next.

    For small moves only: a track is stretched while the new pad is still in line with it, else it gets one 45 degree bend.
    Everything else on the board stays exactly as it was. The design-rule check decides whether the result fits."""
    d = build()
    pl = Placer(d)
    for pr in pl.run():
        print("PLACEMENT PROBLEM:", pr)
    jp = os.path.join(out, "placement.json")
    old = json.load(open(jp))
    moved = [ref for ref in pl.placed if list(pl.placed[ref]) != old[ref]]
    for ref in moved:
        print("moving %s from %s to %s" % (ref, old[ref], list(pl.placed[ref])))
    for name in ("vt1", "vt1_polished"):
        path = os.path.join(out, name + ".kicad_pcb")
        b = pcbnew.LoadBoard(path)
        for f in [f for f in b.GetFootprints() if f.GetReference() in moved]:
            ref = f.GetReference()
            x, y, rot = pl.placed[ref]
            was = [pad.GetPosition() for pad in f.Pads()]
            f.SetPosition(V(x, y))
            f.SetOrientationDegrees(rot)
            for pad, p0 in zip(f.Pads(), was):
                lead_tracks(b, "%s.%s" % (ref, pad.GetNumber()), pad, p0)
            # loose ground stitching vias that the part would now stand on
            x0, y0, x1, y1 = world_box(d.parts[ref].fp, x, y, rot)
            ends = {(e.x, e.y) for t in b.GetTracks() if t.GetClass() != "PCB_VIA" for e in (t.GetStart(), t.GetEnd())}
            for v in [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND"]:
                q = v.GetPosition()
                if mm(x0) < q.x < mm(x1) and mm(y0) < q.y < mm(y1) and (q.x, q.y) not in ends:
                    b.Remove(v)
                    print("   %s: ground via at (%.2f, %.2f) removed under %s" % (name, pcbnew.ToMM(q.x), pcbnew.ToMM(q.y), ref))
        pcbnew.SaveBoard(path, b)
    json.dump(pl.placed, open(jp, "w"), indent=0)


def lead_tracks(b, what, pad, p0):
    """Tracks that ended at p0, where this pad used to be, are led to where it is now."""
    p1 = pad.GetPosition()
    for t in [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetCode() == pad.GetNetCode()]:
        if p0 == p1 or p0 not in (t.GetStart(), t.GetEnd()):
            continue
        far = t.GetEnd() if t.GetStart() == p0 else t.GetStart()
        dx, dy = far.x - p1.x, far.y - p1.y
        bend = p1
        if p0.x == far.x and dx:                                     # upright track
            bend = pcbnew.VECTOR2I(far.x, p1.y + int(math.copysign(abs(dx), dy)))
        elif p0.y == far.y and dy:                                   # level track
            bend = pcbnew.VECTOR2I(p1.x + int(math.copysign(abs(dy), dx)), far.y)
        elif p0.x != far.x and p0.y != far.y and abs(dx) != abs(dy):
            print("PLACEMENT PROBLEM: no simple way to lead %s to %s" % (pad.GetNetname(), what))
            continue
        t.SetStart(bend)
        t.SetEnd(far)
        if bend != p1:
            n = pcbnew.PCB_TRACK(b)
            n.SetStart(p1); n.SetEnd(bend); n.SetLayer(t.GetLayer()); n.SetWidth(t.GetWidth()); n.SetNet(t.GetNet())
            b.Add(n)
        print("   %s led to %s%s" % (pad.GetNetname(), what, " with a bend" if bend != p1 else ""))


def stage_finish(out):
    path = os.path.join(out, "vt1_polished.kicad_pcb")
    if not os.path.exists(path):
        path = os.path.join(out, "vt1.kicad_pcb")
    b = pcbnew.LoadBoard(path)
    gnd = b.FindNet("GND")
    for layer in (pcbnew.In2_Cu, pcbnew.F_Cu, pcbnew.B_Cu):
        add_zone(b, gnd, layer, 0.3)
    labels(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    tidy_silk(b, out)
    pcbnew.SaveBoard(os.path.join(out, "vt1_routed.kicad_pcb"), b)


def labels(b):
    text(b, "VT-1", 80, 4.6, 2.2, bold=True)
    text(b, "VOCAL PITCH CORRECTOR", 80, 8.4, 1.0)
    text(b, "rev %s  2026" % REV, 80, 10.6, 0.9)
    text(b, "DC IN 9-12V  CENTRE NEGATIVE", 80.5, 14.2, 0.9)
    text(b, "MIC IN", 21.5, 3.2, 1.2, bold=True)
    text(b, "OUT", 53.5, 3.2, 1.2, bold=True)
    x0, y0, x1, y1 = OLED_OUTLINE
    for a, c in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*a)); s.SetEnd(V(*c))
        s.SetLayer(pcbnew.F_Fab); s.SetWidth(mm(0.1))
        b.Add(s)
    text(b, "OLED module outline", (x0 + x1) / 2, y1 - 1.5, 1.0, layer=pcbnew.F_Fab)


def tidy_silk(b, out):
    """Move reference designators that collide with pads or other silkscreen; DRC decides. Unplaceable ones go to the fab layer."""
    d = build()
    placed = json.load(open(os.path.join(out, "placement.json")))
    state = {}
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    for it in range(7):
        viol = [v for v in run_drc(b, out) if v[0].startswith("silk")]
        moved = set()
        for kind, items in viol:
            for x, y, dsc in items:
                if "Reference field of " in dsc:
                    ref = dsc.split("Reference field of ")[1].split()[0]
                    if ref in moved or ref not in placed:
                        continue
                    moved.add(ref)
                    f = fps[ref]
                    r = f.Reference()
                    x0, y0, x1, y1 = world_box(d.parts[ref].fp, *placed[ref])
                    w = len(ref) * 0.8 * 0.9
                    cands = [((x0 + x1) / 2, y0 - 0.2), ((x0 + x1) / 2, y1 + 0.2), (x0 - w / 2, (y0 + y1) / 2), (x1 + w / 2, (y0 + y1) / 2),
                             ((x0 + x1) / 2, (y0 + y1) / 2)]
                    i = state.get(ref, 0)
                    state[ref] = i + 1
                    if i < len(cands):
                        r.SetPosition(V(*cands[i]))
                        r.SetTextAngleDegrees(0)
                    else:
                        r.SetLayer(pcbnew.F_Fab)
        print("silk pass %d: %d warnings, %d references moved" % (it, len(viol), len(moved)))
        if not viol or not moved:
            for kind, items in viol[:8]:
                print("  left:", kind, [i[2][:60] for i in items])
            break


if __name__ == "__main__":
    stage, out = sys.argv[1], sys.argv[2]
    {"place": stage_place, "shift": stage_shift, "merge": stage_merge, "polish": stage_polish, "finish": stage_finish}[stage](out)
    sys.stdout.flush()
    os._exit(0)
