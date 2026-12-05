import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put, REMOTE
c=connect()
put(c, r"E:\lc_boost\work\simd_debug2.cpp", f"{REMOTE}/src/simd_debug2.cpp")
run(c, f"cd {REMOTE} && g++ -O2 -march=znver3 -o bin/simd_debug2 src/simd_debug2.cpp && ./bin/simd_debug2")
c.close()
