import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put
import random

R = "/home/azzr/lc"
c = connect()
put(c, r"E:\lc_boost\work\longpath_target.cpp", f"{R}/src/lp_target.cpp")
put(c, r"E:\lc_boost\work\longpath_target.in", f"{R}/lp_target.in")
rc, o, e = run(c, f"cd {R} && g++ -fsanitize=address -g -O1 -std=gnu++23 -march=znver3 -o /tmp/tgt_asan src/lp_target.cpp 2>&1|head -5", timeout=900, quiet=True)
print("build:", o, e[:200])
rc, o, e = run(c, f"cd {R} && /tmp/tgt_asan < lp_target.in > /tmp/asan.out 2>/tmp/asan.err; echo rc=$?; head -12 /tmp/asan.err; wc -c < /tmp/asan.out", timeout=900, quiet=True)
print(o)
c.close()
