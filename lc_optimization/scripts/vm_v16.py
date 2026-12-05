import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v16.cpp", f"{R}/src/addhex_v16.cpp"); sftp.close()
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/addhex_v16 src/addhex_v16.cpp 2>/dev/null; ls bin/addhex_v16 2>/dev/null || echo NOBIN", timeout=600)[1])
rc,o,e = run(c, f"cd {R} && ./bin/addhex_v16 < cases/small_00.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases/small_00.out && echo SAME || echo DIFF", timeout=600)
print("correctness:", o.strip().splitlines()[-1])
for b in ["addhex_v13","addhex_v16"]:
    best={}
    for i in range(4):
        rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=600)
        for line in e2.splitlines():
            p=line.split(",")
            if len(p)>=3 and p[0].isdigit(): best[p[2]]=min(best.get(p[2],1<<62),int(p[0]))
    print(f"{b:12s} cycles={best.get('cycles',0):>12,d} ins={best.get('instructions',0):>12,d}")
c.close()
