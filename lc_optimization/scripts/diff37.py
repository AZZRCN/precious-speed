import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
run(c, "cd /home/azzr/lc && ./bin/v37 < cases/small_00.in > /tmp/o37.txt; ./bin/v32 < cases/small_00.in > /tmp/o32.txt; cmp /tmp/o32.txt /tmp/o37.txt | head -2")
rc, o, e = run(c, r"""cd /home/azzr/lc && python3 -c "
a=open('/tmp/o32.txt','rb').read().split(b'\n')
b=open('/tmp/o37.txt','rb').read().split(b'\n')
inp=open('cases/small_00.in','rb').read().split(b'\n')
T=int(inp[0])
for i,(x,y) in enumerate(zip(a,b)):
    if x!=y:
        print('line',i,'in :',inp[i+1])
        print('v32:',x)
        print('v37:',y)
        break
"
""", timeout=600)
c.close()
