import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
cmd = ("cd " + R + " && python3 - <<'EOF'\n"
       "import glob, os\n"
       "for f in sorted(glob.glob('cases_ad/*.in')):\n"
       "    d = open(f,'rb').read()\n"
       "    lines = d.split(b'\\n')\n"
       "    T = int(lines[0])\n"
       "    maxlen = max((len(x) for x in lines[1:1+T]), default=0)\n"
       "    maxtok = 0\n"
       "    for x in lines[1:1+T]:\n"
       "        for t in x.split(b' '):\n"
       "            maxtok = max(maxtok, len(t.lstrip(b'-')))\n"
       "    print('%-24s T=%-7d bytes=%-9d maxline=%-8d maxtoken=%d' % (os.path.basename(f), T, len(d), maxlen, maxtok))\n"
       "EOF")
rc, o, e = run(c, cmd, timeout=900, quiet=True)
print(o)
print(e[:500])
c.close()
