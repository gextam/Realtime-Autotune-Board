import os, sys, pcbnew, collections
from kisym import FPDIR
from circuit import build
d = build()
seen = collections.OrderedDict()
for p in d.parts.values():
    seen.setdefault(p.fp, []).append(p.ref)
b = pcbnew.CreateEmptyBoard()
t = lambda v: pcbnew.ToMM(v)
for fp, refs in seen.items():
    lib, name = fp.split(":")
    f = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)
    b.Add(f)
    xs, ys = [], []
    for g in f.GraphicalItems():
        if g.GetLayer() == pcbnew.F_CrtYd:
            bb = g.GetBoundingBox()
            xs += [t(bb.GetLeft()), t(bb.GetRight())]; ys += [t(bb.GetTop()), t(bb.GetBottom())]
    if not xs:
        for q in f.Pads():
            bb = q.GetBoundingBox()
            xs += [t(bb.GetLeft()), t(bb.GetRight())]; ys += [t(bb.GetTop()), t(bb.GetBottom())]
    pads = ["%s(%.2f,%.2f)" % (q.GetNumber(), t(q.GetPosition().x), t(q.GetPosition().y)) for q in f.Pads()]
    print("%-50s x[%6.2f,%6.2f] y[%6.2f,%6.2f] n=%d %s" % (name[:50], min(xs), max(xs), min(ys), max(ys), len(refs), " ".join(pads[:4])), flush=True)
sys.stdout.flush(); os._exit(0)
