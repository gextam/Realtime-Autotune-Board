import os, sys
from circuit import build
d = build()
print(' | '.join('%s=%s[%s]' % (p.ref, p.value, ','.join(sorted(set(n for n in p.nets.values() if n and n != 'GND')))[:28]) for p in d.parts.values() if not p.near), flush=True)
os._exit(0)
