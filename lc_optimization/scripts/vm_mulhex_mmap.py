import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
sftp=c.open_sftp(); sftp.put(r"D:\lc_bench\mulhex_mmap.cpp", f"{R}/src/mulhex_mmap.cpp"); sftp.close()
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/mulhex_mmap src/mulhex_mmap.cpp 2>/dev/null; ls bin/mulhex_mmap 2>/dev/null || echo NOBIN", timeout=600)[1])
bad=[]
for case in ["fft_killer_00","max_max_00","large_small_00","small_00","zero_00","example_00"]:
    rc,o,e = run(c, f"cd {R} && ./bin/mulhex_mmap < cases_mh/{case}.in > /tmp/o.txt; cmp /tmp/o.txt cases_mh/{case}.out >/dev/null 2>&1 && echo SAME || echo DIFF", timeout=600)
    st=o.strip().splitlines()[-1]
    if st!="SAME": bad.append(case)
print("correctness BAD:",bad)
for n in ["mulhex_ll10","mulhex_mmap"]:
    best={}
    for case in ["fft_killer_00","max_max_00"]:
        for i in range(3):
            rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{n} < cases_mh/{case}.in > /dev/null", timeout=600)
            for line in e.splitlines():
                p=line.split(",")
                if len(p)>=3 and p[0].isdigit(): best[case]=min(best.get(case,1<<62),int(p[0]))
    print(f"{n:14s} fk00={best.get('fft_killer_00',0):>12,d} mm00={best.get('max_max_00',0):>12,d}", flush=True)
c.close()
