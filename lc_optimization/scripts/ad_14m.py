import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
import statistics

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'bin/v10' ; true", quiet=True)

CASES = ["carry_chain_00", "carry_chain_01", "carry_chain_02", "carry_chain_03", "example_00",
         "large_00", "large_01", "large_02", "large_small_00", "max_max_00", "max_max_01",
         "max_max_02", "max_max_03", "max_max_04", "max_max_05", "max_max_06", "max_max_07",
         "medium_00", "medium_01", "medium_02", "small_00", "sum_zero_00"]


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


def cyc(case, reps):
    vals = []
    for i in range(reps):
        o = sh(f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/v10 < cases_ad/{case}.in > /dev/null")
        for l in o.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                vals.append(int(p[0]))
    return vals


print("=== key cases: 15 reps ===")
for case in ["small_00", "max_max_03"]:
    v = cyc(case, 15)
    v.sort()
    print("%-12s min=%.3fM median=%.3fM max=%.3fM  (n=%d)" %
          (case, v[0] / 1e6, statistics.median(v) / 1e6, v[-1] / 1e6, len(v)), flush=True)

print("\n=== all 22 cases: 3 reps (min) ===")
over = []
for case in CASES:
    v = cyc(case, 3)
    m = min(v)
    tag = ""
    if m >= 14e6:
        over.append((case, m))
        tag = "  <-- >=14M"
    print("%-16s %7.3fM%s" % (case, m / 1e6, tag), flush=True)
print("\nOVER 14M:", [(n, round(m / 1e6, 2)) for n, m in over])
c.close()
