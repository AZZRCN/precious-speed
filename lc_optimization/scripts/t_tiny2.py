import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put, REMOTE
c=connect()
put(c, r"E:\lc_boost\work\ADD_DEC_v8_dec.cpp", f"{REMOTE}/src/ADD_DEC_v8_dec.cpp")
run(c, f"cd {REMOTE} && g++ -O2 -std=c++23 -march=znver3 -o bin/adddec_v8dec src/ADD_DEC_v8_dec.cpp && echo BUILT", timeout=180)
cmd = f'''cd {REMOTE}
printf '4\\n1 9\\n1 99\\n1000000000000000000000000000000 -999999999999999999999999999999\\n-9999999999999999999999999999999 -1\\n' > out/tiny.in
echo --- text ---
./bin/adddec_v8dec < out/tiny.in
echo --- od ---
./bin/adddec_v8dec < out/tiny.in | od -c | head
'''
run(c, cmd, timeout=120)
c.close()
