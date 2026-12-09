import re, json, sys, collections
SQL = 'mtb-2013-08-21.sql'
WANT = {'mt_posts','mt_terms','mt_term_taxonomy','mt_term_relationships','mt_postmeta',
        'mt_ngg_pictures','mt_ngg_gallery','mt_ngg_album','mt_comments','mt_options'}

def cols_for(text):
    out = {}
    for m in re.finditer(r'CREATE TABLE `(\w+)` \((.*?)\n\) ENGINE', text, re.S):
        cols = re.findall(r'^\s+`(\w+)`', m.group(2), re.M)
        out[m.group(1)] = cols
    return out

ESC = {'n':'\n','r':'\r','t':'\t','0':'\0','Z':'\x1a','b':'\b'}
def parse_values(s, i):
    """parse '(..),(..);' starting at s[i]=='(' ; yield rows"""
    n = len(s)
    rows = []
    while i < n:
        while i < n and s[i] in ' \n\r,': i += 1
        if i >= n or s[i] == ';': break
        assert s[i] == '(', s[i-20:i+20]
        i += 1
        row = []
        while True:
            c = s[i]
            if c == "'":
                i += 1
                buf = []
                while True:
                    j = i
                    while s[j] not in "\\'": j += 1
                    buf.append(s[i:j])
                    if s[j] == "'":
                        if s[j+1:j+2] == "'":
                            buf.append("'"); i = j + 2; continue
                        i = j + 1; break
                    e = s[j+1]
                    buf.append(ESC.get(e, e)); i = j + 2
                row.append(''.join(buf))
            else:
                j = i
                while s[j] not in ',)': j += 1
                tok = s[i:j]
                row.append(None if tok == 'NULL' else tok)
                i = j
            if s[i] == ',': i += 1; continue
            if s[i] == ')': i += 1; break
        rows.append(row)
    return rows, i

def main():
    text = open(SQL, encoding='utf-8', errors='replace').read()
    cols = cols_for(text)
    data = collections.defaultdict(list)
    for m in re.finditer(r'^INSERT INTO `(\w+)` VALUES ', text, re.M):
        t = m.group(1)
        if t not in WANT: continue
        rows, _ = parse_values(text, m.end())
        for r in rows:
            data[t].append(dict(zip(cols[t], r)))
    json.dump(data, open('/home/claude/build/dump.json','w'), ensure_ascii=False)
    for t,v in data.items(): print(t, len(v))
main()
