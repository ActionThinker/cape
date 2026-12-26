# -*- coding: utf-8 -*-
"""首页第一屏「每日封面」候选池：有优化封面图、尺寸/体积达标的文章。

输入: static/search-index.json（含 t/u/im）
输出: data/hero_covers.json  [[url, title, img], ...]
用法: python tools/build_hero_covers.py
"""
import io, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SI = os.path.join(ROOT, "static", "search-index.json")
OUT = os.path.join(ROOT, "data", "hero_covers.json")
MIN_W = 500      # 太窄的图放大会糊
MIN_BYTES = 12000

try:
    from PIL import Image
except Exception:
    Image = None


def main():
    idx = json.load(io.open(SI, encoding="utf-8"))
    pool = []
    seen = set()
    for it in idx:
        im = it.get("im") or ""
        if not im.startswith("/img/opt/"):
            continue
        if im in seen:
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
        title = (it.get("t") or "").strip()
        if not title:
            continue
        seen.add(im)
        pool.append([it["u"], title, im])

    json.dump(pool, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("hero covers:", len(pool), "| file KB:", round(os.path.getsize(OUT) / 1024, 1))


if __name__ == "__main__":
    main()
