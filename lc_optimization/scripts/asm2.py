import re, sys
for f, fn in [('/tmp/b0.s', 'bf2Fwd_i'), ('/tmp/b1.s', 'bf2Fwd_r')]:
    lines = open(f).read().splitlines()
    start = None
    for i, l in enumerate(lines):
        if fn in l and l.rstrip().endswith(':'):
            start = i
            break
    if start is None:
        print(f, fn, 'NOT FOUND'); continue
    body = []
    for l in lines[start + 1:]:
        s = l.strip()
        if s.startswith('.size') or s.startswith('.cfi_endproc'):
            break
        if re.match(r'^[a-z]', s):
            body.append(s)
    stk = [b for b in body if '(%rsp)' in b or '(%rbp)' in b]
    shuf = [b for b in body if re.search(r'\bv(unpck|perm|permil)', b)]
    ymm = [b for b in body if '%ymm' in b]
    print(f'{f} {fn}: ins={len(body)} stack={len(stk)} shuffle={len(shuf)} ymm_ops={len(ymm)}')
    if stk:
        print('   stack sample:', stk[:4])
