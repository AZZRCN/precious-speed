import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v22.cpp", f"{R}/src/addhex_v22.cpp"); sftp.close()
cfgs = {"p256":"-DPF_DIST=256","p512":"-DPF_DIST=512","p768":"-DPF_DIST=768",
        "p512w128":"-DPF_DIST=512 -DPF_W=128","p512w256":"-DPF_DIST=512 -DPF_W=256"}
for b, ex in cfgs.items():
    rc,o,e = run(c, f"cd {R} && g++ {F} {ex} -o bin/{b} src/addhex_v22.cpp 2>&1|head -3; ls bin/{b} 2>/dev/null || echo NOBIN", timeout=900)
    if "NOBIN" in o: print(b,"FAIL",flush=True); continue
for b in cfgs:
    best=None
    for i in range(5):
        rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=900)
        m=re.search(r"(\d+),,cycles", e)
        if m: best=min(best or 10**18,int(m.group(1)))
    print(f"{b:10s} small_00 = {best/1e6:6.2f}M", flush=True)
c.close()
