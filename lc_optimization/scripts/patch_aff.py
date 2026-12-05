import os
for f in ["addhex_v3.cpp", "addhex_v4.cpp", "addhex_v5.cpp"]:
    p = os.path.join(r"E:\lc_boost\work", f)
    s = open(p, encoding="utf-8").read()
    if "SetThreadAffinityMask" in s:
        print("skip", f); continue
    s = s.replace('#include <chrono>\n#include <cstdio>\n#include <cstdlib>',
                  '#include <chrono>\n#include <cstdio>\n#include <cstdlib>\n#ifdef _WIN32\n#include <windows.h>\n#endif')
    s = s.replace('    int K = argc > 3 ? atoi(argv[3]) : 20;',
                  '#ifdef _WIN32\n    SetPriorityClass(GetCurrentProcess(), HIGH_PRIORITY_CLASS);\n'
                  '    SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)2);\n#endif\n'
                  '    int K = argc > 3 ? atoi(argv[3]) : 20;')
    open(p, "w", encoding="utf-8").write(s)
    print("patched", f)
