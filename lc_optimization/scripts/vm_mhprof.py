import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
run(c, f"cd {R} && g++ -O2 -std=gnu++23 -g -o bin/mh_g src/mulhex_ll10.cpp 2>/dev/null; echo b")
run(c, f"cd {R} && taskset -c 0 perf record -q -e cycles -o /tmp/p.data -- ./bin/mh_g < cases_mh/max_max_00.in > /dev/null 2>/dev/null", timeout=600)
print(run(c, "cd /home/azzr/lc && perf report -i /tmp/p.data --stdio --sort=symbol 2>/dev/null | head -18", timeout=300)[1])
c.close()
