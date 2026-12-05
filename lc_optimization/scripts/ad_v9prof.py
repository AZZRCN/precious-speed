import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'bin/v9' ; true", quiet=True)
cmd = ("cd " + R + " && rm -f /tmp/p.data && "
       "taskset -c 0 perf record -e cycles:u -c 1200 -o /tmp/p.data -- "
       "bash -c 'for i in $(seq 1 500); do ./bin/v9 < cases_ad/small_00.in > /dev/null; done' 2>/tmp/pr.err; "
       "tail -2 /tmp/pr.err; "
       "perf annotate -i /tmp/p.data --stdio --no-source > /tmp/p.ann 2>/dev/null; wc -l /tmp/p.ann")
rc, o, e = run(c, cmd, timeout=2400, quiet=True)
print(o)
print(e[-300:])
c.close()
