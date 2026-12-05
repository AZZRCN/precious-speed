import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
print("=== 谁调用 __cxa_guard_acquire ===")
rc, o, e = run(c, f"cd {R} && objdump -d --line-numbers bin/md_v9 2>/dev/null | grep -B8 'call.*__cxa_guard_acquire' | head -40")
print(o[:1800])
print("\n=== 谁调用 _Znwm (operator new) ===")
rc, o, e = run(c, f"cd {R} && objdump -d --line-numbers bin/md_v9 2>/dev/null | grep -B8 'call.*_Znwm' | head -40")
print(o[:1800])
print("\n=== 谁引用 __gxx_personality_v0 ===")
rc, o, e = run(c, f"cd {R} && objdump -d bin/md_v9 2>/dev/null | grep -B3 'personality' | head -20; "
                  f"readelf -wf bin/md_v9 2>/dev/null | grep -c personality")
print(o[:1200])
c.close()
