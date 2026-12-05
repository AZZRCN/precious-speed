import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
put(c, r"E:\lc_boost\work\adddec_v14.cpp", f"{R}/src/v14.cpp")
run(c, "pkill -9 -f 'bin/v14' ; true", quiet=True)
print(run(c, f"cd {R} && rm -f bin/v14; g++ {F} -o bin/v14 src/v14.cpp 2>&1|head -4; ls bin/v14", timeout=900)[1])
o = run(c, f"cd {R} && n=0; bad=0; for f in cases_ad/*.in; do t=$(basename $f .in); ./bin/v14 < $f > /tmp/q.txt 2>/dev/null; if cmp -s /tmp/q.txt cases_ad/$t.out; then n=$((n+1)); else bad=$((bad+1)); echo BAD $t; fi; done; echo AC=$n/$((n+bad))", timeout=1800)[1]
print(o[-300:])
for case in ["small_00", "max_max_00", "max_max_03", "large_00", "large_small_00", "medium_00", "carry_chain_00"]:
    row = "%-16s" % case
    for b in ["v10", "v14"]:
        best = {}
        for i in range(5 if case in ("small_00", "max_max_03") else 3):
            rc, o2, e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases_ad/{case}.in > /dev/null", timeout=900, quiet=True)
            for l in e2.splitlines():
                p = l.split(",")
                if len(p) >= 3 and p[0].isdigit():
                    best['cyc'] = min(best.get('cyc', 1 << 62), int(p[0]))
        row += "  %s:%7.2fM" % (b, best.get('cyc', 0) / 1e6)
    print(row, flush=True)
c.close()
