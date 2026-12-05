"""ADD_DEC eval: compile + AC 22 points + perf on selected case (5 reps min)."""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"


def sh(c, cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


def evaluate(c, local, binname, case="small_00", reps=5, allcases=True):
    sftp = c.open_sftp()
    sftp.put(local, f"{R}/src/{binname}.cpp")
    sftp.close()
    o = sh(c, f"cd {R} && pkill -9 -f 'bin/adv' ; pkill -9 -f 'bin/adddec' ; true")
    o = sh(c, f"cd {R} && g++ {F} -o bin/{binname} src/{binname}.cpp 2>&1|head -12; ls bin/{binname} 2>/dev/null || echo NOBIN")
    if "NOBIN" in o:
        print("BUILD FAIL", o[:800])
        return None
    res = {"bin": binname}
    if allcases:
        o = sh(c, f"cd {R} && for f in cases_ad/*.in; do n=$(basename $f .in); ./bin/{binname} < $f > /tmp/ad_$n.txt 2>/dev/null; cmp -s /tmp/ad_$n.txt cases_ad/$n.out && echo OK $n || echo BAD $n; done")
        bad = [l.split()[1] for l in o.splitlines() if l.startswith("BAD")]
        ok = len([l for l in o.splitlines() if l.startswith("OK")])
        res["bad"] = bad
        print("AC:", ok, "/22", ("bad=" + ",".join(bad)) if bad else "")
    best = {}
    for i in range(reps):
        o2 = sh(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults,branch-misses,L1-dcache-load-misses -x, -- ./bin/{binname} < cases_ad/{case}.in > /dev/null")
        for l in o2.splitlines():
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
    case = sys.argv[3] if len(sys.argv) > 3 else "small_00"
    reps = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    c = connect()
    evaluate(c, local, binname, case, reps)
    c.close()
