import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
print("ses", pcbnew.ImportSpecctraSES(b, sys.argv[2]))
print("tracks", len(b.GetTracks()))
f = pcbnew.ZONE_FILLER(b); f.Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[3], b)
