import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
put(c, r"E:\lc_boost\work\adv_gen.py", f"{R}/src/adv_gen.py")
run(c, f"cd {R} && rm -rf /tmp/adv && python3 src/adv_gen.py")
c.close()
