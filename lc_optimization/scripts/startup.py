import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
run(c, "printf '0\\n' > /tmp/t0.in")
BINS = ["deliver_v6b", "deliver_dec_v6", "dd_base", "deliver_dec_v3"]
print(f"{'binary':18s} {'T=0 cycles':>12s} {'ldd':>4s} {'relocs':>7s} {'dynsym':>7s} {'size':>8s}  libs")
for b in BINS:
    rc, o, e = run(c, f"cd {R} && ls bin/{b} 2>/dev/null >/dev/null || echo NOBIN")
    if "NOBIN" in o:
        print(f"{b:18s} (missing)")
        continue
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < /tmp/t0.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=300)
    cy = min(int(l.split(",")[0]) for l in (o + e).splitlines() if len(l.split(",")) >= 3 and l.split(",")[0].isdigit())
    rc, o2, e2 = run(c, f"cd {R} && ldd bin/{b} | wc -l; readelf -r bin/{b} 2>/dev/null | wc -l; "
                        f"readelf -s --dyn-syms bin/{b} 2>/dev/null | wc -l; stat -c%s bin/{b}; "
                        f"ldd bin/{b} | awk '{{print $1}}' | tr '\\n' ','")
    parts = [x.strip() for x in o2.splitlines() if x.strip()]
    libs = parts[-1] if parts else ""
    print(f"{b:18s} {cy:12,d} {parts[0]:>4s} {parts[1]:>7s} {parts[2]:>7s} {int(parts[3])//1024:>7d}K  {libs[:70]}")
c.close()
