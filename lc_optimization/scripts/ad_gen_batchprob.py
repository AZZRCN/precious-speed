"""Instrumented probe: count batch vs single iterations on small_00."""
base = open(r"E:\lc_boost\work\adddec_slim6.cpp", encoding="latin-1").read()
# counters
base = base.replace("    const char *p = iCursor;", "    static unsigned long nbatch = 0, nsingle = 0, nslow = 0;\n    const char *p = iCursor;")
base = base.replace("""                    op = adEmitOne(p, isp1, inl1, uint32_t(mn), op, a, b);""",
                    """                    nbatch++;\n                    op = adEmitOne(p, isp1, inl1, uint32_t(mn), op, a, b);""")
base = base.replace("""        op = adEmitOne(p, isp, inl, uint32_t(mn), op, a, b);
        p += inl + 1;
        t -= 1;""",
                    """        nsingle++;\n        op = adEmitOne(p, isp, inl, uint32_t(mn), op, a, b);
        p += inl + 1;
        t -= 1;""")
base = base.replace("""                adSlowLine(a, b);
                p = iCursor;
                op = oCursor;
                t -= 1;
                continue;""",
                    """                nslow++;\n                adSlowLine(a, b);
                p = iCursor;
                op = oCursor;
                t -= 1;
                continue;""")
base = base.replace("""    oCursor = op;
    flushOutput();""",
                    """    oCursor = op;
    flushOutput();
    fprintf(stderr, "BATCH=%lu SINGLE=%lu SLOW=%lu\\n", nbatch, nsingle, nslow);""")
open(r"E:\lc_boost\work\adddec_probe_batch.cpp", "w", encoding="latin-1").write(base)
print("batch probe written")
