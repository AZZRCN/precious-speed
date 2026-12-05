import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
for name in ("MUL_HEX","DIV_HEX"):
    for std in ("c++23","gnu++23"):
        rc,o,e = run(c, f"cd {R} && g++ -O2 -std={std} -DEVAL -DONLINE_JUDGE -march=znver3 -o /tmp/t_{name}_{std} src/OLD_{name}.cpp 2>&1 | grep -E 'error|Error' | head -4; ls /tmp/t_{name}_{std} 2>/dev/null || echo NOBIN", timeout=2400)
        print(f"{name} -std={std}: {o.strip()[:400]}")
c.close()
