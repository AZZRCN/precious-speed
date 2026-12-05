import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v2.cpp", encoding="utf-8").read()
OLD = "const bool newton_ok = (abits - bbits) * 10 <= bbits * 9;"
assert OLD in BASE

VARIANTS = {
    # bit-precise criterion: qbits <= 64*nb - 8  (matches v19-A analysis)
    "dh_newton_bit": "const bool newton_ok = (abits - bbits) <= (int64_t)64 * nb - 8;",
}

c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
for name, repl in VARIANTS.items():
    s = BASE.replace(OLD, repl)
    p = rf"D:\lc_bench\{name}.cpp"
    open(p, "w", encoding="utf-8").write(s)
    sftp.put(p, f"{R}/src/{name}.cpp")
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/{name} src/{name}.cpp 2>/dev/null; ls bin/{name} 2>/dev/null || echo NOBIN", timeout=1200)
    print(name, "BUILD", "OK" if "NOBIN" not in out else "FAIL", flush=True)
sftp.close(); c.close()
