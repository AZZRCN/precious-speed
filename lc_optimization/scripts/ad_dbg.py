import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/adv2 < cases_ad/small_00.in > /dev/null", timeout=900)
print("OUT:", repr(o))
print("ERR:", repr(e[:800]))
c.close()
