import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put, REMOTE
c=connect()
put(c, r"E:\lc_boost\work\alignr_test.cpp", f"{REMOTE}/src/alignr_test.cpp")
run(c, f"cd {REMOTE} && g++ -O2 -march=znver3 -o bin/alignr_test src/alignr_test.cpp && ./bin/alignr_test")
c.close()
