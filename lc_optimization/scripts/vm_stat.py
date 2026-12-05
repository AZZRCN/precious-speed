import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R = "/home/azzr/lc"
for b in sys.argv[1:]:
    print(f"===== {b} small_00")
    print(run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,branches,branch-misses,L1-dcache-load-misses -x, -- ./bin/{b} < cases/small_00.in > /dev/null")[1])
c.close()
