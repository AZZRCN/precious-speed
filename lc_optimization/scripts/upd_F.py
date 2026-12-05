p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
add = """
## F. 自动提交能力（2026-12-05 夜间探测）
- Chrome headless + chromedriver 已装在 `E:\chrome`（selenium 4.54 已装），驱动脚本 `work/lc_submit.py`。
- **实测结论：LC 提交页需要登录**。`https://judge.yosupo.jp/problem/<name>` 在无 cookie 的 headless 里只渲染出 `Register` / `Login` 两个按钮，**没有文件上传控件**。
- 所以自动提交还差一步：需要用户的 LC 登录态。两个办法：
  1. 用户提供一个已登录的 Chrome profile 目录 → `Options().add_argument("--user-data-dir=...")`
  2. 用户提供账号密码 → 脚本用 Login 流程登录后提交
- 在此之前，**夜间只能做优化与验证，不能提交**。所有交付件仍是"待用户提交"状态。

"""
s = s.replace("## A. 当前状态（每轮更新）", add + "## A. 当前状态（每轮更新）")
open(p, "w", encoding="utf-8").write(s)
print("ok")
