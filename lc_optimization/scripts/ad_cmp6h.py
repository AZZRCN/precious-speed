import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


for case in ["small_00", "max_max_00", "max_max_01", "large_00", "large_small_00", "medium_00", "sum_zero_00", "carry_chain_00"]:
    row = "%-16s" % case
    for b in ["v5final", "v6h"]:
        best = {}
        for i in range(5 if case == "small_00" else 3):
            o = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/{b} < cases_ad/{case}.in > /dev/null")
            for l in o.splitlines():
                p = l.split(",")
                if len(p) >= 3 and p[0].isdigit():
                    best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
        row += "  %s:%7.3fM/%5.1fM/%4d" % (b, best.get('cycles', 0) / 1e6, best.get('instructions', 0) / 1e6, best.get('page-faults', 0))
    print(row, flush=True)
c.close()
