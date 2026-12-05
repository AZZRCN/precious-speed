import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
put(c, r"E:\lc_boost\work\advd_run.py", f"{R}/src/advd_run.py")
rc, o, e = run(c, f"cd {R} && python3 src/advd_run.py", timeout=3600)
print(o[-4000:])
print("[stderr]", e[-2000:])
print("RC", rc)
c.close()
