import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && sed -n '/^int main/,$p' src/v6.cpp > /tmp/m6.txt; sed -n '/^int main/,$p' src/v5final.cpp > /tmp/m5.txt; diff -u /tmp/m5.txt /tmp/m6.txt | head -120", timeout=600, quiet=True)
print(o)
c.close()
