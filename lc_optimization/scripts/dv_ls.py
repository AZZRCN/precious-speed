import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && ls src/ | head -40; echo ---; ls cases_div 2>/dev/null | head -10; echo ---; ls cases | head -5", timeout=600, quiet=True)
print(o)
c.close()
