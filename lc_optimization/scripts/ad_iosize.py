import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
rc, o, e = run(c, "cd /home/azzr/lc && wc -c cases_ad/small_00.out cases_ad/small_00.in cases_ad/max_max_00.out", timeout=600, quiet=True)
print(o)
c.close()
