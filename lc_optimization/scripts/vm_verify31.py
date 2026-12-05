import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\deliver\ADD_HEX_v31.cpp", f"{R}/src/addhex_v31.cpp"); sftp.close()
rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/v31 src/addhex_v31.cpp 2>&1|head -4; ls bin/v31 2>/dev/null || echo NOBIN", timeout=900)
if "NOBIN" in o: print("FAIL", o[:300]); raise SystemExit
bad=[]
for case in ["small_00","medium_00","large_00","max_max_00","example_00","carry_chain_01","sum_zero_00","large_small_00"]:
    rc,o2,e2 = run(c, f"cd {R} && cat cases/{case}.in | ./bin/v31 > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases/{case}.out && echo OK || echo BAD", timeout=900)
    if o2.strip().splitlines()[-1]!="OK": bad.append(case)
print("pipe-mode bad:", bad)
for b in ["v26","v31"]:
    best=None
    for i in range(5):
        rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=900)
        m=re.search(r"(\d+),,cycles", e2)
        if m: best=min(best or 10**18,int(m.group(1)))
    print(f"{b:5s} small_00 = {best/1e6:6.2f}M cyc", flush=True)
c.close()
