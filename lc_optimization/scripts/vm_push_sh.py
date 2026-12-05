import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from paramiko import SFTPClient
c = connect()
R = "/home/azzr/lc"
sftp = c.open_sftp()
sftp.put(r"E:\lc_boost\work\measure.sh", f"{R}/measure.sh")
sftp.close()
print(run(c, f"cd {R} && sed -i 's/\\r$//' measure.sh && chmod +x measure.sh && head -3 measure.sh && echo OK")[1])
c.close()
