import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/mulhex_ll9 src/mulhex_ll9.cpp 2>&1 | head -20")[1])
print(run(c, f"cd {R} && ls -l bin/mulhex_ll9 2>&1")[1])
c.close()
