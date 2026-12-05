import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && objdump -d --no-show-raw-insn bin/v9 | sed -n '/<main>:/,/^$/p' > /tmp/m9.txt; grep -n 'mulx' /tmp/m9.txt | head -12; echo ---; awk 'NR>=1 && /mulx/{print NR\": \"$0}' /tmp/m9.txt | head -6", timeout=900, quiet=True)
print(o)
# print 12 instructions before the first mulx
rc, o2, e2 = run(c, "cd " + R + " && n=$(grep -n 'mulx' /tmp/m9.txt | head -1 | cut -d: -f1); sed -n \"$((n-12)),$((n+6))p\" /tmp/m9.txt", timeout=900, quiet=True)
print(o2)
c.close()
