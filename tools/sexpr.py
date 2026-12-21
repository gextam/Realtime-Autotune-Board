"""Minimal S-expression reader/writer for KiCad files."""
import re

class Sym(str):
    """Bare (unquoted) atom."""
    pass

_tok = re.compile(r'''\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))''', re.S)

def parse(text, pos=0):
    """Parse one s-expression starting at pos; returns (obj, newpos)."""
    stack = []
    cur = None
    while True:
        m = _tok.match(text, pos)
        if not m:
            raise ValueError("unexpected end at %d" % pos)
        pos = m.end()
        if m.group(1):
            new = []
            if cur is not None:
                cur.append(new)
                stack.append(cur)
            cur = new
        elif m.group(2):
            if not stack:
                return cur, pos
            cur = stack.pop()
        elif m.group(3) is not None:
            s = m.group(3).replace('\\"', '"').replace('\\n', '\n').replace('\\\\', '\\')
            cur.append(s)
        else:
            cur.append(Sym(m.group(4)))

def find_block(text, start):
    """Return end index (exclusive) of balanced block starting at text[start]=='('."""
    depth = 0
    i = start
    n = len(text)
    instr = False
    while i < n:
        c = text[i]
        if instr:
            if c == '\\':
                i += 1
            elif c == '"':
                instr = False
        else:
            if c == '"':
                instr = True
            elif c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    raise ValueError("unbalanced")

def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'

def dump(o, indent=0):
    """Serialize nested lists back to s-expression text."""
    if isinstance(o, list):
        simple = all(not isinstance(x, list) for x in o)
        if simple:
            return '(' + ' '.join(dump(x) for x in o) + ')'
        pad = '\t' * (indent + 1)
        out = '(' + dump(o[0])
        for x in o[1:]:
            if isinstance(x, list):
                out += '\n' + pad + dump(x, indent + 1)
            else:
                out += ' ' + dump(x)
        out += '\n' + '\t' * indent + ')'
        return out
    if isinstance(o, Sym):
        return str(o)
    if isinstance(o, str):
        return q(o)
    if isinstance(o, float):
        s = ('%.4f' % o).rstrip('0').rstrip('.')
        return s if s not in ('', '-0') else '0'
    return str(o)

def get(lst, key):
    for x in lst:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None

def getall(lst, key):
    return [x for x in lst if isinstance(x, list) and x and x[0] == key]
