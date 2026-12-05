import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, f"cd {R} && python3 - <<'EOF'\n"
                    f"inp=open('cases_ad/carry_chain_00.in','rb').read().split(b'\\n')\n"
                    f"T=int(inp[0])\n"
                    f"sel=inp[59:64]\n"
                    f"open('/tmp/sel.in','wb').write(str(len(sel)).encode()+b'\\n'+b'\\n'.join(sel)+b'\\n')\n"
                    f"for i,l in enumerate(sel): print(i+59, len(l), l[:40])\n"
                    f"EOF\n"
                    f"echo ---V10---; ./bin/v10 < /tmp/sel.in\n"
                    f"echo ---V7---; ./bin/v7 < /tmp/sel.in", timeout=600)
print(o)
print(e[:800])
c.close()
