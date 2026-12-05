import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\deliver\ADD_HEX_v13.cpp", f"{R}/src/addhex_v13.cpp"); sftp.close()
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/addhex_v13 src/addhex_v13.cpp 2>/dev/null; ls bin/addhex_v13 || echo NOBIN", timeout=600)[1])
c.close()
