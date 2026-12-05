import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && grep -n 'zPLR\\|zPR\\|Augmentation' /tmp/fr.txt | head -20; echo ===; grep -c CIE /tmp/fr.txt; echo ===; readelf -r bin/slim4 | grep -i gxx; echo ===; nm -n --defined-only bin/slim4 | tail -20", timeout=900, quiet=True)
print(o)
c.close()
