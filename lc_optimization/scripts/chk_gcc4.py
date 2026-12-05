import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect()
print(run(c, "cd /home/azzr/gccg && sed -n '40,120p' gccg_test.py; echo '=== shrinkc --help ==='; ./shrinkc --help 2>&1 | head -25; echo '=== shrink_cpp dir ==='; ls -R shrink_cpp | head -20", timeout=300)[1])
c.close()
