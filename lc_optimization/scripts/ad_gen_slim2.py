"""slim2: also delete the unused export hooks + fib_table/fib1/fib2 (they force-emit
the whole FFT/division code and create the only global ctor)."""
src = open(r"E:\lc_boost\work\adddec_slim.cpp", encoding="latin-1").read().split("\n")
# 0-based: line 3991 -> index 3990; delete through line 4090 -> index 4089
assert "_hint_export_absMul" in src[3990], src[3990]
assert src[4090].strip() == "}", src[4090]
out = src[:3990] + src[4090:]
txt = "\n".join(out)
assert "_hint_export_" not in txt and "fib_table" not in txt
open(r"E:\lc_boost\work\adddec_slim2.cpp", "w", encoding="latin-1").write(txt)
print("slim2 written", len(txt))
