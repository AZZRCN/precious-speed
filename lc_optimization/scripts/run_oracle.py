import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
put(c, r"E:\lc_boost\work\adv_oracle.py", f"{R}/src/adv_oracle.py")
rc, o, e = run(c, f"cd {R} && python3 src/adv_oracle.py", timeout=3600)
print(o)
print("[stderr]", e[:1000])
print("RC", rc)
c.close()
