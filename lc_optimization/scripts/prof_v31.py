import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
run(c, "cd /home/azzr/lc && g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -DBENCH -o bin/v31b src/v31.cpp 2>&1|head -5; ls bin/v31b")
run(c, "cd /home/azzr/lc && rm -f perf.data && taskset -c 0 perf record -e cycles:u -c 10000 -o perf.data -- ./bin/v31b cases/small_00.in /dev/null 1500 2>/tmp/rec.err; tail -2 /tmp/rec.err")
rc, o, e = run(c, "cd /home/azzr/lc && perf annotate -i perf.data --stdio --no-source 2>/dev/null", timeout=600, quiet=True)
open(r"E:\lc_boost\work\ann_v31_perf.txt", "w", encoding="utf-8", errors="replace").write(o)
run(c, "cd /home/azzr/lc && perf report -i perf.data --stdio --percent-limit 0.3 2>/dev/null | head -12")
c.close()
