import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


srcs = {
    "t_empty": "int main(){return 0;}\n",
    "t_iostream": "#include <iostream>\nint main(){return 0;}\n",
    "t_vector": "#include <vector>\nint main(){std::vector<unsigned short> v; v.resize(10); volatile int x=v[3]; return x;}\n",
    "t_cstdio": "#include <cstdio>\nint main(){return 0;}\n",
}
for n, s in srcs.items():
    with c.open_sftp().open(f"{R}/src/{n}.cpp", "w") as f:
        f.write(s)
c.open_sftp().close()
for n in srcs:
    o = sh(f"cd {R} && g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/{n} src/{n}.cpp 2>&1|head -3; ls bin/{n}")
    best = 1 << 62
    for i in range(5):
        o2 = sh(f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{n} 2>&1 | grep cycles")
        for l in o2.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best = min(best, int(p[0]))
    print("%-12s startup cycles = %d (%.2f M)  ldd: %s" % (n, best, best / 1e6,
          sh(f"cd {R} && ldd bin/{n} | wc -l").strip()))
print("--- nm check ---")
for n in srcs:
    print(n, "global-ctors:", sh(f"cd {R} && nm -C bin/{n} | grep -c '_GLOBAL__sub_I'").strip())
c.close()
