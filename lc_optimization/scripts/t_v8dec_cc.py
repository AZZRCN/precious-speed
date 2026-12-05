import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, REMOTE
c = connect()
cmd = f'''cd {REMOTE}
for b in carry_chain_00 carry_chain_02; do
echo ====$b====
./bin/adddec_v8dec < cases_ad/$b.in > out/v8dec.tmp
python3 - <<PY
a=open('cases_ad/$b.in').read().splitlines()
b=open('cases_ad/$b.out').read().splitlines()
c=open('out/v8dec.tmp').read().splitlines()
print('lines',len(a),len(b),len(c))
n=0
for i,(x,y) in enumerate(zip(b,c)):
    if x!=y:
        print('mismatch idx',i)
        print('IN :',repr(a[i+1]))
        print('EXP:',repr(x))
        print('GOT:',repr(y))
        n+=1
        if n>=3: break
PY
done
'''
run(c, cmd, timeout=180)
c.close()
