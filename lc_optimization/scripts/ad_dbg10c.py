import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
cmd = (f"cd {R} && printf '6\\n123456789012345678901234567890 1\\n"
       f"1 123456789012345678901234567890\\n"
       f"-123456789012345678901234567890 1\\n"
       f"999999999999999999 1\\n"
       f"1 999999999999999999\\n"
       f"123456789012345678901234567890 999999999999999999\\n' > /tmp/long.in && "
       f"./bin/v10 < /tmp/long.in; echo ---V7---; ./bin/v7 < /tmp/long.in; echo ---ORIG---; ./bin/adddec_orig < /tmp/long.in")
rc, o, e = run(c, cmd, timeout=600)
print(o)
c.close()
