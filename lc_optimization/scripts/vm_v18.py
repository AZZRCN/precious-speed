import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
JUDGE = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v18.cpp", f"{R}/src/addhex_v18.cpp"); sftp.close()
rc,out,err = run(c, f"cd {R} && g++ {JUDGE} -o bin/v18_z src/addhex_v18.cpp 2>&1 | head -6; ls bin/v18_z 2>/dev/null || echo NOBIN", timeout=900)
if "NOBIN" in out: print("BUILD FAIL"); print(out); raise SystemExit
bad=[]
for case in ["example_00","small_00","medium_00","medium_01","medium_02","large_00","large_small_00","max_max_00","carry_chain_01","power_00","sum_zero_00"]:
    rc,o,e = run(c, f"cd {R} && ./bin/v18_z < cases/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases/{case}.out && echo OK || echo BAD", timeout=900)
    if o.strip().splitlines()[-1]!="OK": bad.append(case)
print("correctness bad:", bad)
for case in ["small_00","medium_01","medium_02"]:
    line=f"  {case:12s}"
    for b in ["v13_z","v18_z"]:
        best=None
        for i in range(3):
            rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases/{case}.in > /dev/null", timeout=900)
            m=re.search(r"(\d+),,cycles", e)
            if m: best=min(best or 10**18,int(m.group(1)))
        line += f"  {b}={best/1e6:7.2f}M"
    print(line, flush=True)
c.close()
