# -*- coding: utf-8 -*-
"""生成 CAPE Meetup 数据 data/meetup.json。
数据源: content/post/*.md（68 篇 Meetup 报道/总结/年报）、content/cape-meetup/index.md
用法: python tools/build_meetup_data.py
"""
import os, io, re, json
from collections import Counter

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, "content", "post")
OUT = os.path.join(ROOT, "data", "meetup.json")

CITIES = ["西安", "深圳", "北京", "上海", "广州", "杭州", "成都", "武汉", "南宁", "香港",
          "新加坡", "纽约", "无锡", "珠海", "太原", "昆明", "东莞", "四会", "汕头", "澄海",
          "宁德", "贵港", "呼和浩特", "重庆", "乐山", "舟山"]

FN_MAP = {
    "hangzhou": "杭州", "nyc": "纽约", "wuhan": "武汉", "wuxi": "无锡", "shenzhen": "深圳",
    "chengdu": "成都", "shanghai": "上海", "xian": "西安", "guangzhou": "广州",
    "beijing": "北京", "zhoushan": "舟山", "zhuhai": "珠海", "chenghai": "澄海",
    "singapore": "新加坡", "singapre": "新加坡", "taiyuan": "太原", "nanning": "南宁",
    "guigang": "贵港", "huhehaote": "呼和浩特", "ningde": "宁德", "chongqing": "重庆",
    "leshan": "乐山", "kunming": "昆明", "dongguan": "东莞", "dongguang": "东莞",
    "sihui": "四会", "shantou": "汕头",
}

# 非城市类的 Meetup 文献（不参与城市计数，但保留在档案里）
NON_CITY = {"2012-10-05-fresh-travel.md": "专题", "2013-01-16-cape-travel-1.md": "专题",
            "2013-06-08-cape-yy-meeting-review-1.md": "线上", "2013-11-07-juccce-chenyu.md": "专题",
            "2014-02-28-holidays-migratory-effect.md": "专题", "2014-03-01-my-returing-trip.md": "专题",
            "2014-03-02-youth-self-organization-practice.md": "专题",
            "2014-05-25-cape-meetup-program-2013-annual-report.md": "年报"}

# 滚动照片墙排除：海报 / 封面类，不是现场群像
EXCLUDE_PHOTO = {
    "2012-08-12-cnbloggercamp-hangzhou.md",
    "2013-06-08-cape-yy-meeting-review-1.md",
    "2014-05-20-beijing-412-meetup-review.md",
    "2014-05-25-cape-meetup-program-2013-annual-report.md",
    "2014-08-09-cape-meetup-sihui-summary.md",
}

# 2013 年报里的 7 大主题
TOPIC_GROUPS = [
    {"name": "泛公益", "items": ["社会创新", "公益咨询", "changemaker", "社会企业"]},
    {"name": "青年", "items": ["青年空间", "青年发展", "返乡青年", "青年力量", "青年自组织", "青年文化", "非一线城市青年"]},
    {"name": "生活方式", "items": ["朝九晚六之外", "深夜文化", "旅行", "摄影", "读书"]},
    {"name": "教育", "items": ["开放学习", "大学教育", "蹭课", "创新教育"]},
    {"name": "工作", "items": ["创业", "创客", "分享经济", "新媒体"]},
    {"name": "文化", "items": ["城市文化", "本土文化保育", "非遗保护", "城市创想"]},
    {"name": "心理", "items": ["拖延症", "自我探索", "第三重身份", "年终回首"]},
]

FORMATS = [
    {"name": "实践型", "desc": "从实践行动出发，基于具体问题或项目发起主题探讨，邀请有实战经验的嘉宾分享，号召下一步行动。最常见。"},
    {"name": "分享型", "desc": "邀请 1–3 位分享者围绕某个话题深度分享，如「两个姑娘重走丝绸之路」分享会。"},
    {"name": "体验型", "desc": "强调参与体验，场所可以是移动的、户外的：CAPE Walk 城市探索、新加坡「黑暗中的对话」工作坊。"},
    {"name": "线上分享会", "desc": "打破地域限制：活动经验交流（如何发起一场有价值的 Meetup）或与伙伴合作的跨地域主题分享。"},
]


