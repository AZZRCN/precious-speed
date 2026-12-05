import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, REMOTE
c = connect()
cmd = f'''cd {REMOTE}
./bin/adddec_v8dec < cases_ad/small_00.in > out/v8dec.tmp
python3 - <<'PY'
a=open('cases_ad/small_00.in').read().splitlines()
b=open('cases_ad/small_00.out').read().splitlines()
c=open('out/v8dec.tmp').read().splitlines()
print('lines',len(a),len(b),len(c))
for i,(x,y) in enumerate(zip(b,c)):
    if x!=y:
        print('first mismatch idx',i)
        print('IN :',repr(a[i+1]))
        print('EXP:',repr(x))
        print('GOT:',repr(y))
        break
PY
'''
run(c, cmd, timeout=180)
c.close()
