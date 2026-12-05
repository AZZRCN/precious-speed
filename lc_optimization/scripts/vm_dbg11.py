import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
print(run(c, f"cd {R} && head -2 cases/example_00.in && echo --- && ./bin/addhex_v11 < cases/example_00.in | head -3 && echo --- && head -3 cases/example_00.out")[1])
c.close()
