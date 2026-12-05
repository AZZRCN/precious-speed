import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

# 判题机真实编译命令（来自 library-checker-judge/langs/langs.toml）
# 只能把 -march=native 换成 -march=znver3：判题机是 EPYC 7B13(Zen3)，
# 本机是 Intel，若用 native 会编译出 Intel 风味代码，测量就失真了。
FLAGS = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"

c = connect(); R = "/home/azzr/lc"
JOBS = [("o_orig", "orig_addhex"), ("o_v13", "addhex_v13"), ("o_v18", "addhex_v18"), ("o_aus", "aus_addhex")]
for out_b, src_b in JOBS:
    rc, o, e = run(c, f"cd {R} && g++ {FLAGS} -o bin/{out_b} src/{src_b}.cpp 2>/dev/null; ls bin/{out_b} 2>/dev/null || echo NOBIN", timeout=1200)
    print(out_b, "build:", "OK" if "NOBIN" not in o else "FAIL", flush=True)

CASES = ["small_00", "medium_00", "medium_01", "medium_02", "max_max_00", "large_small_00"]
print(f"\n{'case':15s}" + "".join(f"{b:>12s}" for b in ["v13", "v18", "ausp3x", "orig"]))
for case in CASES:
    line = f"{case:15s}"
    for b in ["o_v13", "o_v18", "o_aus", "o_orig"]:
        best = None
        for i in range(3):
            rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases/{case}.in > /dev/null", timeout=900)
            m = re.search(r"(\d+),,cycles", e)
            if m:
                v = int(m.group(1)); best = v if best is None else min(best, v)
        line += f"{best/1e6:11.2f}M"
    print(line, flush=True)
c.close()
