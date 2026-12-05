import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v24.cpp", f"{R}/src/addhex_v24.cpp"); sftp.close()
rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/v24 src/addhex_v24.cpp 2>&1|head -8; ls bin/v24 2>/dev/null || echo NOBIN", timeout=900)
if "NOBIN" in o: print("BUILD FAIL"); print(o[:1500]); raise SystemExit
bad=[]
for case in ["small_00","medium_01","large_00","max_max_07","example_00","carry_chain_01","sum_zero_00"]:
    rc,o2,e2 = run(c, f"cd {R} && ./bin/v24 < cases/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases/{case}.out && echo OK || echo BAD", timeout=900)
    if o2.strip().splitlines()[-1]!="OK": bad.append(case)
print("bad:", bad)
for b in ["p512","v24"]:
    best={}
    for i in range(5):
        rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=900)
        for line in e2.splitlines():
            p=line.split(",")
            if len(p)>=3 and p[0].isdigit(): best[p[2]]=min(best.get(p[2],1<<62),int(p[0]))
    print(f"{b:8s} cyc={best.get('cycles',0)/1e6:6.2f}M ins={best.get('instructions',0)/1e6:6.2f}M flt={best.get('page-faults',0)}", flush=True)
c.close()
