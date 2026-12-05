import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vm import connect, run

c = connect()
R = "/home/azzr/lc"
for name in sys.argv[1:]:
    print(f"===== {name}")
    rc, out, err = run(c, f"cd {R} && ./measure.sh {name} 5", timeout=1800)
    rows = []
    for line in out.strip().splitlines():
        p = line.split(",")
        if len(p) == 3 and p[1].isdigit():
            rows.append((p[0], int(p[1]), int(p[2])))
    rows.sort(key=lambda r: -r[1])
    for n, cy, ins in rows[:6]:
        print(f"  {n:22s} {cy:12,d} cycles {ins:12,d} ins")
    print(f"  total cycles {sum(r[1] for r in rows):,d}")
    with open(os.path.join(r"E:\lc_boost\work", f"vm_{name}.csv"), "w") as f:
        for n, cy, ins in rows:
            f.write(f"{n},{cy},{ins}\n")
c.close()
