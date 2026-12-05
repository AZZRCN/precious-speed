import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\decfast.cpp", f"{R}/src/decfast.cpp"); sftp.close()
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/decfast src/decfast.cpp 2>&1 | head -8")[1])
for case in ["small_00","max_max_00","example_00"]:
    rc,o,e = run(c, f"cd {R} && ./bin/decfast < cases_ad/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_ad/{case}.out && echo SAME || echo DIFF", timeout=600)
    print(case, o.strip().splitlines()[-1] if o.strip() else "?")
best={}
for i in range(3):
    rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/decfast < cases_ad/small_00.in > /dev/null", timeout=600)
    for line in e.splitlines():
        p=line.split(",")
        if len(p)>=3 and p[0].isdigit(): best[p[2]]=min(best.get(p[2],1<<62),int(p[0]))
print(f"decfast small_00 cycles={best.get('cycles',0):,d} ins={best.get('instructions',0):,d}  (orig 30,662,447)")
c.close()
