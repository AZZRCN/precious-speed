import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
run(c, "cd /home/azzr/lc && ls -la bin/orig_addhex bin/final31 bin/v31 2>&1; echo ---; ls src/ | grep -i orig")
run(c, "cd /home/azzr/lc && ls -la cases/*.in | head -3; du -sh cases")
c.close()
