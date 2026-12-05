import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


run(c, "pkill -9 -f 'bin/v6' ; true", quiet=True)
for b in ["v5final", "v6"]:
    sh(f"cd {R} && rm -f perf.data && taskset -c 0 perf record -e branch-misses:u -c 4 -o perf.data -- bash -c 'for i in {{1..400}}; do ./bin/{b} < cases_ad/small_00.in > /dev/null; done' 2>/tmp/r.err")
    rc, o, e = run(c, f"cd {R} && perf annotate -i perf.data --stdio --no-source 2>/dev/null", timeout=900, quiet=True)
    open(rf"E:\lc_boost\work\ann_bm_{b}.txt", "w", encoding="utf-8", errors="replace").write(o)
    print(b, "annotate lines", len(o.splitlines()))
# also dump layout info
for b in ["v5final", "v6"]:
    print(b, sh(f"cd {R} && nm -C --size-sort -S bin/{b} | grep -E ' (T|t) ' | tail -6"))
c.close()
