import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "df -h /tmp /home | tail -3; du -sh /tmp/advd /tmp/adv 2>/dev/null; ls /tmp/advd | wc -l", timeout=600)
print(o)
c.close()
