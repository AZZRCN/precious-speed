# -*- coding: utf-8 -*-
p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
block = """## C2. 交付件稳健性验证（2026-12-04）
三个交付件在 **stdin 是管道**（`cat x | ./bin/x`）时也能正确输出（mmap 失败自动回退 read 循环）：
`addhex_v13` PIPE_OK、`mulhex_mmap` PIPE_OK、`dh_ll11` PIPE_OK。
→ 判题机无论用文件重定向还是管道喂数据，都不会 RE。

## D. 文件地图"""
s = s.replace("## D. 文件地图", block, 1)
open(p, "w", encoding="utf-8").write(s)
print("ok")
