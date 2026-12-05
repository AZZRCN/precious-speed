import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
nines = "9" * 62
lines = ["1 99", "1 " + nines, "1 " + "9" * 63]
for k in (1, 2, 3):
    body = "\\n".join(lines[:k])
    rc, o, e = run(c, f"cd {R} && printf '{k}\\n{body}\\n' > /tmp/L{k}.in && ./bin/v10 < /tmp/L{k}.in > /tmp/L{k}.out; echo RC=$?; wc -c /tmp/L{k}.out; od -c /tmp/L{k}.out | head -4", timeout=600)
    print("=== T=%d" % k)
    print(o)
    rc, o2, e2 = run(c, f"cd {R} && ./bin/v7 < /tmp/L{k}.in > /tmp/L{k}v7.out; echo V7RC=$?; wc -c /tmp/L{k}v7.out", timeout=600)
    print(o2)
c.close()
