import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

src = sys.argv[1]      # e.g. v32
tag = sys.argv[2]      # e.g. v32
c = connect()
run(c, "cd /home/azzr/lc && g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -DBENCH -o bin/%sb src/%s.cpp 2>&1|head -5; ls bin/%sb" % (tag, src, tag))
run(c, "cd /home/azzr/lc && rm -f perf.data && taskset -c 0 perf record -e cycles:u -c 10000 -o perf.data -- ./bin/%sb cases/small_00.in /dev/null 1200 2>/tmp/rec.err; tail -2 /tmp/rec.err" % tag)
rc, o, e = run(c, "cd /home/azzr/lc && perf annotate -i perf.data --stdio --no-source 2>/dev/null", timeout=600, quiet=True)
open(r"E:\lc_boost\work\ann_%s_perf.txt" % tag, "w", encoding="utf-8", errors="replace").write(o)
run(c, "cd /home/azzr/lc && objdump -d --no-show-raw-insn bin/%sb > /tmp/dis_%s.txt; wc -l /tmp/dis_%s.txt" % (tag, tag, tag))
c.close()
