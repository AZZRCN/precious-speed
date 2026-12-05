import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
sftp=c.open_sftp(); sftp.put(r"D:\lc_bench\mulhex_hp.cpp", f"{R}/src/mulhex_hp.cpp"); sftp.close()
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/mulhex_hp src/mulhex_hp.cpp 2>/dev/null; ls bin/mulhex_hp 2>/dev/null || echo NOBIN", timeout=600)[1])
bad=[]
for case in ["fft_killer_00","max_max_00","large_small_00","small_00"]:
    rc,o,e = run(c, f"cd {R} && ./bin/mulhex_hp < cases_mh/{case}.in > /tmp/o.txt; cmp /tmp/o.txt cases_mh/{case}.out >/dev/null 2>&1 && echo SAME || echo DIFF", timeout=600)
    if o.strip().splitlines()[-1]!="SAME": bad.append(case)
print("BAD:",bad)
for n in ["mulhex_mmap","mulhex_hp"]:
    best={}
    for case in ["fft_killer_00","max_max_00"]:
        for i in range(4):
            rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,page-faults -x, -- ./bin/{n} < cases_mh/{case}.in > /dev/null", timeout=600)
            for line in e.splitlines():
                p=line.split(",")
                if len(p)>=3 and p[0].isdigit():
                    k=(case,p[2]); best[k]=min(best.get(k,1<<62),int(p[0]))
    print(f"{n:14s} fk00={best.get(('fft_killer_00','cycles'),0):>12,d} mm00={best.get(('max_max_00','cycles'),0):>12,d} faults={best.get(('fft_killer_00','page-faults'),0):,d}", flush=True)
c.close()
