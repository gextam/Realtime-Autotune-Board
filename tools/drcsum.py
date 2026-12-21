import re, sys, collections
t = open(sys.argv[1], encoding="utf-8").read()
blocks = re.split(r"\n(?=\[)", t)
kinds = collections.Counter(b.split("]")[0][1:] for b in blocks if b.startswith("["))
print(dict(kinds))
c = collections.Counter()
for b in blocks:
    if b.startswith("[unconnected_items]"):
        nets = re.findall(r"(?:Pad|Track|Via|Zone)[^\n]*?\[([^\]]+)\]", b)
        c[nets[0] if nets else "?"] += 1
print("unconnected:", sum(c.values()), c.most_common(60))
show = set(sys.argv[2:])
seen = collections.Counter()
for b in blocks:
    k = b.split("]")[0][1:]
    if k in show and seen[k] < 6:
        seen[k] += 1
        print(b[:400].replace("\n", " | "))
