import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v28.cpp", f"{R}/src/addhex_v28.cpp"); sftp.close()
rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/v28 src/addhex_v28.cpp 2>&1|head -6; ls bin/v28 2>/dev/null || echo NOBIN", timeout=900)
if "NOBIN" in o: print("FAIL", o[:600]); raise SystemExit
bad=[]
for case in ["small_00","example_00","max_max_01","medium_01","carry_chain_01","sum_zero_00","large_00"]:
    rc,o2,e2 = run(c, f"cd {R} && ./bin/v28 < cases/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases/{case}.out && echo OK || echo BAD", timeout=900)
    if o2.strip().splitlines()[-1]!="OK": bad.append(case)
print("bad:", bad)
for b in ["v26","v28"]:
    best={}
    for i in range(5):
        rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,branch-misses -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=900)
        for l in e2.splitlines():
            p=l.split(",")
            if len(p)>=3 and p[0].isdigit(): best[p[2]]=min(best.get(p[2],1<<62),int(p[0]))
    print(f"{b:6s} cyc={best.get('cycles',0)/1e6:6.2f}M ins={best.get('instructions',0)/1e6:6.2f}M bm={best.get('branch-misses',0)}", flush=True)
c.close()
