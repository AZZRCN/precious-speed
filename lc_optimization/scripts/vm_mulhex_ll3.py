import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
for n in ["mulhex_orig","mulhex_ll9","mulhex_ll10"]:
    best={}
    for case in ["fft_killer_00","max_max_00","large_00"]:
        for i in range(3):
            rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{n} < cases_mh/{case}.in > /dev/null", timeout=600)
            for line in e.splitlines():
                p=line.split(",")
                if len(p)>=3 and p[0].isdigit(): best[case]=min(best.get(case,1<<62),int(p[0]))
    print(f"{n:14s} fk00={best.get('fft_killer_00',0):>12,d} mm00={best.get('max_max_00',0):>12,d} lg00={best.get('large_00',0):>12,d}", flush=True)
c.close()