def read(fn):
    with io.open(fn, encoding="utf-8", errors="ignore") as f:
        return f.read()


def field(head, name):
    m = re.search(r"^" + name + r":\s*(.*)$", head, re.M)
    if not m:
        return ""
    v = m.group(1).strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        v = v[1:-1]
    return v


def detect_city(title, fn):
    for c in CITIES:
        if c in title:
            return c
    if "魔都" in title:
        return "上海"
    if "CAPExNYC" in title:
        return "纽约"
    low = fn.lower()
    for k, v in FN_MAP.items():
        if k in low:
            return v
    return ""


def main():
    rows = []
    for fn in os.listdir(POSTS):
        if not fn.endswith(".md"):
            continue
        text = read(os.path.join(POSTS, fn))
        parts = text.split("---", 2)
        head = parts[1] if len(parts) > 2 else ""
        title = field(head, "title")
        if not ("CAPE Meetup" in head or "Meetup" in title or "播报" in title):
            continue
        city = detect_city(title, fn)
        kind = NON_CITY.get(fn, "")
        if not city and kind:
            city = kind
        rows.append({
            "date": field(head, "date")[:10],
            "title": title,
            "url": field(head, "url"),
            "city": city,
            "image": field(head, "featured_image"),
            "fn": fn,
        })

    rows.sort(key=lambda r: r["date"])

    # 滚动照片墙：Meetup 文章封面图（本地存在、横向、≥400px、排除海报）；生成 440px 缩略图
    THUMB_DIR = os.path.join(ROOT, "static", "img", "meetup")
    os.makedirs(THUMB_DIR, exist_ok=True)
    for f in os.listdir(THUMB_DIR):
        if f.startswith("meetup-") and (f.endswith(".jpg") or f.endswith(".webp")):
            os.remove(os.path.join(THUMB_DIR, f))
    photos = []
    for r in rows:
        img = r.pop("image", "")
        fn = r.pop("fn", "")
        if not img or fn in EXCLUDE_PHOTO:
            continue
        if r["city"] in NON_CITY.values():
            continue
        fp = os.path.join(ROOT, "content", img.lstrip("/"))
        if not os.path.exists(fp):
            fp = os.path.join(ROOT, "static", img.lstrip("/"))
        if not os.path.exists(fp):
            continue
        try:
            im = Image.open(fp).convert("RGB")
            w, h = im.size
        except Exception:
            continue
        if w < 400 or h > w:
            continue
        if w > 360:
            im = im.resize((360, max(1, round(h * 360 / w))), Image.LANCZOS)
        name = "meetup-%02d.webp" % (len(photos) + 1)
        im.save(os.path.join(THUMB_DIR, name), "WEBP", quality=70, method=4)
        photos.append({"image": img, "thumb": "/img/meetup/" + name, "city": r["city"],
                       "title": r["title"], "url": r["url"]})

    city_counter = Counter(r["city"] for r in rows if r["city"] and r["city"] not in NON_CITY.values())
    cities = [{"name": k, "count": v} for k, v in city_counter.most_common()]
    years = Counter(r["date"][:4] for r in rows if r["date"])

    out = {
        "posts": len(rows),
        "city_count": len(cities),
        "cities": cities,
        "years": [{"year": y, "count": years[y]} for y in sorted(years)],
        "timeline": rows,
        "photos": photos,
        "topic_groups": TOPIC_GROUPS,
        "formats": FORMATS,
    }
    json.dump(out, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("meetup posts:", len(rows), "cities:", len(cities), "years:", dict(years))
    print("cities:", [(c["name"], c["count"]) for c in cities])
    print("blank city:", sum(1 for r in rows if not r["city"]))


if __name__ == "__main__":
    main()
