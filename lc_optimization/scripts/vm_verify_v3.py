import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\deliver\MUL_HEX_v3.cpp", f"{R}/src/mulhex_v3.cpp"); sftp.close()
rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/mh_v3 src/mulhex_v3.cpp 2>&1|head -4; ls bin/mh_v3 2>/dev/null || echo NOBIN", timeout=1200)
if "NOBIN" in o: print("FAIL", o[:300]); raise SystemExit
bad=[]
for case in ["fft_killer_00","max_max_00","large_small_00","small_00","zero_00","example_00"]:
    rc,o2,e2 = run(c, f"cd {R} && cat cases_mh/{case}.in | ./bin/mh_v3 > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_mh/{case}.out && echo OK || echo BAD", timeout=900)
    if o2.strip().splitlines()[-1]!="OK": bad.append(case)
print("pipe-mode bad:", bad)
for b in ["mulhex_mmap","mh_v3"]:
    best=None
    for i in range(4):
        rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases_mh/fft_killer_00.in > /dev/null", timeout=900)
        m=re.search(r"(\d+),,cycles", e2)
        if m: best=min(best or 10**18,int(m.group(1)))
    print(f"{b:14s} fft_killer_00 = {best/1e6:6.2f}M cyc", flush=True)
c.close()
