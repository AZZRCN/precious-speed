import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
cmd = ("cd " + R + " && python3 - <<'EOF'\n"
       "same=0; mixed=0; bothneg=0; bothpos=0\n"
       "lines=open('cases_ad/small_00.in','rb').read().split(b'\\n')\n"
       "T=int(lines[0])\n"
       "for l in lines[1:1+T]:\n"
       "    a,b=l.split(b' ')\n"
       "    sa=a[:1]==b'-'; sb=b[:1]==b'-'\n"
       "    if sa==sb:\n"
       "        same+=1\n"
       "        if sa: bothneg+=1\n"
       "        else: bothpos+=1\n"
       "    else: mixed+=1\n"
       "print('same',same,'(bothneg',bothneg,'bothpos',bothpos,') mixed',mixed)\n"
       "EOF")
rc, o, e = run(c, cmd, timeout=600)
print(o)
c.close()
