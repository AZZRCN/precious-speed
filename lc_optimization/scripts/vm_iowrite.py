import sys, re, subprocess
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\iowrite.cpp", f"{R}/src/iowrite.cpp"); sftp.close()
print(run(c, f"cd {R} && g++ {F} -o bin/iowrite src/iowrite.cpp 2>&1|head -4; ls bin/iowrite || echo NOBIN", timeout=600)[1])
for mode in ["0","1"]:
    best=None
    for i in range(7):
        rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- bash -c './bin/iowrite {mode} > /tmp/out.bin'", timeout=600)
        m=re.search(r"(\d+),,cycles", e)
        if m: best=min(best or 10**18,int(m.group(1)))
    print(f"mode={mode} ({'write()' if mode=='0' else 'mmap-stdout'}) cycles={best:,d}", flush=True)
c.close()
