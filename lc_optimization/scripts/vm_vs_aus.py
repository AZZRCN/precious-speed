import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

PAIRS = [
    ("ADD_HEX", "addhex_v13", "aus_addhex", "cases", ["small_00", "large_small_00", "max_max_00"]),
    ("MUL_HEX", "mulhex_mmap", "aus_mulhex", "cases_mh", ["fft_killer_00", "max_max_00", "small_00"]),
    ("DIV_HEX", "dh_ll11", "aus_divhex", "cases_dh", ["length_ratio_integer_00", "a_max_b_random_02", "small_00"]),
]
c = connect(); R = "/home/azzr/lc"
for tag, mine, his, cdir, cases in PAIRS:
    print(f"== {tag}")
    for case in cases:
        row = {}
        for b in (mine, his):
            best = None
            for i in range(3):
                rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < {cdir}/{case}.in > /dev/null", timeout=900)
                m = __import__("re").search(r"(\d+),,cycles", e)
                if m:
                    v = int(m.group(1)); best = v if best is None else min(best, v)
            row[b] = best
        a, h = row[mine], row[his]
        r = (h / a) if a and h else 0
        print(f"  {case:26s} ours={a/1e6:7.2f}M  ausp3x={h/1e6:7.2f}M  ratio(his/ours)={r:.3f}", flush=True)
c.close()
