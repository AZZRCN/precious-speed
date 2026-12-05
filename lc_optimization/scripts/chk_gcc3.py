import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect()
print(run(c, "cd /home/azzr/gccg && ls -la; echo '=== gccg_test.py ==='; head -40 gccg_test.py; echo '=== shrink_cpp ==='; file shrink_cpp shrinkc 2>/dev/null; ls -la shrink_cpp shrinkc src include 2>/dev/null | head -30", timeout=300)[1])
c.close()
