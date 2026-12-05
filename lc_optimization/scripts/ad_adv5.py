import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
sftp = c.open_sftp()
with sftp.open(f"{R}/src/advd_run.py", "r") as f:
    t = f.read().decode()
import re
t = re.sub(r'BINS = \[[^\]]*\]', 'BINS = ["v5", "adddec_orig"]', t)
with sftp.open(f"{R}/src/advd_run.py", "w") as f:
    f.write(t)
sftp.close()
rc, o, e = run(c, f"cd {R} && python3 src/advd_run.py", timeout=3600)
print(o[-1500:])
print("RC", rc)
c.close()
