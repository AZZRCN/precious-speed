import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
run(c, f"cd {R} && g++ -O2 -std=gnu++23 -g -o bin/dh_g src/divhex_orig.cpp 2>/dev/null; echo b", timeout=900)
run(c, f"cd {R} && taskset -c 0 perf record -q -e cycles -o /tmp/dh.data -- ./bin/dh_g < cases_dh/length_ratio_integer_00.in > /dev/null 2>/dev/null", timeout=900)
print(run(c, "cd /home/azzr/lc && perf report -i /tmp/dh.data --stdio --sort=symbol 2>/dev/null | head -16", timeout=300)[1])
c.close()
