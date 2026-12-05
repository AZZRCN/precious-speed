import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, REMOTE
c=connect()
cmd = f'''cd {REMOTE}
printf '3\\n1 9\\n1 99\\n9999999999999999999999999999999 1\\n' > out/tiny.in
./bin/adddec_v8dec < out/tiny.in | od -c | head -20
echo "--- as text ---"
./bin/adddec_v8dec < out/tiny.in
'''
run(c, cmd, timeout=120)
c.close()
