import re

for f in [r"E:\lc_boost\work\main_v5.txt", r"E:\lc_boost\work\main_v6.txt"]:
    print("=" * 12, f)
    lines = open(f, encoding="utf-8", errors="replace").read().splitlines()
    for i, l in enumerate(lines):
        if "cmp    $0x10" in l or "cmp    $0x11" in l:
            print("\n".join(lines[max(0, i - 3):i + 4]))
            print("---")
