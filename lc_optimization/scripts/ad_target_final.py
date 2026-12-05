# -*- coding: utf-8 -*-
"""Strip the debug prints from the target, install the LF input, then smoke-run CORGE."""
import sys

p = r"E:\lc_boost\work\longpath_target.cpp"
s = open(p, encoding="latin-1").read()
s = s.replace("""        std::fprintf(stderr, "LINE isp=%d inl=%d nega=%d negb=%d na=%d nb=%d\\n", isp, inl, nega, negb, na, nb);\n""", "")
open(p, "w", encoding="latin-1").write(s)
print("debug prints removed:", 'LINE isp' not in s)
# LF input for CORGE
blob = open(r"E:\lc_boost\work\lp_1000x5.in", "rb").read()
open(r"E:\lc_boost\work\longpath_target.in", "wb").write(blob)
print("input bytes", len(blob), "CR present:", b"\r" in blob)
