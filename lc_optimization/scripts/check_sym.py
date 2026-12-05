import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
run(c, "cd /home/azzr/lc && nm -C bin/v26b | grep -i 'emit\\|hex' ; echo ---; nm -C bin/v31 | grep -i 'emit\\|hex'")
c.close()
