import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
rc,out,err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
cases=[l.split("/")[-1][:-3] for l in out.split() if l.endswith(".in")]
bad=[]
for case in cases:
    rc,o,e = run(c, f"cd {R} && ./bin/dh_ll11 < cases_dh/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_dh/{case}.out && echo OK || echo BAD", timeout=900)
    if o.strip().splitlines()[-1]!="OK": bad.append(case)
print(f"DIV_HEX ll11: {len(cases)-len(bad)}/{len(cases)} AC  bad={bad}")
c.close()
