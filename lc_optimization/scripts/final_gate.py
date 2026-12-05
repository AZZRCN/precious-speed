import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
JOBS = [("ADD_HEX_v31", "cases"), ("MUL_HEX_v6", "cases_mh"), ("DIV_HEX_v4", "cases_dh")]
sftp = c.open_sftp()
for n, _ in JOBS:
    sftp.put(rf"E:\lc_boost\deliver\{n}.cpp", f"{R}/src/{n}.cpp")
sftp.close()
for n, cdir in JOBS:
    rc, o, e = run(c, f"cd {R} && g++ {F} -o bin/{n} src/{n}.cpp 2>/dev/null; ls bin/{n} 2>/dev/null || echo NOBIN", timeout=1800)
    if "NOBIN" in o:
        print(f"{n}: BUILD FAIL"); continue
    rc, out, _ = run(c, f"cd {R} && ls {cdir}/*.in", timeout=120)
    cases = [l.split("/")[-1][:-3] for l in out.split() if l.endswith(".in")]
    bad = []
    for case in cases:
        rc, o2, _ = run(c, f"cd {R} && ./bin/{n} < {cdir}/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt {cdir}/{case}.out && echo OK || echo BAD", timeout=900)
        if o2.strip().splitlines()[-1] != "OK": bad.append(case)
    print(f"{n:14s} {len(cases)-len(bad)}/{len(cases)} AC   bad={bad}", flush=True)
c.close()
