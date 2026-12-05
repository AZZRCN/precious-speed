import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, f"cd {R} && printf '3\\n1 2\\n47 10\\n-47 10\\n' > /tmp/tiny.in && ./bin/v10 < /tmp/tiny.in; echo ---; ./bin/v7 < /tmp/tiny.in; echo ---; ls -la bin/v10 bin/v7; md5sum bin/v10 bin/v7", timeout=600)
print(o)
c.close()
