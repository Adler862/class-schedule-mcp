"""格子拉高 + 副标题挪到表格下面。

1. 行高：一大节（两小节）原来 76px，参考课堂 App 那种块大概 100–120px，
   桌面 96px、手机 112px。跨节课程本来就是按 span 占多行，改了行高
   持续时间自然跟着变，不需要另算。
2. 头部那行「示例大学 学生个人课表 · 今天周一 · 第 14 周」挪到表格下面：
   它每天只变一个数字，占着标题区反而不舒服。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MOVE_FROM = "    <p id=\"sub\">加载中…</p>\n"
ANCHOR = '  <div class="grid" id="grid"></div>\n</div>'
MOVE_TO = ANCHOR + '\n\n<p class="subline" id="sub">加载中…</p>'

SUB_CSS = """  .subline{
    margin:-18px 4px 22px;font-size:12.5px;letter-spacing:.04em;
    color:var(--faint);line-height:1.6;
  }
"""


def patch(path: Path) -> None:
    s = path.read_text(encoding="utf-8")
    if 'class="subline"' in s:
        return

    # 1) 从头部摘掉，落到表格下面
    s = s.replace(MOVE_FROM, "")
    s = s.replace(ANCHOR, MOVE_TO, 1)

    # 2) 样式
    s = s.replace("  .cell{min-height:76px;background:var(--surface)}",
                  SUB_CSS + "  .cell{min-height:96px;background:var(--surface)}")

    # 3) 手机断点：再高一档，副标题也跟着收敛
    s = s.replace("    .cell{min-height:74px}",
                  "    .cell{min-height:112px}\n"
                  "    .subline{margin:-10px 2px 16px;font-size:11.5px}")

    path.write_text(s, encoding="utf-8")
    print(f"{path.name}: 行高 96/112，副标题下移")


if __name__ == "__main__":
    for name in ("tools/single_template.html", "web/index.html"):
        f = ROOT / name
        if f.exists():
            patch(f)
