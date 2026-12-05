p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
rule = """## B0. 编译铁律（2026-12-04 用户强调，最高优先级）
**禁止在本机使用 `-march=native`。** 本机是 Intel，native 会让 G++ 生成 Intel 风味代码（AVX-512、Tiger Lake 调度），测出来的不是判题机的机器码。
判题机真实命令（来自 `library-checker-judge/langs/langs.toml`）：
```
g++ -O2 -std=c++23 -DEVAL -DONLINE_JUDGE -march=native -o main main.cpp -I /opt/ac-library
```
本机等价复现（把 native 换成判题机架构）：
```
g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/X src/X.cpp
```
双保险：交付源码里保留 `#pragma GCC target("avx2,bmi,bmi2,popcnt,lzcnt,tune=znver3")`，即使外部误用 native，热点函数仍按 Zen3 生成。
另：`-march=native` 意味着 `__AVX2__` 在判题机上是**定义**的（Ausp3x 的 `#ifdef __AVX2__` 因此生效）。

"""
s = s.replace("## A. 当前状态（每轮更新）", rule + "## A. 当前状态（每轮更新）")
open(p, "w", encoding="utf-8").write(s)
print("ok")
