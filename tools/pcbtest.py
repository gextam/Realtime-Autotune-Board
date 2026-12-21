"""Small board to learn the KiCad 10 scripting + Freerouting round trip (plane handling)."""
import sys, os, pcbnew
from kisym import FPDIR
out = sys.argv[1]
mm = pcbnew.FromMM
b = pcbnew.CreateEmptyBoard()
b.SetCopperLayerCount(4)
b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
nets = {}
def net(n):
    if n not in nets:
        ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni
    return nets[n]
def place(ref, fp, x, y, rot, conn):
    lib, name = fp.split(":")
    f = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)
    f.SetReference(ref); f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); f.SetOrientationDegrees(rot)
    b.Add(f)
    for p in f.Pads():
        if p.GetNumber() in conn: p.SetNet(net(conn[p.GetNumber()]))
    return f
place("U1", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", 10, 10, 0, {"1": "A", "2": "B", "3": "C", "4": "GND", "5": "D", "6": "E", "7": "F", "8": "+5VA"})
place("U2", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", 22, 10, 0, {"1": "F", "2": "E", "3": "D", "4": "GND", "5": "C", "6": "B", "7": "A", "8": "+5VA"})
place("C1", "Capacitor_SMD:C_0603_1608Metric", 10, 4, 0, {"1": "+5VA", "2": "GND"})
place("C2", "Capacitor_SMD:C_0603_1608Metric", 22, 4, 0, {"1": "+5VA", "2": "GND"})
place("J1", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", 3, 5, 0, {"1": "GND", "2": "+5VA", "3": "A", "4": "B"})
pts = [(0, 0), (30, 0), (30, 20), (0, 20)]
for i in range(4):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(mm(pts[i][0]), mm(pts[i][1]))); s.SetEnd(pcbnew.VECTOR2I(mm(pts[(i+1) % 4][0]), mm(pts[(i+1) % 4][1])))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); b.Add(s)
def zone(netname, layer):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net(netname))
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(mm(x), mm(y))
    z.SetMinThickness(mm(0.2)); b.Add(z); return z
zone("GND", pcbnew.In1_Cu); zone("+5VA", pcbnew.In2_Cu)
pcbnew.SaveBoard(os.path.join(out, "t.kicad_pcb"), b)
print("dsn", pcbnew.ExportSpecctraDSN(b, os.path.join(out, "t.dsn")))
