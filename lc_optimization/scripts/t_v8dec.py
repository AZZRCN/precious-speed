import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put, REMOTE

c = connect()
run(c, f"mkdir -p {REMOTE}/src {REMOTE}/bin {REMOTE}/out {REMOTE}/cases_ad")
put(c, r"E:\lc_boost\work\ADD_DEC_v8_dec.cpp", f"{REMOTE}/src/ADD_DEC_v8_dec.cpp")
# compile
rc, out, err = run(c, f"cd {REMOTE} && g++ -O2 -std=c++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/adddec_v8dec src/ADD_DEC_v8_dec.cpp 2>&1 | head -60", timeout=180)
print("compile rc", rc)
# list cases
run(c, f"ls {REMOTE}/cases_ad | head -30; echo ---; ls {REMOTE}/cases_ad | wc -l")
c.close()
