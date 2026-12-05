import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vm import connect, run, put

c = connect()
R = "/home/azzr/lc"
put(c, r"E:\precious_speed\BEST_20260913\ADD HEX.CPP", f"{R}/src/orig_addhex.cpp")
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/orig_addhex src/orig_addhex.cpp; echo RC=$?")[1])
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -DBENCH -o bin/bench_v3 src/addhex_v3.cpp; echo RC=$?")[1])
print("--- perf one case ---")
print(run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/orig_addhex < cases/small_00.in > /dev/null")[2])
print("--- perf csv parse ---")
print(run(c, f"cd {R} && for i in 1 2 3; do taskset -c 0 perf stat -e cycles -x, -- ./bin/orig_addhex < cases/small_00.in > /dev/null 2>/tmp/e; cat /tmp/e; done")[1])
c.close()
