import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
cmd = ("cd " + R + " && readelf --debug-dump=frames bin/slim4 > /tmp/fr.txt 2>&1; "
       "grep -c FDE /tmp/fr.txt; grep -n LSDA /tmp/fr.txt | head -10; echo ---; "
       "python3 - <<'EOF'\n"
       "import re\n"
       "cur=None\n"
       "for l in open('/tmp/fr.txt', errors='replace'):\n"
       "    m=re.match(r'^([0-9a-f]{8,16}) ', l)\n"
       "    if m: cur=l.strip()\n"
       "    if 'LSDA' in l: print(cur); print(l.strip())\n"
       "EOF")
rc, o, e = run(c, cmd, timeout=900, quiet=True)
print(o[:3000])
print(e[:500])
c.close()
