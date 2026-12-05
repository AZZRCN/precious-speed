import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\deliver\ADD_HEX_probe.cpp", f"{R}/src/probe.cpp"); sftp.close()
rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/probe src/probe.cpp 2>&1|head -5; ls bin/probe 2>/dev/null || echo NOBIN", timeout=600)
if "NOBIN" in o: print("FAIL", o[:400]); raise SystemExit
# sanity: runs, wrong output, and time it
rc,o,e = run(c, f"cd {R} && ./bin/probe < cases/small_00.in > /tmp/p.txt; echo rc=$?; ls -l /tmp/p.txt", timeout=600)
print(o.strip())
for b in ["probe","v26"]:
    best={}
    for i in range(5):
        rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=600)
        for l in e2.splitlines():
            p=l.split(",")
            if len(p)>=3 and p[0].isdigit(): best[p[2]]=min(best.get(p[2],1<<62),int(p[0]))
    print(f"{b:6s} cyc={best.get('cycles',0)/1e6:6.2f}M ins={best.get('instructions',0)/1e6:6.2f}M flt={best.get('page-faults',0)}", flush=True)
c.close()
