# -*- coding: utf-8 -*-
"""首页第一屏「每日封面」候选池：有优化封面图、尺寸/体积达标的文章。

输入: static/search-index.json（含 t/u/im）
输出: data/hero_covers.json  [[url, title, img], ...]
用法: python tools/build_hero_covers.py
"""
import io, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SI = os.path.join(ROOT, "static", "search-index.json")
OUT = os.path.join(ROOT, "data", "hero_covers.json")
MIN_W = 500      # 太窄的图放大会糊
MIN_BYTES = 12000

# 不要活动类封面：Meetup/公告/征稿/周刊等栏目 + 活动海报/回顾/招募类标题
EXCLUDE_CATS = {"CAPE Meetup", "CAPE新闻与公告", "CAPE Events", "How to Meetup", "征稿启示", "CAPE周刊"}
EXCLUDE_TITLE = re.compile(
    r"Meetup|播报|回顾|预告|活动|招募|报名|征集|征文|征稿|沙龙|分享会|见面会|讲座|工作坊|年会|聚会|后记|实录|特别策划|上线啦|交流会|研讨会|辩论|比赛",
    re.I,
)

try:
    from PIL import Image
except Exception:
    Image = None


def main():
    idx = json.load(io.open(SI, encoding="utf-8"))
    pool = []
    seen = set()
    dropped = 0
    for it in idx:
        im = it.get("im") or ""
        if not im.startswith("/img/opt/"):
            continue
        if im in seen:
            continue
        title = (it.get("t") or "").strip()
        if not title:
            continue
        cats = it.get("c") or []
        if any(c in EXCLUDE_CATS for c in cats) or EXCLUDE_TITLE.search(title):
            dropped += 1
            continue
        p = os.path.join(ROOT, "static", im.lstrip("/"))
        if not os.path.exists(p):
            continue
        if os.path.getsize(p) < MIN_BYTES:
            continue
        if Image is not None:
            try:
                w, _h = Image.open(p).size
            except Exception:
                continue
            if w < MIN_W:
                continue
        seen.add(im)
        pool.append([it["u"], title, im])

    json.dump(pool, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("hero covers:", len(pool), "| dropped activity/event:", dropped, "| file KB:",
          round(os.path.getsize(OUT) / 1024, 1))


if __name__ == "__main__":
    main()
