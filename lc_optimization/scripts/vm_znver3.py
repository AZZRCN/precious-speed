import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
JUDGE = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
for b,src in [("orig_z","orig_addhex"),("v13_z","addhex_v13")]:
    rc,out,err = run(c, f"cd {R} && g++ {JUDGE} -o bin/{b} src/{src}.cpp 2>/dev/null; ls bin/{b} 2>/dev/null || echo NOBIN", timeout=900)
    print(b, "build:", "OK" if "NOBIN" not in out else "FAIL", flush=True)
for case in ["small_00","medium_00","medium_01","medium_02"]:
    line=f"  {case:12s}"
    for b in ["orig_z","v13_z"]:
        best=None
        for i in range(3):
            rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < cases/{case}.in > /dev/null", timeout=900)
            m=re.search(r"(\d+),,cycles", e)
            if m: best=min(best or 10**18,int(m.group(1)))
        line += f"  {b}={best/1e6:7.2f}M"
    print(line, flush=True)
c.close()
