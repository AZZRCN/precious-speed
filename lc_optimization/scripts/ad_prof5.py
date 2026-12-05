import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


run(c, "pkill -9 -f 'bin/v5' ; true", quiet=True)
print(sh(f"cd {R} && rm -f perf.data && taskset -c 0 perf record -e cycles:u -c 2000 -o perf.data -- bash -c 'for i in {{1..500}}; do ./bin/v5final < cases_ad/small_00.in > /dev/null; done' 2>/tmp/rec.err; tail -2 /tmp/rec.err"))
rc, o, e = run(c, f"cd {R} && perf annotate -i perf.data --stdio --no-source 2>/dev/null", timeout=900, quiet=True)
open(r"E:\lc_boost\work\ann_v5.txt", "w", encoding="utf-8", errors="replace").write(o)
rc, o2, e2 = run(c, f"cd {R} && objdump -d --no-show-raw-insn bin/v5final", timeout=900, quiet=True)
open(r"E:\lc_boost\work\dis_v5.txt", "w", encoding="utf-8", errors="replace").write(o2)
print("done", len(o.splitlines()), len(o2.splitlines()))
c.close()
