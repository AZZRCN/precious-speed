import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, R

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v4.cpp", encoding="utf-8").read()
assert "#define KD_QMAX 128" in BASE

c = connect()
def ins(b, case, reps=3):
    bi = 1 << 62
    for i in range(reps):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e instructions -x, -- ./bin/{b} < cases_dh/{case}.in > /dev/null", timeout=900)
        m = re.search(r"(\d+),,instructions", e)
        if m: bi = min(bi, int(m.group(1)))
    return bi

CASES = ["length_ratio_integer_00", "length_ratio_integer_04", "a_max_b_random_02"]
print("=== KD_QMAX 扫描 (instructions, 3 次取最小) ===")
base_ins = {}
for case in CASES:
    base_ins[case] = ins("DIV_HEX_v4", case)
print("baseline(128): " + "  ".join(f"{k.replace('length_ratio_integer_','lri').replace('a_max_b_random_','amax')}={v/1e6:.1f}Mi" for k, v in base_ins.items()))
for kd in [32, 40, 44, 48, 52, 56, 60, 64]:
    s = BASE.replace("#define KD_QMAX 128", f"#define KD_QMAX {kd}")
    tag = f"dh_kd{kd}"
    if not build(c, s, tag):
        print(kd, "BUILD FAIL"); continue
    row = []
    same = True
    for case in CASES:
        v = ins(tag, case)
        row.append(v)
        if v != base_ins[case]: same = False
    print(f"KD_QMAX={kd:3d}: " + "  ".join(f"{v/1e6:7.1f}Mi" for v in row) + ("   [与 128 完全相同]" if same else "   [有差异]"), flush=True)
c.close()
