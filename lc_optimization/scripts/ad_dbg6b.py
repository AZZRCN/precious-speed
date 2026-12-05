import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
tests = [
    ("-123456789012345678901234567890 1",),
    ("123456789012345678901234567890 1",),
    ("-123456789012345678901234567890 -1",),
    ("-100000000000000000000 99999999999999999999",),
    ("100000000000000000000 -99999999999999999999",),
]
for i, (line,) in enumerate(tests):
    cmd = f"cd {R} && printf '1\\n{line}\\n' > /tmp/one.in && ./bin/v6 < /tmp/one.in && ./bin/v5final < /tmp/one.in"
    rc, o, e = run(c, cmd, timeout=300)
    print(i, line, "=>", o.replace("\n", " | "))
c.close()
