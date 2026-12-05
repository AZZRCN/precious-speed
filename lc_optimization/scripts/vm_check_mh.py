import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
bad=[]
for case in ["fft_killer_00","max_max_00","max_max_05","large_small_00","small_00","zero_00","example_00"]:
    rc,o,e = run(c, f"cd {R} && ./bin/mulhex_ll10 < cases_mh/{case}.in > /tmp/o.txt; cmp /tmp/o.txt cases_mh/{case}.out >/dev/null 2>&1 && echo SAME || echo DIFF", timeout=600)
    st=o.strip().splitlines()[-1]
    print(f"  {case:18s} {st}")
    if st!="SAME": bad.append(case)
print("BAD:",bad)
c.close()
