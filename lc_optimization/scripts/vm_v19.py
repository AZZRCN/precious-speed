import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v19.cpp", f"{R}/src/addhex_v19.cpp"); sftp.close()
rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/v19_z src/addhex_v19.cpp 2>&1 | head -5; ls bin/v19_z 2>/dev/null || echo NOBIN", timeout=900)
if "NOBIN" in o: print("BUILD FAIL", o); raise SystemExit
bad=[]
for case in ["small_00","medium_01","large_00","max_max_07","example_00","carry_chain_01"]:
    rc,o2,e2 = run(c, f"cd {R} && ./bin/v19_z < cases/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases/{case}.out && echo OK || echo BAD", timeout=900)
    if o2.strip().splitlines()[-1]!="OK": bad.append(case)
print("bad:", bad)
for case in ["small_00","medium_01"]:
    line=f"  {case:12s}"
    for b in ["o_v13","o_v18","v19_z"]:
        best=None
        for i in range(4):
            rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < cases/{case}.in > /dev/null", timeout=900)
            m=re.search(r"(\d+),,cycles", e2)
            if m: best=min(best or 10**18,int(m.group(1)))
        line += f"  {b}={best/1e6:7.2f}M"
    print(line, flush=True)
c.close()
