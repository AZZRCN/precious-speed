import re, sys
for f in sys.argv[1:]:
    lines = open(f).read().splitlines()
    cur = None
    stat = {}
    for ln in lines:
        m = re.match(r'^(_Z[\w.]+):', ln)
        if m:
            cur = m.group(1)
        if cur and ('bf2Fwd' in cur or 'bf2Inv' in cur):
            s = stat.setdefault(cur, [0, 0, 0])
            if re.match(r'^\s+[a-z]', ln):
                s[0] += 1
                if '(%rsp)' in ln or '(%rbp)' in ln:
                    s[1] += 1
                if re.search(r'\bv(unpck|perm|permil)', ln):
                    s[2] += 1
    print('==', f)
    for k, v in sorted(stat.items()):
        print(f'  {k[:60]:60s} ins={v[0]:5d} stack={v[1]:4d} shuffle={v[2]:4d}')
