import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
print(run(c, "df -h /tmp | tail -1; du -sh /tmp/advd /tmp/adv 2>/dev/null", timeout=600)[1])
run(c, "rm -rf /tmp/adv /tmp/advd; df -h /tmp | tail -1", quiet=True)
print(run(c, "df -h /tmp | tail -1", timeout=600)[1])
rc, o, e = run(c, f"cd {R} && python3 src/advd_gen.py > /dev/null && python3 src/advd_run.py", timeout=3600)
print(o[-400:], "RC", rc)
c.close()
