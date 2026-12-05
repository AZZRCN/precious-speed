import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
src = sys.argv[1] if len(sys.argv) > 1 else "cases/small_00.in"
tag = sys.argv[2] if len(sys.argv) > 2 else "bm"
run(c, "cd /home/azzr/lc && rm -f perf.data && taskset -c 0 perf record -e branch-misses:u -c 5 -o perf.data -- ./bin/v32b %s /dev/null 1500 2>/tmp/rec.err; tail -2 /tmp/rec.err" % src)
rc, o, e = run(c, "cd /home/azzr/lc && perf annotate -i perf.data --stdio --no-source 2>/dev/null", timeout=600, quiet=True)
open(r"E:\lc_boost\work\ann_%s.txt" % tag, "w", encoding="utf-8", errors="replace").write(o)
run(c, "cd /home/azzr/lc && perf report -i perf.data --stdio --percent-limit 1 2>/dev/null | head -12")
c.close()
