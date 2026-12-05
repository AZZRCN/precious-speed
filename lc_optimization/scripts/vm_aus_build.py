import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

SRC = {
    "aus_addhex": r"E:\lc_boost\_lc\src\414637_addition_of_hex_big_integers_0.005s.cpp",
    "aus_mulhex": r"E:\lc_boost\_lc\src\414636_multiplication_of_hex_big_integers_0.016s.cpp",
    "aus_divhex": r"E:\lc_boost\_lc\src\414628_division_of_hex_big_integers_0.028s.cpp",
}
CASE = {
    "aus_addhex": ("cases", "small_00"),
    "aus_mulhex": ("cases_mh", "fft_killer_00"),
    "aus_divhex": ("cases_dh", "length_ratio_integer_00"),
}
c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
for n, p in SRC.items():
    sftp.put(p, f"{R}/src/{n}.cpp")
sftp.close()
for n in SRC:
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{n} src/{n}.cpp 2>/dev/null; ls bin/{n} 2>/dev/null || echo NOBIN", timeout=1800)
    built = "NOBIN" not in out
    cdir, case = CASE[n]
    ok = "-"
    if built:
        rc, o, e = run(c, f"cd {R} && ./bin/{n} < {cdir}/{case}.in > /tmp/a.txt 2>/dev/null; cmp -s /tmp/a.txt {cdir}/{case}.out && echo SAME || echo DIFF", timeout=900)
        ok = o.strip().splitlines()[-1] if o.strip() else "?"
    print(f"{n:12s} build={'OK' if built else 'FAIL'} correctness({case})={ok}", flush=True)
c.close()
