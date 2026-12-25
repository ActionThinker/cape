# -*- coding: utf-8 -*-
"""生成首页 data/archive_home.json —— CAPE 十五周年档案馆首页数据。
用法: python tools/build_archive_data.py
"""
import os, io, re, json, urllib.parse
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, "content", "post")
OUT = os.path.join(ROOT, "data", "archive_home.json")

THEMES = [
    ("海外行者分享", "在世界各地的实习、留学与旅行现场"),
    ("CAPE随笔", "观察、思考与日常书写"),
    ("CAPE专栏", "专栏作者的长期书写"),
    ("CAPE Meetup", "线下见面，一起做事"),
    ("编辑推荐", "当年编辑们挑出来的好文章"),
    ("CAPE TALK", "与青年行动者对话"),
    ("探访世界高校", "校园、课堂与教育的另一种可能"),
    ("环球社会创新观察", "社会企业与社会创新的全球现场"),
]

MORE_THEMES = ["中国走出去", "间隔年", "返乡青年", "支教", "环保青年", "创意空间", "CAPE专题", "星星的孩子"]

# 「CAPE 专题」—— 六期主题征文（封面取自征稿启事，点击进入该主题合集）
SPECIALS = [
    {"cat": "中国走出去", "issue": "/2014/03/china-goingout/",
     "desc": "中国企业、NGO 与年轻人走向世界的观察和记录"},
    {"cat": "间隔年", "issue": "/2013/09/gap-year/",
     "desc": "辞职、休学、旅行——把一段时间留给自己"},
    {"cat": "返乡青年", "issue": "/2014/01/returning-youth/",
     "desc": "回到家乡的年轻人，如何重新选择留下或出发"},
    {"cat": "支教", "issue": "/2013/08/support-education/",
     "desc": "短期与长期支教、乡村教育的一线故事和反思"},
    {"cat": "环保青年", "issue": "/2013/11/green-youth/",
     "desc": "在环保行业里工作的年轻人，他们的选择与日常"},
    {"cat": "创意空间", "issue": "/2014/06/creative-space/",
     "desc": "独立书店、社区空间与城市里的青年实践现场"},
]

FEATURED = [
    "/2013/09/talk-with-first-gap-year-man/",
    "/2014/05/haforenzaifeizhou/",
    "/2017/03/the-letter-form-fiji-1/",
    "/2017/12/from-berkeley-to-minerva/",
    "/2018/09/chinese-young-people-and-young-china-an-observation-of-the-united-states-after-90s/",
    "/2018/11/latin-america-startup-opp/",
]

GALLERY = [
    "/2017/03/the-letter-form-fiji-1/",
    "/2013/09/talk-with-first-gap-year-man/",
    "/2014/05/haforenzaifeizhou/",
    "/2013/12/jiaqians-story/",
    "/2013/11/buring-man/",
    "/2014/06/open-a-window-build-a-bridge/",
    "/2017/12/from-berkeley-to-minerva/",
    "/2018/09/chinese-young-people-and-young-china-an-observation-of-the-united-states-after-90s/",
    "/2018/11/latin-america-startup-opp/",
    "/2018/03/the-story-of-gengxin-rural-community-innovation/",
    "/2014/03/in-israel/",
    "/2014/04/hangwei-in-ghana/",
]

# 「CAPE 视角」—— 2011 年最初的几位 + 运营团队的思考与故事记录（金句摘自原文）
SEEDS = [
    {"quote": "当你在积极为别人搭桥的时候，别人也会为你搭桥。",
     "author": "陈露", "role": "CAPE 创办人", "year": "2011",
     "title": "世界之美 其实触手可及", "url": "/2011/07/its-easy-to-touch-the-world/"},
    {"quote": "当你为一件事情坚持到一定的时候，很多人很多事都会为你坚持。",
     "author": "徐广佳", "role": "CAPE 联合发起人", "year": "2011",
     "title": "旅行本身，已是意义", "url": "/2011/07/the-meaning-of-journey/"},
    {"quote": "世界很大，可当走出去了，其实也很小。",
     "author": "Sizzy", "role": "CAPE 联合发起人", "year": "2011",
     "title": "在路上", "url": "/2011/07/on-the-road/"},
    {"quote": "自己之外，有一个很大的世界；中国之内，并不缺乏精彩的故事。",
     "author": "Erica", "role": "CAPE 成员", "year": "2011",
     "title": "自己之外，有一个很大的世界", "url": "/2011/07/there-is-a-big-world-near-us/"},
    {"quote": "有趣的人一多，自然就有好故事。",
     "author": "庄巧祎", "role": "CAPE 主编", "year": "2014",
     "title": "三周年命题作文：开一扇窗，搭一座桥", "url": "/2014/06/open-a-window-build-a-bridge/"},
    {"quote": "任何人的成长都不是一个孤立的故事，而是一群人的相互影响。",
     "author": "陈露", "role": "CAPE 创办人", "year": "2015",
     "title": "让「青年发展」成为重要的社会议题", "url": "/2015/03/youth-development/"},
    {"quote": "重要的不是问题，而是我们面对问题时所采取的行动。",
     "author": "陈露", "role": "CAPE 创办人", "year": "2015",
     "title": "CAPE 2.0：写在 CAPE 四周年", "url": "/2015/06/cape-4-anniversary/"},
    {"quote": "看到的是一个不断积累的自己，和一个不断扩大的世界。",
     "author": "陈柯如", "role": "CAPExSG 发起人", "year": "2014",
     "title": "从 CAPE 到 CAPExSG：连结中国大陆与新加坡", "url": "/2014/06/from-cape-to-capexsg/"},
]


