import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect(); R = "/home/azzr/lc"
bins = sys.argv[1:]
for binname in bins:
    rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
    cases = [l.split("/")[-1][:-3] for l in out.split() if l.endswith(".in")]
    cases.sort()
    bad = []
    for case in cases:
        rc, o, e = run(c, f"cd {R} && ./bin/{binname} < cases_dh/{case}.in > /tmp/o_$$.txt 2>/dev/null; cmp -s /tmp/o_$$.txt cases_dh/{case}.out && echo OK || echo BAD", timeout=600)
        last = o.strip().splitlines()[-1] if o.strip() else "?"
        if last != "OK":
            bad.append(case)
    print(f"{binname}: {len(cases)-len(bad)}/{len(cases)} AC   bad={bad}", flush=True)
c.close()
