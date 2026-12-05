import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && ls cases_dd | head -20; echo ---; diff -q src/DIV_DEC_orig.cpp src/divdec_orig.cpp; wc -l src/DIV_DEC_orig.cpp src/divdec_orig.cpp; echo ---; grep -n 'absDivBasicCore\\|absDivNewtonCore1\\|absSubMul1\\|absDivRem\\|mu_div\\|burnikel' src/DIV_DEC_orig.cpp | head -40", timeout=600, quiet=True)
print(o)
c.close()