def cat_url(name):
    """Hugo 的分类 term URL：小写 + 空格转连字符，再 percent-encode。"""
    slug = name.lower().replace(" ", "-")
    return "/categories/" + urllib.parse.quote(slug)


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


# --- 正文里的真实作者署名（front matter 的 author 是 WP 编辑账号，不是作者）---
# 支持：文/xxx、文：xxx、作者：xxx、xxx / 文、by xxx
# 签名清洗后别名归一（与 build_posts_meta 同步，合并同名变体 / 去掉 @、][1、身份后缀）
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
    s = raw.replace("&nbsp;", " ").replace(" ", " ")
    s = re.sub(r"<[^>]*>", " ", s).strip()
    for _ in range(2):
        s = re.sub(r"^(文|图|文字|摄影|图片)\s*[/／|]\s*", "", s).strip()
        s = re.sub(r"^(文|图)\s*[:：]\s*", "", s).strip()
    s = re.split(r"[，,。;；:：|\n]", s)[0]
    s = re.split(r"\s+(?:编辑|图|文字|摄影|来自|现为|现就读|就读|是)\b", s)[0]
    s = re.split(r"[（(）)]", s)[0]
    s = re.sub(r"\]\[\d+\]?", "", s)
    s = s.strip().strip("*").strip()
    s = s.strip("[]* ").strip()
    s = s.lstrip("@＠ ").strip()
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


def img_exists(image):
    if not image:
        return False
    p = image.lstrip("/")
    return os.path.exists(os.path.join(ROOT, "content", p)) or os.path.exists(os.path.join(ROOT, "static", p))


posts = []
for fn in os.listdir(POSTS):
    if not fn.endswith(".md"):
        continue
    text = read(os.path.join(POSTS, fn))
    head = fm(text)
    if re.search(r"^draft:\s*true", head, re.M):
        continue
    parts = text.split("---", 2)
    body = parts[2] if len(parts) > 2 else text
    posts.append({
        "title": field(head, "title"),
        "date": field(head, "date")[:10],
        "author": field(head, "author"),
        "byline": extract_byline(body),
        "url": field(head, "url"),
        "image": field(head, "featured_image"),
        "excerpt": field(head, "excerpt"),
        "cats": list_field(head, "categories"),
    })

by_url = {p["url"]: p for p in posts}
years = Counter(p["date"][:4] for p in posts if p["date"])
authors = Counter(p["byline"] for p in posts if p["byline"])  # 正文署名，不是 WP 编辑账号
no_byline = sum(1 for p in posts if not p["byline"])
cats = Counter(c for p in posts for c in p["cats"])

# images under wp-content/uploads
img_count = 0
for r, _, fs in os.walk(os.path.join(ROOT, "content", "wp-content", "uploads")):
    img_count += len(fs)

def clean_excerpt(s, n=92):
    s = re.sub(r"<[^>]+>", "", s or "")
    s = re.sub(r"\s+", " ", s).strip()
    return (s[:n] + "…") if len(s) > n else s

themes = [
    {"name": n, "desc": d, "count": cats.get(n, 0),
     "url": cat_url(n)}
    for n, d in THEMES
]
more = [{"name": n, "count": cats.get(n, 0), "url": cat_url(n)} for n in MORE_THEMES if cats.get(n, 0)]

author_rows = [{"name": a, "count": c} for a, c in authors.most_common(12)]

specials = []
for s in SPECIALS:
    p = by_url.get(s["issue"])
    if not p or not img_exists(p["image"]):
        print("missing special:", s["cat"])
        continue
    specials.append({
        "name": s["cat"], "desc": s["desc"], "url": cat_url(s["cat"]),
        "cover": p["image"], "count": cats.get(s["cat"], 0),
        "issue": p["url"], "issue_title": p["title"],
        "issue_date": p["date"][:7].replace("-", "."),
    })

featured = []
for u in FEATURED:
    p = by_url.get(u)
    if not p:
        print("missing featured:", u)
        continue
    featured.append({
        "title": p["title"], "url": p["url"], "date": p["date"], "author": p["author"],
        "byline": p.get("byline", ""),
        "image": p["image"] if img_exists(p["image"]) else "",
        "excerpt": clean_excerpt(p["excerpt"]),
    })

gallery = []
for u in GALLERY:
    p = by_url.get(u)
    if not p or not img_exists(p["image"]):
        print("missing gallery:", u)
        continue
    gallery.append({"title": p["title"], "url": p["url"], "date": p["date"], "image": p["image"]})

data = {
    "stats": {
        "posts": len(posts),
        "authors": len(authors),
        "images": img_count,
        "images_fmt": format(img_count, ","),
        "years": len(years),
        "first": min(p["date"] for p in posts if p["date"]),
        "last": max(p["date"] for p in posts if p["date"]),
    },
    "years": [{"year": y, "count": years[y], "bar": max(6, round(years[y] / max(years.values()) * 150))} for y in sorted(years)],
    "themes": themes,
    "more_themes": more,
    "categories_all": [{"name": k, "count": v, "url": cat_url(k)} for k, v in cats.most_common()],
    "authors": author_rows,
    "no_byline": no_byline,
    "featured": featured,
    "gallery": gallery,
    "seeds": SEEDS,
    "specials": specials,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with io.open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
print("wrote", OUT)
print("stats:", data["stats"])
print("themes:", [(t["name"], t["count"]) for t in themes])
print("authors:", author_rows[:12])
print("featured:", len(featured), "gallery:", len(gallery), "specials:", len(specials))
