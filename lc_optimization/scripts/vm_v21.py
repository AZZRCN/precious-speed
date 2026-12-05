import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v21.cpp", f"{R}/src/addhex_v21.cpp"); sftp.close()
variants = {"v21_z":"", "v21_pf0":"-DPF_DIST=0", "v21_pf1024":"-DPF_DIST=1024"}
for b, extra in variants.items():
    rc,o,e = run(c, f"cd {R} && g++ {F} {extra} -o bin/{b} src/addhex_v21.cpp 2>&1|head -4; ls bin/{b} 2>/dev/null || echo NOBIN", timeout=900)
    print(b, "build", "OK" if "NOBIN" not in o else "FAIL", flush=True)
rc,o,e = run(c, f"cd {R} && ./bin/v21_z < cases/small_00.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases/small_00.out && echo SAME || echo DIFF", timeout=600)
print("correctness small_00:", o.strip().splitlines()[-1])
for case in ["small_00"]:
    line=f"  {case:12s}"
    for b in ["o_v13","o_v18","v21_z","v21_pf0","v21_pf1024"]:
        best=None
        for i in range(5):
            rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases/{case}.in > /dev/null", timeout=900)
            m=re.search(r"(\d+),,cycles", e2)
            if m: best=min(best or 10**18,int(m.group(1)))
        line += f"  {b}={best/1e6:6.2f}M"
    print(line, flush=True)
c.close()
