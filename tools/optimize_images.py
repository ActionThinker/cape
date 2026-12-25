# -*- coding: utf-8 -*-
"""网站图片瘦身（加速）：

1. 封面图（posts_meta.cover）、首页精选/影像/hero、正文引用图 → WebP 缩略（宽 ≤ 1200）
   写到 static/img/opt/o-<md5>.webp，映射表 data/img_opt.json（原路径 → 优化后 URL）
2. 改写 content/**/*.md 正文：
   - HTML src/href、Markdown 链接、引用链接定义里的同域绝对地址
     （http(s)://(www.)capechina.org/... 及 `http:// capechina.org/...` 带空格脏链）→ 相对路径
   - 命中的图片路径 → /img/opt/o-xxxx.webp（大图瘦身）
   - <img> 标签缺少 loading 的 → 统一加 loading="lazy" decoding="async"

用法: python tools/optimize_images.py [--apply]
不带 --apply 只统计（不写文件）。
"""
import os, io, re, sys, json, hashlib, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
STATIC = os.path.join(ROOT, "static")
OPT_DIR = os.path.join(STATIC, "img", "opt")
MAP_FILE = os.path.join(ROOT, "data", "img_opt.json")
POSTS_META = os.path.join(ROOT, "data", "posts_meta.json")
ARCHIVE_HOME = os.path.join(ROOT, "data", "archive_home.json")

MAX_W = 1200
BODY_THRESHOLD = 100 * 1024   # 正文引用图 >100KB 才转
PAPER = (242, 236, 222)       # 透明底合成用的纸色


def find_file(path):
    """path: 解码后的 /wp-content/uploads/..."""
    fp = os.path.join(CONTENT, path.lstrip("/"))
    if os.path.exists(fp):
        return fp
    fp = os.path.join(STATIC, path.lstrip("/"))
    return fp if os.path.exists(fp) else None


def is_img_ext(p):
    return p.lower().rsplit(".", 1)[-1] in ("jpg", "jpeg", "png", "webp", "gif", "bmp")


def collect():
    covers, images = set(), set()
    pm = json.load(io.open(POSTS_META, encoding="utf-8"))
    for v in pm.values():
        if v.get("cover"):
            covers.add(v["cover"])
        for i in v.get("images", []):
            images.add(i)
    ah = json.load(io.open(ARCHIVE_HOME, encoding="utf-8"))
    for x in ah.get("featured", []) + ah.get("gallery", []):
        if x.get("image"):
            covers.add(x["image"])
    # content md 引用的 /wp-content/uploads 图片路径（解码后）
    refs = set()
    for root, _, fs in os.walk(CONTENT):
        if "wp-content" in root:
            continue
        for fn in fs:
            if not fn.endswith(".md"):
                continue
            t = io.open(os.path.join(root, fn), encoding="utf-8", errors="ignore").read()
            if not t.startswith("---"):
                continue
            body = t.split("---", 2)[2]
            for m in re.findall(r"/wp-content/uploads/[^\"'\s\)<>]+?\.(?:jpe?g|png|gif|webp)", body, re.I):
                refs.add(urllib.parse.unquote(m))
    return covers, images, refs


def convert(path, fp):
    """返回文件名或 None。"""
    try:
        im = Image.open(fp)
        im.load()
    except Exception as e:
        print("  skip (decode)", path, e)
        return None
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, PAPER)
        bg.paste(im, mask=im.split()[-1])
        im = bg
    elif im.mode != "RGB":
        im = im.convert("RGB")
    w, h = im.size
    if w > MAX_W:
        im = im.resize((MAX_W, max(1, round(h * MAX_W / w))), Image.LANCZOS)
    name = "o-" + hashlib.md5(path.encode("utf-8")).hexdigest()[:10] + ".webp"
    out = os.path.join(OPT_DIR, name)
    im.save(out, "WEBP", quality=72, method=4)
    return name, os.path.getsize(out), os.path.getsize(fp)


# ---------------- content 改写 ----------------

DOM = r"https?://\s*(?:www\.)?capechina\.org"
RE_ATTR = re.compile(r'(?P<pre>\b(?:src|href)\s*=\s*)(?P<q>["\'])(?P<url>[^"\']*?)(?P=q)', re.I)
RE_REF = re.compile(r'^(?P<pre>[ \t]*\[[^\]]+\]:[ \t]*)(?P<url>\S+)(?P<tail>.*)$', re.M)
RE_MDL = re.compile(r'(?P<pre>\]\(\s*<?)(?P<url>' + DOM + r'/[^)\s>]+)(?P<tail>>?\s*\))')
RE_DOM = re.compile(r'^' + DOM + r'(?P<rest>/.*)$', re.I)
RE_WP = re.compile(r'^/wp-content/uploads/')
RE_IMG = re.compile(r'<img\b[^>]*>', re.I)


