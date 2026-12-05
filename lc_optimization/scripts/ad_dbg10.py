import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, f"cd {R} && nm -C bin/v10 | grep -i 'emit\\|adEmit\\|writeI64' ; echo ---; ./bin/v10 < cases_ad/example_00.in > /tmp/v10e.out; echo RC=$?; head -12 /tmp/v10e.out; echo ---EXPECTED---; head -12 cases_ad/example_00.out", timeout=600)
print(o)
c.close()
