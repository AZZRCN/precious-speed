import sys, collections, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
# 1) 找到符号
print(run(c, f"cd {R} && nm -C bin/dd_base | grep -i absSubMul1 | head -6")[1].strip()[:600])
code = r'''
import subprocess, re, collections, sys
out = subprocess.run(["objdump","-d","--no-show-raw-insn","/home/azzr/lc/bin/dd_base"],
                     capture_output=True, text=True).stdout.splitlines()
# 按符号切块
funcs = []
cur = None
for l in out:
    m = re.match(r"^[0-9a-f]+ <(.+)>:$", l)
    if m:
        cur = [m.group(1), []]
        funcs.append(cur)
    elif cur is not None and re.match(r"^\s+[0-9a-f]+:", l):
        cur[1].append(l.split("\t")[-1].strip())
cats = {
 "mem_vmovdqu": r"^vmovdqu", "mem_vmovdqa": r"^vmovdqa", "mem_other": r"^vmov",
 "shift": r"^vps(rl|ll|ra)q|^vpsrlw|^vpsllw",
 "mul": r"^vpmull|^vpmuludq|^vpmulhw|^imul",
 "pack/perm": r"^vpackus|^vpermq|^vpalignr|^vinserti|^vextracti|^vperm2i|^vpunpck",
 "cmp": r"^vpcmpeq|^vpcmpgt",
 "movmsk": r"^vpmovmskb", "pext": r"^pext",
 "arith_v": r"^vpadd|^vpsub|^vpxor|^vpand",
 "scalar": r"^(add|sub|cmp|xor|and|or|mov|lea|test|shr|shl|sar|neg|not|inc|dec)",
 "spill_rsp": r"\(%rsp\)", "spill_rbp": r"\(%rbp\)", "call": r"^call", "jmp/jcc": r"^j",
}
tot_all = 0
print(f"{'function':52s} {'instrs':>7s}  breakdown")
for name, body in funcs:
    if "absSubMul1" not in name:
        continue
    n = len(body)
    tot_all += n
    cnt = collections.Counter()
    for ins in body:
        for k, pat in cats.items():
            if re.search(pat, ins):
                cnt[k] += 1
                break
        else:
            cnt["other"] += 1
    short = re.sub(r"\(.*?\)", "", name)[:50]
    top = " ".join(f"{k}={v}" for k, v in cnt.most_common(9))
    print(f"{short:52s} {n:7d}  {top}")
    if "PADDED" in name or "true" in name:
        pass
print()
# 汇总两个版本
for name, body in funcs:
    if "absSubMul1" not in name:
        continue
    n = len(body)
    rsp = sum(1 for i in body if "(%rsp)" in i)
    rbp = sum(1 for i in body if "(%rbp)" in i)
    scal = sum(1 for i in body if re.match(r"^(add|sub|cmp|xor|and|or|mov|lea|test|shr|shl|sar|neg|not|inc|dec|pext|imul)\b", i))
    vec = sum(1 for i in body if i.startswith("v"))
    print(f"  {name[:60]}: instrs={n}  spill(rsp)={rsp} spill(rbp)={rbp}  "
          f"scalar={scal} ({scal*100.0/n:.0f}%)  vector={vec} ({vec*100.0/n:.0f}%)")
'''
open(r"E:\lc_boost\work\dism.py", "w", encoding="utf-8").write(code)
from vm import put
put(c, r"E:\lc_boost\work\dism.py", f"{R}/dism.py")
print(run(c, f"cd {R} && python3 dism.py 2>&1 | head -40")[1][:2500])
c.close()
