import re
def loads(s):
    pos = [0]
    def rd():
        t = s[pos[0]]
        if t in 'is':
            if t == 'i':
                m = re.compile(r'i:(-?\d+);').match(s, pos[0]); pos[0] = m.end(); return int(m.group(1))
            m = re.compile(r's:(\d+):"').match(s, pos[0]); n = int(m.group(1)); st = m.end()
            b = s[st:].encode('utf-8')[:n].decode('utf-8', 'ignore'); pos[0] = st + len(b) + 2; return b
        if t == 'b': m = re.compile(r'b:(\d);').match(s, pos[0]); pos[0] = m.end(); return bool(int(m.group(1)))
        if t == 'N': pos[0] += 2; return None
        if t == 'd': m = re.compile(r'd:([^;]+);').match(s, pos[0]); pos[0] = m.end(); return float(m.group(1))
        if t == 'a':
            m = re.compile(r'a:(\d+):\{').match(s, pos[0]); n = int(m.group(1)); pos[0] = m.end(); out = {}
            for _ in range(n):
                k = rd(); out[k] = rd()
            pos[0] += 1; return out
        raise ValueError(s[pos[0]:pos[0]+20])
    return rd()
