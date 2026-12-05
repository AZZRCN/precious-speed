import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && ls src/ | grep -i div; echo ---; ls / | head; echo ---; ls cases_div* 2>/dev/null | head; ls | head -20", timeout=600, quiet=True)
print(o)
c.close()
