import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v11.cpp", f"{R}/src/addhex_v11.cpp"); sftp.close()
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/addhex_v11 src/addhex_v11.cpp 2>&1 | head -25")[1])
c.close()
