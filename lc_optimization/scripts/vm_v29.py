import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v29.cpp", f"{R}/src/addhex_v29.cpp"); sftp.close()
rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/v29 src/addhex_v29.cpp 2>&1|head -5; ls bin/v29 2>/dev/null || echo NOBIN", timeout=900)
if "NOBIN" in o: print("FAIL", o[:400]); raise SystemExit
bad=[]
for case in ["small_00","medium_01","max_max_04","carry_chain_03","example_00","large_small_00"]:
    rc,o2,e2 = run(c, f"cd {R} && cat cases/{case}.in | ./bin/v29 > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases/{case}.out && echo OK || echo BAD", timeout=900)
    if o2.strip().splitlines()[-1]!="OK": bad.append(case)
print("pipe-mode bad:", bad)
for b in ["v26","v29"]:
    best={}
    for i in range(4):
        rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,page-faults -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=900)
        for l in e2.splitlines():
            p=l.split(",")
            if len(p)>=3 and p[0].isdigit(): best[p[2]]=min(best.get(p[2],1<<62),int(p[0]))
    print(f"{b:5s} cyc={best.get('cycles',0)/1e6:6.2f}M flt={best.get('page-faults',0)}", flush=True)
c.close()
