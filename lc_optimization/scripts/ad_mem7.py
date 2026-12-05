import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
for case in ["small_00", "max_max_00", "large_small_00"]:
    rc, o, e = run(c, f"cd {R} && /usr/bin/time -v ./bin/v7 < cases_ad/{case}.in > /dev/null 2>/tmp/tv.txt; grep -E 'Maximum resident|Elapsed' /tmp/tv.txt", timeout=900, quiet=True)
    print(case, o.strip().replace("\n", " | "))
c.close()
