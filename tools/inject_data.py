"""把线上页面的课表数据换进本地产物（build_single 之后跑）。

为什么需要它：线上那份 DATA 是由旧版构建生成的，courses 与 weeks 两处都各自
展开了一份课程对象。只给 DATA.courses 补字段没用——渲染走的是 DATA.weeks。

用法：
    python tools/inject_data.py --html /tmp/mob/live.html --dist dist/课表助手.html
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def strip_campus(loc: str) -> str:
    return re.sub(r"^(?:东|西|南|北)?校区", "", (loc or "").strip()) or loc


def enrich(course: dict) -> dict:
    if "place" not in course or not course["place"]:
        course["place"] = strip_campus(course.get("location", ""))
    return course


def extract_data(html: str) -> dict:
    m = re.search(r"var DATA = (\{.*?\});\n", html, re.S)
    if not m:
        raise SystemExit("页面里找不到 var DATA")
    return json.loads(m.group(1))


def enrich_all(data: dict) -> tuple[int, int]:
    n1 = 0
    for c in data.get("courses", []):
        enrich(c)
        n1 += 1
    n2 = 0
    for days in (data.get("weeks") or {}).values():
        for day in days:
            for c in day.get("courses", []):
                enrich(c)
                n2 += 1
    return n1, n2


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", required=True, help="线上页面（本地已下载的 html）")
    ap.add_argument("--dist", required=True, help="要注入的产物 html")
    a = ap.parse_args()

    src = Path(a.html)
    data = extract_data(src.read_text(encoding="utf-8"))
    n1, n2 = enrich_all(data)

    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    p = Path(a.dist)
    s = p.read_text(encoding="utf-8")
    m = re.search(r"var DATA = (\{.*?\});\n", s, re.S)
    if not m:
        raise SystemExit("产物里找不到 var DATA")
    s = s[: m.start(1)] + blob + s[m.end(1) :]
    p.write_text(s, encoding="utf-8")

    meta = data.get("meta", {})
    print(f"注入完成：courses {n1} 条 / weeks 内 {n2} 条")
    print(f"班级 {meta.get('className')} · 课程 {meta.get('totalCourses')} 门 · 第 {meta.get('currentWeek')} 周")
    print(f"产物 {p} · {round(p.stat().st_size / 1024)} KB")


if __name__ == "__main__":
    main()
