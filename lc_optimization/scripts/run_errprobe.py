import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
put(c, r"E:\lc_boost\work\errprobe.cpp", f"{R}/src/errprobe.cpp")
for k in [14, 15, 16]:
    cmd = (f"cd {R} && {CXX} -DFORCE_K={k} -o bin/errp{k} src/errprobe.cpp 2>/dev/null; "
           f"test -f bin/errp{k} && echo OK")
    rc, out, err = run(c, cmd, timeout=600)
    print(out.strip() or "BUILD FAIL")
for case in ["fft_killer_00", "max_max_00", "power_00", "large_00", "medium_00"]:
    print("==", case)
    for k in [14, 15, 16]:
        run(c, f"cd {R} && ./bin/errp{k} < cases_mh/{case}.in > /dev/null 2>/tmp/e.txt; grep err /tmp/e.txt")
c.close()
