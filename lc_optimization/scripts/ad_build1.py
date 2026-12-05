import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
rc, o, e = run(c, f"cd {R} && ls -la bin/adddec_v1 2>/dev/null || echo NOBIN; ls -la src/adddec_v1.cpp", timeout=600)
print("CHECK:", o, e[:500])
if "NOBIN" in o:
    rc, o, e = run(c, f"cd {R} && /usr/bin/time -v g++ {F} -o bin/adddec_v1 src/adddec_v1.cpp 2>&1 | tail -20; ls -la bin/adddec_v1 || echo NOBIN2", timeout=1800)
    print(o[-3000:])
c.close()
