import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


run(c, "pkill -9 -f 'bin/v2' ; true", quiet=True)
print(sh(f"cd {R} && rm -f perf.data && taskset -c 0 perf record -e cycles:u -c 1500 -o perf.data -- bash -c 'for i in {{1..500}}; do ./bin/v2final < cases_ad/small_00.in > /dev/null; done' 2>/tmp/rec.err; tail -2 /tmp/rec.err"))
rc, o2, e2 = run(c, f"cd {R} && perf annotate -i perf.data --stdio --no-source 2>/dev/null", timeout=600, quiet=True)
open(r"E:\lc_boost\work\ann_v2final.txt", "w", encoding="utf-8", errors="replace").write(o2)
print("annotate lines", len(o2.splitlines()))
print(sh(f"cd {R} && objdump -d --no-show-raw-insn bin/v2final > /tmp/dis_v2final.txt; wc -l /tmp/dis_v2final.txt"))
rc, o3, e3 = run(c, f"cd {R} && cat /tmp/dis_v2final.txt", timeout=600, quiet=True)
open(r"E:\lc_boost\work\dis_v2final.txt", "w", encoding="utf-8", errors="replace").write(o3)
c.close()
