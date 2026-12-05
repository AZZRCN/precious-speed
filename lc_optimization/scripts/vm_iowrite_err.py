import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
print(run(c, f"cd {R} && g++ {F} -o bin/iowrite src/iowrite.cpp 2>&1 | head -12", timeout=600)[1])
c.close()
