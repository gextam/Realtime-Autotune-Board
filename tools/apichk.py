import os, sys, pcbnew
b = pcbnew.CreateEmptyBoard()
ds = b.GetDesignSettings()
ns = ds.m_NetSettings
print([m for m in dir(ns) if not m.startswith("_")])
print([m for m in dir(pcbnew.NETCLASS) if m.startswith("Set")])
print([m for m in dir(ds) if "Clearance" in m or "Via" in m or "Track" in m or "Hole" in m][:60])
print([m for m in dir(pcbnew.FOOTPRINT) if "Field" in m or "DNP" in m or "Attrib" in m or "Courtyard" in m])
print([m for m in dir(pcbnew.ZONE) if m.startswith("Set")])
print([m for m in dir(pcbnew) if "ISLAND" in m or "ZONE_CONNECTION" in m or m.startswith("FP_")])
sys.stdout.flush(); os._exit(0)
