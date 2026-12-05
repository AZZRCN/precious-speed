import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect(); R = "/home/azzr/lc"
JOBS = [("addhex_v13", "cases", "ADD_HEX"), ("mulhex_mmap", "cases_mh", "MUL_HEX")]
for binname, cdir, tag in JOBS:
    rc, out, err = run(c, f"cd {R} && ls {cdir}/*.in", timeout=120)
    cases = [l.split("/")[-1][:-3] for l in out.split() if l.endswith(".in")]
    bad = []
    for case in cases:
        rc, o, e = run(c, f"cd {R} && ./bin/{binname} < {cdir}/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt {cdir}/{case}.out && echo OK || echo BAD", timeout=600)
        if o.strip().splitlines()[-1] != "OK":
            bad.append(case)
    print(f"{tag}: {len(cases)-len(bad)}/{len(cases)} AC   bad={bad}", flush=True)
c.close()
