"""Batch: upload several cpp, compile, AC-check the 24 cases, perf small_00 3x. """
import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
files = sys.argv[1:]  # pairs name=localpath


def sh(c, cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


c = connect()
items = []
for f in files:
    name, local = f.split("=", 1)
    sftp = c.open_sftp(); sftp.put(local, f"{R}/src/{name}.cpp"); sftp.close()
    o = sh(c, f"cd {R} && g++ {F} -o bin/{name} src/{name}.cpp 2>&1|head -5; ls bin/{name} 2>/dev/null || echo NOBIN")
    if "NOBIN" in o:
        print(name, "BUILD FAIL", o[:400]); continue
    o = sh(c, f"cd {R} && for f in cases/*.in; do n=$(basename $f .in); ./bin/{name} < $f > /tmp/o_$n.txt 2>/dev/null; cmp -s /tmp/o_$n.txt cases/$n.out || echo BAD $n; done")
    bad = [l.split()[1] for l in o.splitlines() if l.startswith("BAD")]
    best = {}
    for i in range(3):
        o2 = sh(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults,branch-misses,L1-dcache-load-misses -x, -- ./bin/{name} < cases/small_00.in > /dev/null")
        for l in o2.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print(f"{name:6s} bad={bad} cyc={best.get('cycles',0)/1e6:7.3f}M ins={best.get('instructions',0)/1e6:7.3f}M "
          f"flt={best.get('page-faults',0)} brm={best.get('branch-misses',0)} l1m={best.get('L1-dcache-load-misses',0)}", flush=True)
c.close()
