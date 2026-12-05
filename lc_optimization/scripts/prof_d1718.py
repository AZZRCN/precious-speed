import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
run(c, "cd /home/azzr/lc && rm -f perf.data && taskset -c 0 perf record -e cycles:u -c 10000 -o perf.data -- ./bin/v32b /tmp/d1718.in /dev/null 1500 2>/tmp/rec.err; tail -2 /tmp/rec.err")
rc, o, e = run(c, "cd /home/azzr/lc && perf annotate -i perf.data --stdio --no-source 2>/dev/null", timeout=600, quiet=True)
open(r"E:\lc_boost\work\ann_d1718.txt", "w", encoding="utf-8", errors="replace").write(o)
print(o[:400])
c.close()
