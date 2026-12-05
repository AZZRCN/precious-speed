import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


run(c, "pkill -9 -f 'lc/bin/' ; true", quiet=True)
o = sh(f"cd {R} && rm -f perf.data && taskset -c 0 perf record -e cycles:u -c 2000 -o perf.data -- bash -c 'for i in {{1..300}}; do ./bin/ad_znver3 < cases_ad/small_00.in > /dev/null; done' 2>/tmp/rec.err; tail -3 /tmp/rec.err")
print(o)
print(sh(f"cd {R} && perf report -i perf.data --stdio --percent-limit 0.5 2>/dev/null | head -14"))
rc, o2, e2 = run(c, f"cd {R} && perf annotate -i perf.data --stdio --no-source 2>/dev/null", timeout=600, quiet=True)
open(r"E:\lc_boost\work\ann_adbase.txt", "w", encoding="utf-8", errors="replace").write(o2)
print("annotate lines:", len(o2.splitlines()))
c.close()
