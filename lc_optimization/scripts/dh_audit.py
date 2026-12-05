import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, R

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v4.cpp", encoding="utf-8").read()
c = connect()

def ins(b, case, reps=3):
    bi = 1 << 62
    for i in range(reps):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e instructions -x, -- ./bin/{b} < cases_dh/{case}.in > /dev/null", timeout=900)
        m = re.search(r"(\d+),,instructions", e)
        if m: bi = min(bi, int(m.group(1)))
    return bi

# ---------- (1) KD_QMAX=1 的决定性验证: 若 [1,128] 全区间无影响, 则应与 128 完全逐位相同 ---
print("=== (1) KD_QMAX=1 vs 128 (instruction 应完全相同) ===")
s1 = BASE.replace("#define KD_QMAX 128", "#define KD_QMAX 1")
build(c, s1, "dh_kd1")
CASES = ["length_ratio_integer_00", "length_ratio_integer_04", "a_max_b_random_02"]
for case in CASES:
    a = ins("DIV_HEX_v4", case); b = ins("dh_kd1", case)
    print(f"  {case:26s} 128={a:,d}  1={b:,d}  diff={b-a:+d}")
# 输出也逐字节比
for case in ["length_ratio_integer_00", "large_00", "max_00"]:
    rc, o, e = run(c, f"cd {R} && ./bin/dh_kd1 < cases_dh/{case}.in > /tmp/k1.txt 2>/dev/null; cmp -s /tmp/k1.txt cases_dh/{case}.out && echo SAME || echo DIFF", timeout=900)
    print(f"  {case:26s} {o.strip().splitlines()[-1] if o.strip() else '?'}")

# ---------- (2) 冷路径发现: bz01/bz03 走 newton_divide (mul_fft 变量式), 若强制 BZ 会怎样? ----------
print()
print("=== (2) 冷路径: burnikel_ziegler_bound_01/03 强制 BZ (BZALL=1) ===")
for case in ["burnikel_ziegler_bound_01", "burnikel_ziegler_bound_03", "burnikel_ziegler_bound_00"]:
    a = ins("DIV_HEX_v4", case)
    vals = []
    for i in range(3):
        rc, o, e = run(c, f"cd {R} && BZALL=1 taskset -c 0 perf stat -e instructions -x, -- ./bin/DIV_HEX_v4 < cases_dh/{case}.in > /dev/null", timeout=900)
        m = re.search(r"(\d+),,instructions", e)
        if m: vals.append(int(m.group(1)))
    b = min(vals) if vals else 0
    print(f"  {case:28s} default={a/1e6:7.1f}Mi  BZALL=1={b/1e6:7.1f}Mi  ({(b/a-1)*100:+.1f}%)")

# ---------- (3) 硬门槛: 28 点 AC + balanced 双最坏族 ----------
print()
print("=== (3) v4 硬门槛复验 ===")
rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in'))
bad = check(c, "DIV_HEX_v4", cases)
print(f"  28 点 AC: {len(cases)-len(bad)}/{len(cases)}  bad={bad}")

def worst_hex(nhex, k, minus=False):
    Dg = (nhex * 4 + k - 1) // k
    base = (1 << (k * Dg)) - 1
    d = (1 << (k - 1)) - (1 if minus else 0)
    N = (base // ((1 << k) - 1)) * d
    return format(N, "x").zfill(nhex)

specs = []
for k in (14, 16, 17, 18):
    for (la, lb) in [(1066666, 533333), (1200000, 400000), (40000, 20000)]:
        specs.append((worst_hex(la, k, False), worst_hex(lb, k, False)))
        specs.append((worst_hex(la, k, True), worst_hex(lb, k, True)))
lines = [str(len(specs))] + [a + " " + b for a, b in specs]
open(r"D:\lc_bench\worst2.in", "w").write("\n".join(lines) + "\n")
sftp = c.open_sftp(); sftp.put(r"D:\lc_bench\worst2.in", f"{R}/rb/worst2.in"); sftp.close()
outs = {}
for b in ["DIV_HEX_v4", "final_v3safe"]:
    rc, o, e = run(c, f"cd {R} && timeout 240 ./bin/{b} < rb/worst2.in > /tmp/w_{b}.txt 2>/dev/null; md5sum /tmp/w_{b}.txt | cut -c1-12", timeout=600)
    outs[b] = o.strip()
print(f"  balanced 双最坏族({len(specs)} queries): v4={outs['DIV_HEX_v4']} ref(v3safe)={outs['final_v3safe']} -> {'PASS' if outs['DIV_HEX_v4']==outs['final_v3safe'] else 'FAIL'}")
c.close()
