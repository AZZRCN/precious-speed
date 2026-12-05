import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
run(c, f"cd {R} && g++ -O2 -std=gnu++23 -g -o bin/ad_g src/adddec_orig.cpp 2>/dev/null; echo b", timeout=1800)
run(c, f"cd {R} && taskset -c 0 perf record -q -e cycles -o /tmp/ad.data -- ./bin/ad_g < cases_ad/small_00.in > /dev/null 2>/dev/null", timeout=900)
print(run(c, "cd /home/azzr/lc && perf report -i /tmp/ad.data --stdio --sort=symbol 2>/dev/null | head -14", timeout=300)[1])
c.close()
