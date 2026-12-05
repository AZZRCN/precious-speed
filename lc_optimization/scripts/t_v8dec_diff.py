import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, REMOTE
c = connect()
cmd = f'''cd {REMOTE}
for b in example_00 small_00 carry_chain_00 medium_00 sum_zero_00; do
  echo "===== $b ====="
  ./bin/adddec_v8dec < cases_ad/$b.in > out/v8dec.tmp
  diff cases_ad/$b.out out/v8dec.tmp | head -12
done
'''
run(c, cmd, timeout=120)
c.close()
