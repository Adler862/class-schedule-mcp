"""手机端地点显示改造：把「东校区云海楼208」压成「云海楼208」，
窄屏显示楼+教室而不是只剩房间号；同时把手机断点的字号与列宽放大。

改三处：
  1. src/semester.py      —— _entry 增加 place 字段（去校区、留楼栋+房间）
  2. tools/single_template.html —— 单元格多一个 <span class="place">，手机断点用它
  3. web/index.html       —— 同一套改动（Flask 版页面保持与单文件一致）
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def patch_semester() -> None:
    p = ROOT / "src/semester.py"
    s = p.read_text(encoding="utf-8")
    if "def short_place" in s:
        return
    helper = '''

def short_place(location):
    """把「东校区云海楼208」压成「云海楼208」——只去掉校区。

    手机上一个格子六七十像素宽，全称塞不下（会变成「东校区…」），
    但只留房间号又不够找教室：楼栋才是第一层信息。
    """
    loc = (location or "").strip()
    if not loc:
        return ""
    return re.sub(r"^(?:东|西|南|北)?校区", "", loc).strip() or loc
'''
    s = s.replace("\n\ndef short_room(location):", helper + "\n\ndef short_room(location):")
    s = s.replace(
        "        'room': short_room(course.get('location', '')),",
        "        'room': short_room(course.get('location', '')),\n"
        "        'place': short_place(course.get('location', '')),",
    )
    s = s.replace(
        "            'room': o.get('room') or short_room(o.get('location', '')),",
        "            'room': o.get('room') or short_room(o.get('location', '')),\n"
        "            'place': short_place(o.get('location', '')),",
    )
    p.write_text(s, encoding="utf-8")
    print("semester.py: 加了 short_place / place 字段")


CELL_OLD = """                   + '<div class="m"><span class="full">' + (c.location || '') + '</span>'
                   + '<span class="short">' + (c.room || c.location || '') + '</span></div>'"""
CELL_NEW = """                   + '<div class="m"><span class="full">' + (c.location || '') + '</span>'
                   + '<span class="place">' + (c.place || c.location || '') + '</span>'
                   + '<span class="short">' + (c.room || c.location || '') + '</span></div>'"""


def patch_cell(path: Path) -> None:
    s = path.read_text(encoding="utf-8")
    if "c.place" in s and 'class="place"' in s:
        return
    if "c.location || ''" in s and "class=\"short\"" in s:
        s = s.replace(
            """<div class="m"><span class="full">${c.location || ''}</span><span class="short">${c.room || c.location || ''}</span></div>""",
            """<div class="m"><span class="full">${c.location || ''}</span><span class="place">${c.place || c.location || ''}</span><span class="short">${c.room || c.location || ''}</span></div>""",
        )
    s = s.replace(CELL_OLD, CELL_NEW)
    path.write_text(s, encoding="utf-8")
    print(f"{path.name}: 单元格加 place")


def patch_mobile_css(path: Path) -> None:
    s = path.read_text(encoding="utf-8")
    # 桌面：place 不显示（桌面空间够，用 full）
    s = s.replace("  .course .m .short{display:none}",
                  "  .course .m .short,.course .m .place{display:none}")
    # 手机断点
    s = s.replace("    .course .m .full{display:none}\n    .course .m .short{display:inline}",
                  "    .course .m .full{display:none}\n"
                  "    /* 窄屏给「楼+教室」：只留房间号找不到教室 */\n"
                  "    .course .m .short{display:none}\n"
                  "    .course .m .place{display:inline}")
    # 列宽与字号：原来 66px 宽、9.5px 字，手机上几乎读不出来
    s = s.replace("    .grid{min-width:528px;grid-template-columns:42px repeat(7,minmax(0,1fr))}",
                  "    .grid{min-width:700px;grid-template-columns:50px repeat(7,minmax(0,1fr))}")
    s = s.replace("    .course .n{font-size:9.5px;line-height:1.25;letter-spacing:-.4px;-webkit-line-clamp:3}",
                  "    .course .n{font-size:11.5px;line-height:1.3;letter-spacing:-.2px;-webkit-line-clamp:3}")
    s = s.replace("    .course .m{font-size:8px;line-height:1.3;letter-spacing:-.2px}",
                  "    .course .m{font-size:9.5px;line-height:1.35;letter-spacing:0;opacity:.92}")
    s = s.replace("    .cell{min-height:65px}", "    .cell{min-height:74px}")
    s = s.replace("    .gt b{font-size:10px;letter-spacing:0}\n    .gt span{font-size:8px;letter-spacing:0}",
                  "    .gt b{font-size:10.5px;letter-spacing:0}\n    .gt span{font-size:8.5px;letter-spacing:0}")
    path.write_text(s, encoding="utf-8")
    print(f"{path.name}: 手机断点调宽放大")


if __name__ == "__main__":
    patch_semester()
    for name in ("tools/single_template.html", "web/index.html"):
        f = ROOT / name
        if f.exists():
            patch_cell(f)
            patch_mobile_css(f)
