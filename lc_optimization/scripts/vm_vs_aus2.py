import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect(); R = "/home/azzr/lc"
# rebuild Ausp3x with AVX2 enabled at command line (his code is #ifdef __AVX2__ gated)
for n in ["aus_addhex", "aus_mulhex", "aus_divhex"]:
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -mavx2 -mfma -mbmi -mbmi2 -mlzcnt -mpopcnt -o bin/{n}_avx src/{n}.cpp 2>/dev/null; ls bin/{n}_avx 2>/dev/null || echo NOBIN", timeout=1800)
    print(n, "avx-build:", "OK" if "NOBIN" not in out else "FAIL", flush=True)

PAIRS = [
    ("ADD_HEX", "addhex_v13", "aus_addhex_avx", "cases", ["small_00", "large_small_00", "max_max_00"]),
    ("MUL_HEX", "mulhex_mmap", "aus_mulhex_avx", "cases_mh", ["fft_killer_00", "max_max_00", "small_00"]),
    ("DIV_HEX", "dh_ll11", "aus_divhex_avx", "cases_dh", ["length_ratio_integer_00", "a_max_b_random_02", "small_00"]),
]
for tag, mine, his, cdir, cases in PAIRS:
    print(f"== {tag}")
    for case in cases:
        row = {}
        for b in (mine, his):
            best = None
            for i in range(3):
                rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < {cdir}/{case}.in > /dev/null", timeout=900)
                m = re.search(r"(\d+),,cycles", e)
                if m:
                    v = int(m.group(1)); best = v if best is None else min(best, v)
            row[b] = best
        a, h = row[mine], row[his]
        print(f"  {case:26s} ours={a/1e6:7.2f}M  ausp3x={h/1e6:7.2f}M  ratio(his/ours)={h/a:.3f}", flush=True)
c.close()
