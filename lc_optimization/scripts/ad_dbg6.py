import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
cmd = ("cd " + R + " && printf '6\\n"
       "1 99999999999999999999\\n"
       "99999999999999999999 1\\n"
       "123456789012345678901234567890 1\\n"
       "1 123456789012345678901234567890\\n"
       "-123456789012345678901234567890 1\\n"
       "100000000000000000000 99999999999999999999\\n' > /tmp/L6.in && ./bin/v6 < /tmp/L6.in; echo '---v5---'; ./bin/v5final < /tmp/L6.in")
rc, o, e = run(c, cmd, timeout=600)
print(o)
c.close()
