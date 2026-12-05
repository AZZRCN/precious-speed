import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, REMOTE

c = connect()
run(c, f"ls -la {REMOTE}/bin/adddec_v8dec")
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
'''
rc, out, err = run(c, cmd, timeout=300)
c.close()
