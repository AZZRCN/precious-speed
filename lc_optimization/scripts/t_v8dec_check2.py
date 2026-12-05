import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put, REMOTE
c = connect()
put(c, r"E:\lc_boost\work\ADD_DEC_v8_dec.cpp", f"{REMOTE}/src/ADD_DEC_v8_dec.cpp")
run(c, f"cd {REMOTE} && g++ -O2 -std=c++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/adddec_v8dec src/ADD_DEC_v8_dec.cpp && echo COMPILED", timeout=180)
cmd = f'''cd {REMOTE}
pkill -9 -f '[l]c/bin/' 2>/dev/null
fail=0
for f in cases_ad/*.in; do
  b=${{f%.in}}
  ./bin/adddec_v8dec < "$f" > out/v8dec.tmp 2>/dev/null
  if ! cmp -s out/v8dec.tmp "$b.out"; then
    echo "FAIL $b"; fail=$((fail+1))
  fi
done
echo "FAILCOUNT=$fail"
echo ---line471---
sed -n '471p' cases_ad/medium_00.in
sed -n '471p' cases_ad/medium_00.out
'''
run(c, cmd, timeout=300)
c.close()
