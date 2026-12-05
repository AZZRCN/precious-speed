import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
ANALYZER = r'''
import re, sys
src = open("/tmp/md.s", encoding="utf-8", errors="replace").read().splitlines()
# 函数边界
funcs = [(i, l[:-1]) for i, l in enumerate(src) if re.match(r"^_ZN6detail15TransformHelper1[0-9]?(dif|dit)Recursive", l)]
if not funcs:
    funcs = [(i, l[:-1]) for i, l in enumerate(src) if re.match(r"^_ZN6detail15TransformHelper", l)]
print("找到函数:", [(i+1, n[:60]) for i, n in funcs])
bounds = []
for k, (i, n) in enumerate(funcs):
    j = funcs[k+1][0] if k+1 < len(funcs) else len(src)
    bounds.append((i, j, n))
for a, b, name in bounds:
    body = src[a:b]
    # 收集标签位置与跳转
    labels = {}
    for idx, l in enumerate(body):
        m = re.match(r"^(\.L\d+):", l)
        if m:
            labels[m.group(1)] = idx
    # 找 back-edge: jXX .Llabel 且 target < 当前
    loops = []
    for idx, l in enumerate(body):
        m = re.search(r"\b(j\w+)\s+(\.L\d+)", l)
        if m and m.group(2) in labels and labels[m.group(2)] < idx:
            loops.append((labels[m.group(2)], idx, m.group(2)))
    if not loops:
        print(f"\n### {name[:60]}: 无内层循环(可能是叶子)")
        continue
    def score(lp):
        s, e, _ = lp
        t = "\n".join(body[s:e+1])
        return len(re.findall(r"vf(add|sub|madd|msub|nmadd|nmsub)pd|v(add|sub|mul|fmadd|fmsub)", t))
    loops.sort(key=score, reverse=True)
    s, e, lab = loops[0]
    loop = body[s:e+1]
    txt = "\n".join(loop)
    n_mem_rsp = len(re.findall(r"\(%rsp\)|\(%rbp\)", txt))
    n_bcast = len(re.findall(r"vbroadcastsd|vmovd\b|vmovq|vbroadcastss", txt))
    n_lea = len(re.findall(r"\blea\b|\baddq\b|\bsubq\b", txt))
    n_arith = len(re.findall(r"vf(add|sub|madd|msub|nmadd|nmsub)pd|v(add|sub|mul)pd|vmulpd", txt))
    n_vmov = len(re.findall(r"vmov", txt))
    n_ins = len([l for l in loop if l.strip() and not l.strip().startswith(".") and not l.strip().startswith("#")])
    print(f"\n### {name[:70]}")
    print(f"  最内层循环 {lab} : 行 {s+1}-{e+1}, 指令数 {n_ins}")
    print(f"  FP算术={n_arith}  访存(vmov*)={n_vmov}  (**%rsp/%rbp spill={n_mem_rsp}**)  "
          f"常量重物化={n_bcast}  地址计算(lea/addq/subq)={n_lea}")
    print(f"  地址计算占比 = {n_lea/max(n_ins,1)*100:.1f}%   FP占比 = {n_arith/max(n_ins,1)*100:.1f}%")
    print("  --- 循环体前 26 行 ---")
    for l in loop[:26]:
        print("   ", l.rstrip()[:120])
'''
put(c, "\n".join(ANALYZER.splitlines()), f"{R}/asm_anal.py")
rc, o, e = run(c, f"cd {R} && python3 asm_anal.py 2>&1 | head -90")
print(o[:4000])
c.close()
