import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\decl_parse_test.cpp", f"{R}/src/dpt.cpp"); sftp.close()
run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/dpt src/dpt.cpp 2>&1 | head -5", timeout=300)
print(run(c, f"cd {R} && ./bin/dpt", timeout=120)[1])
c.close()
