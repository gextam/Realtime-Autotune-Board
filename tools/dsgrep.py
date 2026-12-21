import re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
fn, ctx, maxhits = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
L = [l.strip() for l in open(fn, encoding="utf-8").read().split("\n")]
for pat in sys.argv[4:]:
    hits = [i for i, l in enumerate(L) if re.search(pat, l, re.I)]
    print("### /%s/ %d hits" % (pat, len(hits)))
    last = -999
    n = 0
    for i in hits:
        if i < last: continue
        print("  @%d: " % i + " | ".join(x for x in L[max(0, i - 1):i + ctx] if x))
        last = i + ctx; n += 1
        if n >= maxhits: break
