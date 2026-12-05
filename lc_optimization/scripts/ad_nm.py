import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, f"cd {R} && echo '--- v10 symbols (outline check) ---'; nm -C bin/v10 | grep -iE 'emit|writeI64|decParse' ; echo '--- v7 symbols ---'; nm -C bin/v7 | grep -iE 'emit|writeI64|decParse'; echo '--- done ---'", timeout=600)
print(o)
c.close()
