import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
run(c, "pkill -9 -f 'lc/bin/' 2>/dev/null; echo ok", timeout=120)
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\deliver\MUL_DEC_v13.cpp", f"{R}/src/VER_{0}".format('MUL_DEC_v13')); sftp.close()
rc,o,e = run(c, f"cd {R} && rm -f bin/VER13 && g++ {F} -o bin/VER13 src/VER_MUL_DEC_v13.cpp 2>&1 | head -3; ls bin/VER13 >/dev/null || echo NOBIN", timeout=2400)
if "NOBIN" in o: print("BUILD FAIL", o[:300]); raise SystemExit
rc,out,_ = run(c, f"cd {R} && ls cases_md/*.out", timeout=120)
cases=[l.split("/")[-1][:-4] for l in out.split() if l.endswith(".out")]
bad=[]
for case in cases:
    rc,o2,_ = run(c, f"cd {R} && ./bin/VER13 < cases_md/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{case}.out && echo OK || echo BAD", timeout=900)
    if o2.strip().splitlines()[-1]!="OK": bad.append(case)
print(f"MUL_DEC_v13: {len(cases)-len(bad)}/{len(cases)} AC  bad={bad}")
print("ldd:", run(c, f"cd {R} && ldd bin/VER13 | wc -l; nm -u bin/VER13 | grep -cE 'GLIBCXX|CXXABI'", timeout=120)[1].split())
# T=0 与 max_max_06
for tag, inp in (("T=0","/tmp/t0.in"), ("max_max_06", f"{R}/cases_md/max_max_06.in")):
    if tag=="T=0": run(c, f"cd {R} && printf '0\\n' > /tmp/t0.in", timeout=60)
    best=None
    for i in range(5):
        rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/VER13 < {inp} > /dev/null", timeout=900)
        m=re.search(r"(\d+),,cycles", e2)
        if m: best=min(best or 10**18,int(m.group(1)))
    print(f"{tag:12s} = {best/1e6:.2f}M cyc  -> judge ~{best/3.5e6+1:.2f} ms")
c.close()
