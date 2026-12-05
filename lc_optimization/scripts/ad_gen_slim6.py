"""slim6/7 v2: file-scope Integer a,b (same names) so main has no local dtors."""
OUT = {
    "slim6": r"E:\lc_boost\work\adddec_slim2.cpp",
    "slim7": r"E:\lc_boost\work\adddec_slim5.cpp",
}
for name, src in OUT.items():
    s = open(src, encoding="latin-1").read()
    old = "    hint::Integer a, b;\n"
    assert old in s, (name, "anchor")
    s = s.replace(old, "")
    idx = s.index("int main(")
    ins = "static hint::Integer a, b;\n\n"
    s = s[:idx] + ins + s[idx:]
    open(r"E:\lc_boost\work\adddec_%s.cpp" % name, "w", encoding="latin-1").write(s)
    print(name, "written")
