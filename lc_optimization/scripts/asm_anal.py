import re
src = open("/tmp/md.s", encoding="utf-8", errors="replace").read().splitlines()
funcs = [(i, l[:-1]) for i, l in enumerate(src)
         if re.match(r"^_ZN6detail15TransformHelper12(dif|dit)Recursive", l)]
print("functions:", [(i + 1, n[:45]) for i, n in funcs])
for k, (a, name) in enumerate(funcs):
    b = funcs[k + 1][0] if k + 1 < len(funcs) else len(src)
    body = src[a:b]
    labels = {}
    for idx, l in enumerate(body):
        m = re.match(r"^(\.L\d+):", l)
        if m:
            labels[m.group(1)] = idx
    loops = []
    for idx, l in enumerate(body):
        m = re.search(r"\b(j\w+)\s+(\.L\d+)", l)
        if m and m.group(2) in labels and labels[m.group(2)] < idx:
            loops.append((labels[m.group(2)], idx, m.group(2)))
    if not loops:
        print("### " + name[:50] + ": no inner loop")
        continue

    def sc(lp):
        t = "\n".join(body[lp[0]:lp[1] + 1])
        return len(re.findall(r"v(add|sub|mul|fmadd|fmsub)(pd|sd)", t))

    loops.sort(key=sc, reverse=True)
    s, e, lab = loops[0]
    loop = body[s:e + 1]
    txt = "\n".join(loop)
    rsp = len(re.findall(r"\(%rsp\)|\(%rbp\)", txt))
    bcast = len(re.findall(r"vbroadcastsd|vmovd|vmovq", txt))
    lea = len(re.findall(r"\blea\b|\baddq\b|\bsubq\b", txt))
    arith = len(re.findall(r"v(add|sub|mul|fmadd|fmsub)(pd|sd)", txt))
    vmov = len(re.findall(r"vmov", txt))
    n = len([l for l in loop if l.strip() and not l.strip().startswith((".", "#"))])
    print("### " + name[:55])
    print("  loop %s lines %d-%d insns=%d" % (lab, s + 1, e + 1, n))
    print("  FP_arith=%d vmov=%d SPILL(rsp/rbp)=%d CONST_remat=%d ADDR(lea/addq/subq)=%d"
          % (arith, vmov, rsp, bcast, lea))
    print("  addr%%=%.1f  FP%%=%.1f" % (lea * 100.0 / max(n, 1), arith * 100.0 / max(n, 1)))
    print("  --- body (first 24) ---")
    for l in loop[:24]:
        print("   " + l.rstrip()[:110])
