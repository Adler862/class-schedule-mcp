"""生成 PWA 图标：从页面左上角那枚 mark 的几何重绘，导出 180/192/512 + maskable。

为什么不用截图：图标要可复现、要能进仓库，用 PIL 按同一套几何画最稳。
mark 的构成：一个圆 + 圆心竖线 + 左侧横线（像"日"的骨架）+ 右上角一段金色弧。
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "docs" / "icons"
BG = "#151713"
INK = "#e8e5e1"
GOLD = "#c09a63"


def draw(size: int, pad_ratio: float = 0.0) -> Image.Image:
    """pad_ratio：遮罩图标要留安全区，内容缩到 (1-2*pad)。"""
    S = 1024
    img = Image.new("RGB", (S, S), BG)
    d = ImageDraw.Draw(img)
    k = 1 - pad_ratio * 2

    cx = cy = S / 2
    r = 330 * k
    w = int(30 * k)          # 线宽
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=w)

    # 圆心竖线
    d.line([cx, cy - r * 0.62, cx, cy + r * 0.62], fill=INK, width=w)
    # 左侧横线（从圆外伸进来一点）
    d.line([cx - r * 1.12, cy, cx - r * 0.02, cy], fill=INK, width=w)

    # 右上角金弧：在整个圆的外侧，像括号一样抱住右上角
    ar = r * 1.16
    ox = cx - r * 0.10
    oy = cy - r * 0.02
    d.arc([ox - ar, oy - ar, ox + ar, oy + ar], start=-74, end=-16, fill=GOLD, width=w)

    return img.resize((size, size), Image.LANCZOS)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("icon-512.png", 512, 0.0),
        ("icon-192.png", 192, 0.0),
        ("apple-touch-icon.png", 180, 0.0),
        ("maskable-512.png", 512, 0.14),   # 内容留 14% 安全区，安卓圆形裁切不切字
    ]
    for name, size, pad in jobs:
        img = draw(size, pad)
        img.save(OUT / name, "PNG", optimize=True)
        print(f"{name}  {size}×{size}  {(OUT / name).stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
