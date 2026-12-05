import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
run(c, f"cd {R} && printf '0\\n' > /tmp/t0.in", timeout=120)
for b in ["v31","probe","v26"]:
    best=None
    for i in range(6):
        rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < /tmp/t0.in > /dev/null", timeout=300)
        m=re.search(r"(\d+),,cycles", e)
        if m:
            v=int(m.group(1)); best=v if best is None else min(best,v)
    print(f"{b:6s} T=0 startup = {best/1e6:5.3f}M cycles" if best else f"{b} FAIL", flush=True)
print(run(c, f"cd {R} && ldd bin/v31 | wc -l; ldd bin/probe | wc -l")[1])
c.close()
