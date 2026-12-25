# -*- coding: utf-8 -*-
"""生成「影像档案」/gallery/ 数据 + 缩略图。
输入: content/post/*.md 的 featured_image 与正文本地图
输出: static/img/gallery/g-XXXX.webp, data/gallery.json, static/gallery.json
用法: python tools/build_gallery.py
"""
import os, io, re, json
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, "content", "post")
THUMB_DIR = os.path.join(ROOT, "static", "img", "gallery")
OUT_DATA = os.path.join(ROOT, "data", "gallery.json")
OUT_STATIC = os.path.join(ROOT, "static", "gallery.json")

THUMB_W = 420

# /img/opt/<hash>.webp → /wp-content/uploads/... 反查（optimize_images.py 瘦身后的正文图仍能认出原图）
_OPT_REV = {}
try:
    _o = json.load(io.open(os.path.join(ROOT, "data", "img_opt.json"), encoding="utf-8"))
    _OPT_REV = {v: k for k, v in _o.items()}
except Exception:
    pass


def find_file(p):
    fp = os.path.join(ROOT, "content", p.lstrip("/"))
    if os.path.exists(fp):
        return fp
    fp = os.path.join(ROOT, "static", p.lstrip("/"))
    return fp if os.path.exists(fp) else None


def main():
    records = []
    seen = {}
    for fn in sorted(os.listdir(POSTS)):
        if not fn.endswith(".md"):
            continue
        text = io.open(os.path.join(POSTS, fn), encoding="utf-8", errors="ignore").read()
        parts = text.split("---", 2)
        head = parts[1] if len(parts) > 2 else ""
        body = parts[2] if len(parts) > 2 else ""
        if re.search(r"^draft:\s*true", head, re.M):
            continue

        def field(name):
            m = re.search(r"^" + name + r":\s*(.+)$", head, re.M)
            if not m:
                return ""
            v = m.group(1).strip()
            return v.strip("'\"")

        url = field("url")
        if not url:
            continue
        title = field("title")
        date = field("date")[:10]
        year = date[:4]
        cats = re.findall(r"^\s*-\s*(.+)", (re.search(r"^categories:\s*\n((?:\s+-\s*.+\n?)+)", head, re.M) or [None, ""])[1] if re.search(r"^categories:\s*\n((?:\s+-\s*.+\n?)+)", head, re.M) else "", re.M)
        cat = cats[0].strip().strip("'\"") if cats else ""

        imgs = []
        cov = field("featured_image")
        if cov:
            imgs.append(cov)
        for src in re.findall(r'src=["\']([^"\']+?\.(?:jpe?g|png|gif|webp))["\']', body, re.I):
            m = re.search(r"(/wp-content/uploads/.+)$", src)
            if m:
                imgs.append(m.group(1))
            elif src in _OPT_REV:
                imgs.append(_OPT_REV[src])

        for p in imgs:
            if p in seen:
                continue
            fp = find_file(p)
            if not fp:
                continue
            seen[p] = True
            records.append({"p": p, "t": title, "u": url, "y": year, "d": date, "c": cat})

    os.makedirs(THUMB_DIR, exist_ok=True)
    for f in os.listdir(THUMB_DIR):
        if f.startswith("g-") and f.endswith(".webp"):
            os.remove(os.path.join(THUMB_DIR, f))

    out = []
    for i, r in enumerate(records, 1):
        fp = find_file(r["p"])
        try:
            im = Image.open(fp)
            im.load()
        except Exception as e:
            print("skip", r["p"], e)
            continue
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (242, 236, 222))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        w, h = im.size
        if w > THUMB_W:
            nh = max(1, round(h * THUMB_W / w))
            im = im.resize((THUMB_W, nh), Image.LANCZOS)
            w, h = THUMB_W, nh
        name = "g-%04d.webp" % len(out)
        try:
            im.save(os.path.join(THUMB_DIR, name), "WEBP", quality=72, method=4)
        except Exception:
            name = "g-%04d.jpg" % len(out)
            im.save(os.path.join(THUMB_DIR, name), "JPEG", quality=75)
        out.append({"i": name, "o": r["p"], "t": r["t"], "u": r["u"], "y": r["y"], "d": r["d"],
                    "c": r["c"], "w": w, "h": h})

    json.dump(out, io.open(OUT_DATA, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(out, io.open(OUT_STATIC, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    # 原图 → 缩略图 映射（文章页「本文影像」/ 首页影像用）
    json.dump({x["o"]: "/img/gallery/" + x["i"] for x in out},
              io.open(os.path.join(ROOT, "data", "img_thumbs.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)

    sz = sum(os.path.getsize(os.path.join(THUMB_DIR, f)) for f in os.listdir(THUMB_DIR))
    print("gallery images:", len(out), "| thumbs MB:", round(sz / 1048576, 2))
    yrs = {}
    for x in out:
        yrs[x["y"]] = yrs.get(x["y"], 0) + 1
    print("by year:", dict(sorted(yrs.items())))


if __name__ == "__main__":
    main()
