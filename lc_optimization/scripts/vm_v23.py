import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v23.cpp", f"{R}/src/addhex_v23.cpp"); sftp.close()
cfgs = {"e1d512":"-DPF_EVERY=1 -DPF_DIST=512","e4d256":"-DPF_EVERY=4 -DPF_DIST=256",
        "e8d256":"-DPF_EVERY=8 -DPF_DIST=256","e4d512":"-DPF_EVERY=4 -DPF_DIST=512"}
ok=[]
for b, ex in cfgs.items():
    rc,o,e = run(c, f"cd {R} && g++ {F} {ex} -o bin/{b} src/addhex_v23.cpp 2>&1|head -3; ls bin/{b} 2>/dev/null || echo NOBIN", timeout=900)
    if "NOBIN" not in o: ok.append(b)
    else: print(b,"FAIL",flush=True)
rc,o,e = run(c, f"cd {R} && ./bin/e4d256 < cases/small_00.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases/small_00.out && echo SAME || echo DIFF", timeout=600)
print("correctness:", o.strip().splitlines()[-1])
for b in ok:
    best={}
    for i in range(5):
        rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=900)
        for line in e.splitlines():
            p=line.split(",")
            if len(p)>=3 and p[0].isdigit(): best[p[2]]=min(best.get(p[2],1<<62),int(p[0]))
    print(f"{b:10s} cyc={best.get('cycles',0)/1e6:6.2f}M ins={best.get('instructions',0)/1e6:6.2f}M", flush=True)
c.close()
