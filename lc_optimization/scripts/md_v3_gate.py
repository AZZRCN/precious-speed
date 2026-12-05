import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
run(c, "pkill -9 -f 'lc/bin/' 2>/dev/null; echo ok", timeout=120)
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\deliver\MUL_DEC_v3.cpp", f"{R}/src/MUL_DEC_v3.cpp"); sftp.close()
rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/MUL_DEC_v3 src/MUL_DEC_v3.cpp 2>&1|head -4; ls bin/MUL_DEC_v3 2>/dev/null || echo NOBIN", timeout=1800)
if "NOBIN" in o: print("BUILD FAIL", o[:300]); raise SystemExit
rc,out,_ = run(c, f"cd {R} && ls cases_md/*.in", timeout=120)
cases=[l.split("/")[-1][:-3] for l in out.split() if l.endswith(".in")]
bad=[]
for case in cases:
    rc,o2,_ = run(c, f"cd {R} && ./bin/MUL_DEC_v3 < cases_md/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{case}.out && echo OK || echo BAD", timeout=900)
    if o2.strip().splitlines()[-1]!="OK": bad.append(case)
print(f"MUL_DEC_v3: {len(cases)-len(bad)}/{len(cases)} AC  bad={bad}")
for b in ["MUL_DEC_v2","MUL_DEC_v3"]:
    best=None
    for i in range(4):
        rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases_md/large_small_00.in > /dev/null", timeout=900)
        m=re.search(r"(\d+),,cycles", e2)
        if m: best=min(best or 10**18,int(m.group(1)))
    print(f"{b:14s} large_small_00 = {best/1e6:.2f}M cyc", flush=True)
c.close()
