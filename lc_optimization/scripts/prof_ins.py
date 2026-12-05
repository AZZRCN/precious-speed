import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run

R = "/home/azzr/lc"
c = mh.connect()
run(c, "pkill -9 -f 'lc/bin/'")
run(c, "sleep 1")
print("strays:", run(c, "ps -eo args | grep 'lc/bin/' | grep -v grep | wc -l")[1].strip().splitlines()[-1])

# (1) 指令份额
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
run(c, f"cd {R} && {CXX} -g -o bin/v6bg src/deliver_v6b.cpp 2>/dev/null; echo built")
run(c, f"cd {R} && perf record -e instructions -F 9999 -o /tmp/ins.data -- ./bin/v6bg < cases_mh/fft_killer_00.in > /dev/null 2>/dev/null; "
       f"perf report -i /tmp/ins.data --sort=symbol --stdio 2>/dev/null | sed -n '10,26p'")
run(c, f"cd {R} && perf record -e cycles -F 9999 -o /tmp/cyc.data -- ./bin/v6bg < cases_mh/fft_killer_00.in > /dev/null 2>/dev/null; "
       f"perf report -i /tmp/cyc.data --sort=symbol --stdio 2>/dev/null | sed -n '10,22p'")
c.close()
