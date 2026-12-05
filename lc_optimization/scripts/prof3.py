import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
put(c, r"E:\lc_boost\work\v3d.cpp", f"{R}/src/v3dg.cpp")
run(c, f"cd {R} && g++ -O2 -g -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -DPF_DIST=32 -DPF_STREAMS=2 -o bin/v3dg src/v3dg.cpp 2>/dev/null; echo built")
run(c, f"cd {R} && perf record -e cycles -F 9999 -o /tmp/c3.data -- ./bin/v3dg < cases_mh/fft_killer_00.in > /dev/null 2>/dev/null; "
       f"perf report -i /tmp/c3.data --sort=symbol --stdio 2>/dev/null | head -18")
run(c, f"cd {R} && perf record -e instructions -F 9999 -o /tmp/i3.data -- ./bin/v3dg < cases_mh/fft_killer_00.in > /dev/null 2>/dev/null; "
       f"perf report -i /tmp/i3.data --sort=symbol --stdio 2>/dev/null | head -16")
c.close()
