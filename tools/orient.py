import os, sys, pcbnew
from kisym import FPDIR
mm = pcbnew.FromMM
b = pcbnew.CreateEmptyBoard()
items = [("Connector_BarrelJack:BarrelJack_CUI_PJ-102AH_Horizontal", 15, 30), ("Connector_Audio:Jack_XLR_Neutrik_NC3FAAH_Horizontal", 45, 30),
         ("Connector_Audio:Jack_XLR_Neutrik_NC3MAAH_Horizontal", 80, 30), ("Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", 110, 30),
         ("Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm", 15, 65), ("Relay_THT:Relay_DPDT_Omron_G6K-2P", 45, 60),
         ("Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical", 70, 65), ("Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", 90, 65), ("LED_THT:LED_D3.0mm", 105, 65)]
for i, (fp, x, y) in enumerate(items):
    lib, name = fp.split(":")
    f = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)
    f.SetReference("X%d" % i); f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); b.Add(f)
    # origin marker
    c = pcbnew.PCB_SHAPE(b); c.SetShape(pcbnew.SHAPE_T_CIRCLE); c.SetCenter(pcbnew.VECTOR2I(mm(x), mm(y))); c.SetEnd(pcbnew.VECTOR2I(mm(x + 0.6), mm(y)))
    c.SetLayer(pcbnew.F_SilkS); c.SetWidth(mm(0.3)); b.Add(c)
pts = [(0, 0), (130, 0), (130, 85), (0, 85)]
for i in range(4):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(mm(pts[i][0]), mm(pts[i][1]))); s.SetEnd(pcbnew.VECTOR2I(mm(pts[(i+1) % 4][0]), mm(pts[(i+1) % 4][1])))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); b.Add(s)
pcbnew.SaveBoard(sys.argv[1], b); sys.stdout.flush(); os._exit(0)
