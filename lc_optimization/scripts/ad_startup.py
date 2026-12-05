import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


# startup cost: T=0 input
print("=== startup (T=0) ===")
for b in ["v4final", "adddec_orig", "v2final", "final31"]:
    o = sh(f"cd {R} && ls bin/{b} >/dev/null 2>&1 && (for i in 1 2 3 4 5; do printf '0\\n' | taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} > /dev/null 2>>/tmp/st.txt; done; grep cycles /tmp/st.txt | sort -n | head -1; rm -f /tmp/st.txt) || echo MISSING")
    print(b, o.strip())

print("=== global ctors / libs / STL symbols ===")
for b in ["v4final", "final31"]:
    o = sh(f"cd {R} && echo -n '{b} _GLOBAL__sub_I: '; nm -C bin/{b} 2>/dev/null | grep -c '_GLOBAL__sub_I'; echo -n '{b} std:: symbols: '; nm -C bin/{b} 2>/dev/null | grep -c 'std::'; echo -n '{b} ldd: '; ldd bin/{b} | tr '\\n' ' '; echo")
    print(o)
c.close()
