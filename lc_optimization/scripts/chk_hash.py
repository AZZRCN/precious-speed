import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
run(c, "cd /home/azzr/lc && sha256sum bin/v31 bin/final31 src/v31_submitted.cpp; ls -la /tmp/adv/*.in | awk '{print $5, $9}'")
rc, o, e = run(c, "cd /home/azzr/lc && cmp bin/v31 bin/final31 && echo BINARIES_IDENTICAL")
c.close()
