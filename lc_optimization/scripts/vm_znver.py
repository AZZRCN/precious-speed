import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v11z.cpp", f"{R}/src/addhex_v11z.cpp"); sftp.close()
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/addhex_v11z src/addhex_v11z.cpp 2>&1 | head -5; echo RC=$?")[1])
for b in ["addhex_v11","addhex_v11z"]:
    best={}
    for i in range(7):
        rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=300)
        for line in e.splitlines():
            p=line.split(",")
            if len(p)>=3 and p[0].isdigit(): best[p[2]]=min(best.get(p[2],1<<62),int(p[0]))
    print(f"{b:14s} cycles={best.get('cycles',0):>12,d} ins={best.get('instructions',0):>12,d}")
c.close()