def xform_url(url, opt):
    """返回新 URL；不改则返回 None。"""
    m = RE_DOM.match(url)
    if m:
        rest = m.group("rest")
        key = urllib.parse.unquote(rest.split("#")[0].split("?")[0])
        if key in opt:
            return opt[key]
        return rest
    if RE_WP.match(url):
        key = urllib.parse.unquote(url.split("#")[0].split("?")[0])
        if key in opt:
            return opt[key]
    return None


def rewrite_body(body, opt):
    n = {"attr": 0, "ref": 0, "mdl": 0, "lazy": 0}

    def a_sub(m):
        new = xform_url(m.group("url"), opt)
        if new is None:
            return m.group(0)
        n["attr"] += 1
        return m.group("pre") + m.group("q") + new + m.group("q")

    body = RE_ATTR.sub(a_sub, body)

    def r_sub(m):
        new = xform_url(m.group("url"), opt)
        if new is None:
            return m.group(0)
        n["ref"] += 1
        return m.group("pre") + new + m.group("tail")

    body = RE_REF.sub(r_sub, body)

    def m_sub(m):
        new = xform_url(m.group("url"), opt)
        if new is None:
            return m.group(0)
        n["mdl"] += 1
        return m.group("pre") + new + m.group("tail")

    body = RE_MDL.sub(m_sub, body)

    def img_sub(m):
        tag = m.group(0)
        if "loading=" in tag.lower():
            return tag
        n["lazy"] += 1
        return '<img loading="lazy" decoding="async"' + tag[4:]

    body = RE_IMG.sub(img_sub, body)
    return body, n


def main():
    apply = "--apply" in sys.argv
    covers, images, refs = collect()
    cand = {}
    for p in covers:
        cand[p] = "cover"
    for p in images | refs:
        cand.setdefault(p, "body")

    todo = []
    for p, kind in cand.items():
        if not is_img_ext(p) or p.lower().endswith(".gif"):
            continue
        fp = find_file(p)
        if not fp:
            continue
        sz = os.path.getsize(fp)
        if kind == "cover" or sz > BODY_THRESHOLD:
            todo.append((p, fp, sz, kind))

    print("candidates:", len(cand), "| to convert:", len(todo),
          "| (covers %d, big body %d)" % (sum(1 for t in todo if t[3] == "cover"),
                                          sum(1 for t in todo if t[3] != "cover")))
    todo.sort(key=lambda x: -x[2])

    opt = {}
    if apply:
        os.makedirs(OPT_DIR, exist_ok=True)

    def work(item):
        p, fp, sz, kind = item
        try:
            name, nsz, osz = convert(p, fp)
        except Exception as e:
            print("  error", p, e)
            return None
        return p, name, nsz, osz

    done = 0
    if apply:
        with ThreadPoolExecutor(max_workers=4) as ex:
            for r in ex.map(work, todo):
                if not r:
                    continue
                p, name, nsz, osz = r
                opt[p] = "/img/opt/" + name
                done += 1
                if done % 100 == 0:
                    print("  converted", done, "/", len(todo))
        json.dump(opt, io.open(MAP_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print("map:", MAP_FILE, "entries", len(opt))
    else:
        print("dry-run: would convert", len(todo))

    # 改写 content
    files = 0
    tot = {"attr": 0, "ref": 0, "mdl": 0, "lazy": 0}
    for root, _, fs in os.walk(CONTENT):
        if "wp-content" in root:
            continue
        for fn in fs:
            if not fn.endswith(".md"):
                continue
            p = os.path.join(root, fn)
            t = io.open(p, encoding="utf-8", errors="ignore").read()
            if not t.startswith("---"):
                continue
            parts = t.split("---", 2)
            if len(parts) < 3:
                continue
            nb, n = rewrite_body(parts[2], opt if apply else {})
            if not apply:
                # dry-run：仍统计能改写多少（用空 opt 只能统计 lazy）
                continue
            if nb != parts[2]:
                files += 1
                for k in tot:
                    tot[k] += n[k]
                io.open(p, "w", encoding="utf-8", newline="").write(parts[0] + "---" + parts[1] + "---" + nb)
    if apply:
        print("content rewritten files:", files, tot)
    else:
        # dry-run: 统计 lazy 改动数
        lazy = 0
        for root, _, fs in os.walk(CONTENT):
            if "wp-content" in root:
                continue
            for fn in fs:
                if fn.endswith(".md"):
                    t = io.open(os.path.join(root, fn), encoding="utf-8", errors="ignore").read()
                    if t.startswith("---"):
                        b = t.split("---", 2)[2]
                        for m in RE_IMG.finditer(b):
                            if "loading=" not in m.group(0).lower():
                                lazy += 1
        print("dry-run: img to add lazy:", lazy)


if __name__ == "__main__":
    main()
