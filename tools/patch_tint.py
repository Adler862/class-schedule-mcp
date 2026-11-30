"""课程块底色太淡：把透明度抽成 --cb-a，浅色 .09 / 深色 .16 / 手机 .22。

原来固定 6%，深色主题下几乎看不见，格子读起来只有一根左边线。
参考课堂 App 的做法，每门课有一块淡底色，扫一眼就知道"这一格有课"。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def patch(path: Path) -> None:
    s = path.read_text(encoding="utf-8")
    if "--cb-a" in s:
        return

    # 1) 四套主题块都加 --cb-a
    s = s.replace(
        "--accent:#a67d48; --selected:#cbb397; --on-ink:#e8e5e1;",
        "--accent:#a67d48; --selected:#cbb397; --on-ink:#e8e5e1;\n"
        "    --cb-a:.09;   /* 课程块底色强度 */",
    )
    s = s.replace(
        "--accent:#c09a63; --selected:#504b41; --on-ink:#151713;",
        "--accent:#c09a63; --selected:#504b41; --on-ink:#151713;\n"
        "    --cb-a:.17;   /* 深色底上 6% 等于没有，抬到 17% 才看得出块 */",
    )

    # 2) 配色函数用变量
    s = s.replace(
        "return { border: 'hsl(' + hue + ' 18% 45%)', bg: 'hsl(' + hue + ' 18% 45% / .06)' };",
        "return { border: 'hsl(' + hue + ' 24% 52%)', bg: 'hsl(' + hue + ' 26% 50% / var(--cb-a))' };",
    )

    # 3) 手机断点再提一档（小屏更需要块感）
    s = s.replace(
        "    .cell{min-height:74px}",
        "    .cell{min-height:74px}\n    :root{--cb-a:.22}",
    )
    path.write_text(s, encoding="utf-8")
    print(f"{path.name}: 课程块底色强度可调")


if __name__ == "__main__":
    for name in ("tools/single_template.html", "web/index.html"):
        f = ROOT / name
        if f.exists():
            patch(f)
