import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vm import connect, run, put

c = connect()
R = "/home/azzr/lc"
put(c, r"E:\lc_boost\work\measure.sh", f"{R}/measure.sh")
run(c, f"chmod +x {R}/measure.sh")
for name in sys.argv[1:]:
    src = f"{R}/src/{name}.cpp"
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{name} src/{name}.cpp 2>&1 | head -20; echo RC=$?")
    if "RC=0" not in (out + err):
        print("COMPILE FAIL", name)
c.close()
