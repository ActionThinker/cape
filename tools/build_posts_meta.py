# -*- coding: utf-8 -*-
"""P0 数据生成：文章元数据 / 搜索索引 / 作者（writers）。

输出:
  data/posts_meta.json    key=url → {byline,date,year,cats,countries,chars,read,cover,images}
  data/search_index.json  list  → {t,u,d,y,a,c,e,co}
  data/writers.json       list  → {name,count,slug,url}
  content/writers/<slug>/index.md  + content/writers/_index.md  （作者页，自动生成）
用法: python tools/build_posts_meta.py
"""
import os, io, re, json, shutil, sys, urllib.parse
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, "content", "post")
DATA = os.path.join(ROOT, "data")
WRITERS = os.path.join(ROOT, "content", "writers")

sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_world_map as wm  # COMPILED 国家正则

# /img/opt/<hash>.webp → /wp-content/uploads/... 反查（optimize_images.py 瘦身后的正文图仍能认出原图）
_OPT_REV = {}
_OPT = {}
try:
    _o = json.load(io.open(os.path.join(DATA, "img_opt.json"), encoding="utf-8"))
    _OPT_REV = {v: k for k, v in _o.items()}
    _OPT = _o
except Exception:
    pass


def read(fn):
    with io.open(fn, encoding="utf-8", errors="ignore") as f:
        return f.read()


def fm(text):
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    return m.group(1) if m else ""


def field(head, name):
    m = re.search(r"^" + name + r":\s*(.*)$", head, re.M)
    if not m:
        return ""
    v = m.group(1).strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        v = v[1:-1]
    return v


def list_field(head, name):
    m = re.search(r"^" + name + r":\s*\n((?:\s+-\s*.+\n?)+)", head, re.M)
    if not m:
        return []
    return [x.strip().strip("'\"") for x in re.findall(r"-\s*(.+)", m.group(1))]


# ---- 正文署名提取（与 build_archive_data 同逻辑）----
# 署名清洗后的别名归一（合并同名变体 / 去掉 @、][1、身份后缀等脏数据）
BYLINE_ALIASES = {
    "Zhaoxuan 赵轩": "赵轩",
    "李莹莹lynee": "李莹莹",
    "习婉钰Betty": "习婉钰",
    "Antonio": "Antonio Zhu",
    "Antonio在路上": "Antonio Zhu",
    "钠家Antonio": "Antonio Zhu",
    "港漂种子发起人 韩雨筱": "韩雨筱",
    "张曼玲 中国文化大学交换生": "张曼玲",
    "郑逸曦 新加坡管理大学": "郑逸曦",
    "茄而Carrie": "茄而",
    "山卉": "赵山卉",
    "Danny": "舟山Danny",
    "舟山danny": "舟山Danny",
    "Dear——33": "Dear-33",
    "dear&#8211": "Dear-33",
    "Dear–33": "Dear-33",
}


def clean_byline(raw):
    s = raw.replace("&nbsp;", " ").replace(chr(160), " ")
    s = re.sub(r"<[^>]*>", " ", s).strip()
    for _ in range(2):
        s = re.sub(r"^(文|图|文字|摄影|图片)\s*[/／|]\s*", "", s).strip()
        s = re.sub(r"^(文|图)\s*[:：]\s*", "", s).strip()
    s = re.split(r"[，,。;；:：|\n]", s)[0]
    s = re.split(r"\s+(?:编辑|图|文字|摄影|来自|现为|现就读|就读|是)\b", s)[0]
    s = re.split(r"[（(）)]", s)[0]
    s = re.sub(r"\]\[\d+\]?", "", s)          # markdown 引用残留 [Name][1] → Name
    s = s.strip().strip("*").strip()
    s = s.strip("[]* ").strip()                # 先剥掉 markdown 方括号 / 星号
    s = s.lstrip("@＠ ").strip()               # 微博 @ 前缀
    s = s.strip("[]* ").strip()
    s = re.sub(r"\s+", " ", s)
    if s in BYLINE_ALIASES:
        s = BYLINE_ALIASES[s]
    return s


def extract_byline(body):
    top = body[:1500].replace("&nbsp;", " ").replace(" ", " ")
    top = re.sub(r"<[^>]*>", " ", top)
    m = (re.search(r"文\s*[/／|]\s*([^\n]+)", top)
         or re.search(r"(?:作者|文)\s*[:：]\s*([^\n]+)", top)
         or re.search(r"^\s*([^\n]{2,14})\s*[/／]\s*文\s*$", top, re.M)
         or re.search(r"^\s*by\s+([^\n]+)", top, re.I | re.M))
    if not m:
        return ""
    nm = clean_byline(m.group(1))
    return nm if 1 <= len(nm) <= 16 else ""


