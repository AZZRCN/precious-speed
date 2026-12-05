import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
for case in ["medium_00","medium_01","medium_02"]:
    out=[]
    for b in ["orig_addhex","addhex_v13"]:
        best={}
        for i in range(3):
            rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/{b} < cases/{case}.in > /dev/null", timeout=900)
            for line in e.splitlines():
                p=line.split(",")
                if len(p)>=3 and p[0].isdigit(): best[p[2]]=min(best.get(p[2],1<<62),int(p[0]))
        out.append(f"{b}: cyc={best.get('cycles',0)/1e6:.2f}M ins={best.get('instructions',0)/1e6:.2f}M flt={best.get('page-faults',0)}")
    print(f"{case}: " + " | ".join(out), flush=True)
c.close()
