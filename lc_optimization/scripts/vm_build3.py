import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
for n in ["addhex_v3"]:
    print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{n} src/{n}.cpp; echo RC=$?")[1])
c.close()
