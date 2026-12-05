import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && grep -n 'HINT_MINI_HPP\\|^#endif\\|namespace hint\\|快速输出\\|^namespace {' src/v6h.cpp | head -20; echo ---; sed -n '4045,4075p' src/v6h.cpp", timeout=600, quiet=True)
print(o)
c.close()
