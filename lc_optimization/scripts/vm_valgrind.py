import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect()
print("valgrind:", run(c, "which valgrind 2>/dev/null || echo NO-VALGRIND", timeout=120)[1].strip())
print("callgrind:", run(c, "valgrind --tool=callgrind --version 2>/dev/null | head -1 || echo NO", timeout=120)[1].strip())
c.close()
