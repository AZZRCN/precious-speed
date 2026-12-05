import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
for case in ["fft_killer_00", "max_max_00"]:
    print("==", case)
    for k in [14, 15, 16]:
        rc, out, err = run(c, f"cd {R} && ./bin/errp{k} < cases_mh/{case}.in > /tmp/o.txt 2>/tmp/e.txt; "
                              f"cmp -s /tmp/o.txt cases_mh/{case}.out && echo AC || echo WA; grep err /tmp/e.txt", timeout=600)
        print(f"  k={k}: {out.strip()}")
c.close()
