import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=600):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return (o + e).strip()


print("=== 1) CPU model / flags ===")
print(sh("grep -m1 'model name' /proc/cpuinfo; grep -o -m1 'avx512f' /proc/cpuinfo || echo 'avx512f: NOT PRESENT in /proc/cpuinfo'"))
print("\n=== 2) -march=znver3 predefined macros (grep avx512) ===")
out = sh(f"cd {R} && g++ -march=znver3 -dM -E - < /dev/null | grep -i avx512 || echo '(no avx512 macros)'")
print(out)
print("\n=== 3) try to compile _mm512_add_epi32 with -march=znver3 ===")
src = '''#include <immintrin.h>
__m512i f(__m512i a, __m512i b) { return _mm512_add_epi32(a, b); }
int main() { return 0; }
'''
with c.open_sftp().open(f"{R}/src/avx512test.cpp", "w") as f:
    f.write(src)
c.open_sftp().close()
out = sh(f"cd {R} && g++ -O2 -std=gnu++23 -march=znver3 -c src/avx512test.cpp -o /tmp/avx512test.o 2>&1 | head -6; echo '--- exit:' $?")
print(out)
print("\n=== 4) native on this VM ===")
out = sh(f"cd {R} && g++ -march=native -dM -E - < /dev/null | grep -c -i avx512 || true; grep -m1 'model name' /proc/cpuinfo")
print(out)
c.close()
