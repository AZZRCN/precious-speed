import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
rc, o, e = run(c, f"cd {R} && g++ {F} -o bin/adv2 src/adv2.cpp 2>&1 | head -30", timeout=1800)
print("RC", rc)
print(o)
print(e[:2000])
c.close()
