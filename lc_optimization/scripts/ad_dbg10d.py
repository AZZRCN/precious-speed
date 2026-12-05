import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, f"cd {R} && ./bin/v10 < cases_ad/carry_chain_00.in > /tmp/c10.out; ./bin/v7 < cases_ad/carry_chain_00.in > /tmp/c7.out; python3 - <<'EOF'\n"
                    f"a=open('/tmp/c10.out','rb').read().split(b'\\n')\n"
                    f"b=open('/tmp/c7.out','rb').read().split(b'\\n')\n"
                    f"inp=open('cases_ad/carry_chain_00.in','rb').read().split(b'\\n')\n"
                    f"for i,(x,y) in enumerate(zip(a,b)):\n"
                    f"    if x!=y:\n"
                    f"        print('line',i)\n"
                    f"        print('in  :',inp[i+1][:120])\n"
                    f"        print('v10 :',x[:120])\n"
                    f"        print('v7  :',y[:120])\n"
                    f"        break\n"
                    f"EOF", timeout=1200)
print(o)
print(e[:1000])
c.close()
