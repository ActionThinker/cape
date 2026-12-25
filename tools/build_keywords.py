# -*- coding: utf-8 -*-
"""关键词探索：从文章标签（tags）里挑出高价值关键词，供 /search/ 页交互推荐。

输入: static/search-index.json（含 g=tags, im=封面）
输出: data/keywords.json
用法: python tools/build_keywords.py
"""
import io, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SI = os.path.join(ROOT, "static", "search-index.json")
OUT = os.path.join(ROOT, "data", "keywords.json")

# 高价值关键词：按「主题领域 / 目的地 / 项目与方式」三组人工挑选（排除作者名、系列名等噪声标签）
GROUPS = [
    {"id": "themes", "title": "主题领域", "en": "THEMES", "items": [
        {"name": "海外实习", "tags": ["海外实习"]},
        {"name": "环球游学", "tags": ["环球游学"]},
        {"name": "旅行", "tags": ["旅行"]},
        {"name": "跨文化交流", "tags": ["跨文化交流", "跨文化沟通"]},
        {"name": "独自旅行", "tags": ["独自旅行"]},
        {"name": "公益", "tags": ["公益"]},
        {"name": "环保青年", "tags": ["环保青年", "环保"]},
        {"name": "社会创新", "tags": ["社会创新", "社会企业", "Changemaker"]},
        {"name": "创意空间", "tags": ["创意空间", "青年空间"]},
        {"name": "NGO", "tags": ["NGO"]},
        {"name": "教育", "tags": ["教育"]},
        {"name": "返乡青年", "tags": ["返乡青年", "返乡行动"]},
        {"name": "间隔年", "tags": ["间隔年"]},
        {"name": "支教", "tags": ["支教"]},
        {"name": "义工旅行", "tags": ["义工旅行", "国际义工", "国际志愿者"]},
        {"name": "中国走出去", "tags": ["中国走出去"]},
        {"name": "留学", "tags": ["留学"]},
        {"name": "创业", "tags": ["创业"]},
    ]},
    {"id": "places", "title": "去往哪里", "en": "PLACES", "items": [
        {"name": "美国", "tags": ["美国"]},
        {"name": "台湾", "tags": ["台湾"]},
        {"name": "印度", "tags": ["印度"]},
        {"name": "纽约", "tags": ["纽约"]},
        {"name": "土耳其", "tags": ["土耳其"]},
        {"name": "肯尼亚", "tags": ["肯尼亚"]},
        {"name": "巴西", "tags": ["巴西"]},
        {"name": "新加坡", "tags": ["新加坡"]},
        {"name": "非洲", "tags": ["非洲"]},
        {"name": "斐济", "tags": ["斐济"]},
        {"name": "香港", "tags": ["香港"]},
        {"name": "以色列", "tags": ["以色列"]},
        {"name": "泰国", "tags": ["泰国"]},
        {"name": "尼泊尔", "tags": ["尼泊尔"]},
        {"name": "日本", "tags": ["日本"]},
    ]},
    {"id": "programs", "title": "项目与方式", "en": "PROGRAMS", "items": [
        {"name": "SAS", "tags": ["SAS", "semester at sea"]},
        {"name": "CAPE Meetup", "tags": ["CAPE Meetup"]},
        {"name": "美国大学", "tags": ["美国大学", "美国大学透视"]},
        {"name": "AIESEC", "tags": ["AIESEC"]},
        {"name": "Couchsurfing", "tags": ["Couchsurfing", "沙发旅行"]},
        {"name": "赴台交换生", "tags": ["赴台交换生"]},
    ]},
]


def main():
    idx = json.load(io.open(SI, encoding="utf-8"))
    all_tags = set()
    for it in idx:
        all_tags.update(it.get("g") or [])

    matched = {}
    meta = {}
    for g in GROUPS:
        for item in g["items"]:
            tags = set(item["tags"])
            us = [it["u"] for it in idx if tags & set(it.get("g") or [])]
            matched[item["name"]] = set(us)
            meta[item["name"]] = {"attrs": item, "group": g["id"], "count": len(us)}
            if not us:
                print("WARN no posts:", item["name"])

    names = list(matched.keys())
    out_groups = []
    for g in GROUPS:
        out_items = []
        for item in g["items"]:
            n = item["name"]
            others = []
            for m in names:
                if m == n:
                    continue
                ov = len(matched[n] & matched[m])
                if ov >= 2:
                    others.append((ov, m))
            others.sort(key=lambda x: (-x[0], x[1]))
            related = [m for _, m in others[:4]]
            out_items.append({
                "name": n, "tags": item["tags"], "count": meta[n]["count"],
                "related": related,
            })
        out_groups.append({"id": g["id"], "title": g["title"], "en": g["en"], "items": out_items})

    out = {"total_tags": len(all_tags), "total_keywords": len(names), "groups": out_groups}
    json.dump(out, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("keywords:", len(names), "| total_tags:", len(all_tags))
    for g in out_groups:
        print(g["title"] + ":", ", ".join("%s(%d)" % (i["name"], i["count"]) for i in g["items"]))


if __name__ == "__main__":
    main()
