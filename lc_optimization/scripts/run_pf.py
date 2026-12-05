import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run, put

R = "/home/azzr/lc"
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = mh.connect()
put(c, r"E:\lc_boost\work\v3d.cpp", f"{R}/src/v3d.cpp")
variants = [(8, 4), (16, 4), (32, 4), (64, 4), (32, 2), (128, 4)]
for d, s in variants:
    name = f"v3d{d}_{s}"
    cmd = (f"cd {R} && {CXX} -DPF_DIST={d} -DPF_STREAMS={s} -o bin/{name} src/v3d.cpp 2>/dev/null; "
           f"test -f bin/{name} && echo OK || echo FAIL")
    rc, out, err = run(c, cmd, timeout=600)
    if "OK" not in out:
        print(name, "BUILD FAIL"); continue
    r = mh.measure(c, name, "fft_killer_00", 3)
    r2 = mh.measure(c, name, "large_00", 3)
    print(f"{name:10s} fk={r.get('cycles',0):>11,d}  large00={r2.get('cycles',0):>11,d}  ins={r.get('instructions',0):,}")
c.close()
