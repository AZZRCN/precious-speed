"""Upload + compile + 24-case AC + perf stat small_00 (3x min).

Usage: python addhex_eval.py <src.cpp> <binname> [--nocases] [--cases small_00,max_max_01]
"""
import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
ALLPROF = ["small_00", "max_max_01", "medium_01", "large_small_00",
           "example_00", "sum_zero_00", "length_ratio_00"]


def evaluate(c, local, binname, check_all=True, profcases=("small_00",), reps=3):
    sftp = c.open_sftp()
    sftp.put(local, f"{R}/src/{binname}.cpp")
    sftp.close()
    rc, o, e = run(c, f"cd {R} && g++ {F} -o bin/{binname} src/{binname}.cpp 2>&1|head -8; ls bin/{binname} 2>/dev/null || echo NOBIN",
                   timeout=900)
    if "NOBIN" in o:
        print("BUILD FAIL", o[:800])
        return None
    res = {"bin": binname}
    if check_all:
        bad = []
        # batch: one shell loop
        cmd = (f"cd {R} && for f in cases/*.in; do n=$(basename $f .in); "
               f"./bin/{binname} < $f > /tmp/o_$n.txt 2>/dev/null; "
               f"cmp -s /tmp/o_$n.txt cases/$n.out && echo \"OK $n\" || echo \"BAD $n\"; done")
        rc, o, e = run(c, cmd, timeout=1800)
        for l in o.splitlines():
            if l.startswith("BAD"):
                bad.append(l.split()[1])
        res["bad"] = bad
        print("AC:", 24 - len(bad), "/24", ("bad=" + ",".join(bad)) if bad else "")
    for case in profcases:
        best = {}
        for i in range(reps):
            rc, o2, e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults,branch-misses,L1-dcache-load-misses -x, -- ./bin/{binname} < cases/{case}.in > /dev/null", timeout=900)
            for l in e2.splitlines():
                p = l.split(",")
                if len(p) >= 3 and p[0].isdigit():
                    best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
        res[case] = best
        print(f"  {case:14s} cyc={best.get('cycles',0)/1e6:7.3f}M "
              f"ins={best.get('instructions',0)/1e6:7.3f}M "
              f"flt={best.get('page-faults',0)} "
              f"brm={best.get('branch-misses',0)} "
              f"l1m={best.get('L1-dcache-load-misses',0)}", flush=True)
    return res


if __name__ == "__main__":
    local = sys.argv[1]
    binname = sys.argv[2]
    reps = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    c = connect()
    evaluate(c, local, binname, True, ("small_00",), reps)
    c.close()
