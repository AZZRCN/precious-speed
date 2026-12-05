import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put, REMOTE
c=connect()
put(c, r"E:\lc_boost\work\simd_debug.cpp", f"{REMOTE}/src/simd_debug.cpp")
run(c, f"cd {REMOTE} && g++ -O2 -march=znver3 -o bin/simd_debug src/simd_debug.cpp && ./bin/simd_debug")
run(c, f"cd {REMOTE} && g++ -O2 -march=znver3 -o bin/adddec_v8dec src/ADD_DEC_v8_dec.cpp && ./bin/adddec_v8dec < cases_ad/carry_chain_00.in > out/v8cc.tmp && python3 -c \"a=open('cases_ad/carry_chain_00.in').read().splitlines();b=open('cases_ad/carry_chain_00.out').read().splitlines();c=open('out/v8cc.tmp').read().splitlines();[(print(i,repr(a[i+1]),repr(x),repr(y))) for i,(x,y) in enumerate(zip(b,c)) if x!=y][:3]\"", timeout=180)
c.close()