def author_slug(name):
    s = name.strip().lower().replace(" ", "-")
    s = re.sub(r"[^0-9a-z一-鿿\-]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s or "anon"


def main():
    meta = {}
    search = []
    bylines = Counter()

    for fn in os.listdir(POSTS):
        if not fn.endswith(".md"):
            continue
        text = read(os.path.join(POSTS, fn))
        head = fm(text)
        if re.search(r"^draft:\s*true", head, re.M):
            continue
        parts = text.split("---", 2)
        body = parts[2] if len(parts) > 2 else text
        url = field(head, "url")
        if not url:
            url = "/post/" + fn[:-3].lower().replace(" ", "-") + "/"
        title = field(head, "title")
        date = field(head, "date")[:10]
        excerpt = field(head, "excerpt")
        cats = list_field(head, "categories")
        tags = list_field(head, "tags")
        byline = extract_byline(body)
        cover = field(head, "featured_image")

        plain = re.sub(r"<[^>]+>", " ", body)
        plain = re.sub(r"\s+", " ", plain).strip()
        chars = len(plain)

        # 本地正文图
        imgs = []
        for src in re.findall(r'src=["\']([^"\']+?\.(?:jpe?g|png|gif|webp))["\']', body, re.I):
            m = re.search(r"(/wp-content/uploads/.+)$", src)
            if m:
                p = m.group(1)
            else:
                p = _OPT_REV.get(src, "")
                if not p:
                    continue
            if p in imgs:
                continue
            if os.path.exists(os.path.join(ROOT, "content", p.lstrip("/"))) or \
               os.path.exists(os.path.join(ROOT, "static", p.lstrip("/"))):
                imgs.append(p)

        # 国家
        body_plain = re.sub(r"<[^>]+>", " ", body)
        hits = []
        for name, pat, cont, ne in wm.COMPILED:
            c = len(pat.findall(body_plain))
            if c:
                hits.append((c, name))
        hits.sort(key=lambda x: (-x[0], x[1]))
        countries = [n for c, n in hits[:4]]

        meta[url] = {
            "title": title,
            "byline": byline,
            "date": date,
            "year": date[:4],
            "cats": cats,
            "countries": countries,
            "chars": chars,
            "read": max(1, round(chars / 400)),
            "cover": cover,
            "images": imgs,
        }
        if byline:
            bylines[byline] += 1
        search.append({
            "t": title, "u": url, "d": date, "y": date[:4],
            "a": byline, "c": cats, "e": excerpt[:110], "co": countries[:3],
            "g": tags, "im": _OPT.get(cover, cover) if cover else "",
        })

    # ---- 预计算 related / same_author（免得 Hugo 模板 O(n²) 拖慢构建）----
    order = sorted(meta.keys(), key=lambda u: meta[u]["date"], reverse=True)
    for u in order:
        mu = meta[u]
        cats = set(mu["cats"])
        sa = []
        if mu["byline"]:
            for v in order:
                if v != u and meta[v]["byline"] == mu["byline"]:
                    sa.append({"u": v, "t": meta[v]["title"], "d": meta[v]["date"]})
                    if len(sa) >= 4:
                        break
        mu["same_author"] = sa
        sa_urls = set(x["u"] for x in sa)
        rel = []
        for v in order:
            if v == u or v in sa_urls:
                continue
            if cats & set(meta[v]["cats"]):
                rel.append({"u": v, "t": meta[v]["title"], "d": meta[v]["date"]})
                if len(rel) >= 5:
                    break
        mu["related"] = rel

    # ---- writers ----
    writers = []
    used = set()
    for name, cnt in bylines.most_common():
        slug = author_slug(name)
        base = slug
        i = 2
        while slug in used:
            slug = "%s-%d" % (base, i)
            i += 1
        used.add(slug)
        writers.append({
            "name": name, "count": cnt, "slug": slug,
            "url": "/writers/" + slug + "/",
        })

    # 作者的 post 列表（按日期倒序）
    by_writer = {}
    for u in order:
        b = meta[u]["byline"]
        if b:
            by_writer.setdefault(b, []).append({"u": u, "t": meta[u]["title"], "d": meta[u]["date"]})
    for w in writers:
        w["posts"] = by_writer.get(w["name"], [])

    # 生成 content/writers/
    if os.path.isdir(WRITERS):
        shutil.rmtree(WRITERS)
    os.makedirs(WRITERS)
    io.open(os.path.join(WRITERS, "_index.md"), "w", encoding="utf-8", newline="").write(
        '---\ntitle: "写这些字的人"\ntype: writers\n---\n')
    for w in writers:
        d = os.path.join(WRITERS, w["slug"])
        os.makedirs(d)
        fm_text = ('---\ntitle: %s\ntype: writers\nbyline: %s\nurl: "%s"\n---\n'
                   % (json.dumps(w["name"], ensure_ascii=False),
                      json.dumps(w["name"], ensure_ascii=False), w["url"]))
        io.open(os.path.join(d, "index.md"), "w", encoding="utf-8", newline="").write(fm_text)

    os.makedirs(DATA, exist_ok=True)
    json.dump(meta, io.open(os.path.join(DATA, "posts_meta.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    json.dump(search, io.open(os.path.join(DATA, "search_index.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    os.makedirs(os.path.join(ROOT, "static"), exist_ok=True)
    json.dump(search, io.open(os.path.join(ROOT, "static", "search-index.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    json.dump(writers, io.open(os.path.join(DATA, "writers.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("posts_meta:", len(meta), "| with byline:", sum(1 for v in meta.values() if v["byline"]),
          "| with local imgs:", sum(1 for v in meta.values() if v["images"]))
    print("writers:", len(writers), "| top:", [(w["name"], w["count"]) for w in writers[:8]])


if __name__ == "__main__":
    main()
