import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
EV="cycles,instructions,branches,branch-misses,L1-dcache-load-misses"
best={}
for i in range(4):
    rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e {EV} -x, -- ./bin/p512 < cases/small_00.in > /dev/null", timeout=900)
    for line in e.splitlines():
        p=line.split(",")
        if len(p)>=3 and p[0].isdigit(): best[p[2]]=min(best.get(p[2],1<<62),int(p[0]))
for k,v in best.items(): print(f"{k:24s} {v:>14,d}")
cy=best.get('cycles',1); ins=best.get('instructions',1)
print(f"IPC={ins/cy:.2f}  per-case: cyc={cy/159984:.1f} ins={ins/159984:.1f} bm={best.get('branch-misses',0)/159984:.2f}")
c.close()
