import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v26.cpp", f"{R}/src/addhex_v26.cpp"); sftp.close()
rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/v26 src/addhex_v26.cpp 2>&1|head -5; ls bin/v26 2>/dev/null || echo NOBIN", timeout=900)
if "NOBIN" in o: print("FAIL", o[:500]); raise SystemExit
bad=[]
for case in ["small_00","max_max_01","max_max_02","medium_01","large_small_00"]:
    rc,o2,e2 = run(c, f"cd {R} && ./bin/v26 < cases/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases/{case}.out && echo OK || echo BAD", timeout=900)
    if o2.strip().splitlines()[-1]!="OK": bad.append(case)
print("bad:", bad)
for case in ["small_00","max_max_01"]:
    line=f"  {case:12s}"
    for b in ["v25","v26"]:
        best={}
        for i in range(6):
            rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/{b} < cases/{case}.in > /dev/null", timeout=900)
            for l in e2.splitlines():
                p=l.split(",")
                if len(p)>=3 and p[0].isdigit(): best[p[2]]=min(best.get(p[2],1<<62),int(p[0]))
        line += f"  {b}: cyc={best.get('cycles',0)/1e6:6.2f}M flt={best.get('page-faults',0)}"
    print(line, flush=True)
c.close()
