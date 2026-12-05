import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R = "/home/azzr/lc"
b = sys.argv[1] if len(sys.argv) > 1 else "addhex_v3"
case = sys.argv[2] if len(sys.argv) > 2 else "small_00"
run(c, f"cd {R} && g++ -O2 -std=gnu++23 -g -o bin/{b}_g src/{b}.cpp")
run(c, f"cd {R} && taskset -c 0 perf record -q -e cycles -o /tmp/perf.data -- ./bin/{b}_g < cases/{case}.in > /dev/null 2>/dev/null", timeout=600)
rc, out, err = run(c, f"cd {R} && perf annotate -i /tmp/perf.data --stdio --percent-limit 1 2>/dev/null | head -120", timeout=600)
print(out)
c.close()
