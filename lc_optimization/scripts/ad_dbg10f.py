import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, f"cd {R} && printf '3\\n1 99\\n1 %s\\n1 %s\\n' \"$(python3 -c 'print(\"9\"*62)')\" \"$(python3 -c 'print(\"9\"*63)')\" > /tmp/L.in && wc -c /tmp/L.in && ./bin/v10 < /tmp/L.in | head -5; echo '---V7---'; ./bin/v7 < /tmp/L.in | head -5", timeout=600)
print(o)
print(e[:500])
c.close()
