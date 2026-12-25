# -*- coding: utf-8 -*-
"""生成「从这里开始读」导览页数据 data/start.json。
用法: python tools/build_start_data.py
"""
import os, io, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "data", "search_index.json")
OUT = os.path.join(ROOT, "data", "start.json")

PATHS = [
    {
        "id": "start-here", "num": "01", "title": "第一次来，先读这 10 篇",
        "en": "START HERE",
        "intro": "如果你只有半小时——这是当年编辑们挑出来、也最能代表 CAPE 的十篇。",
        "picks": [
            "专访中国间隔年第一人",
            "哈佛人在非洲",
            "斐济来信（一）",
            "从Berkeley到Minerva",
            "中国的年轻人与年轻的中国",
            "拉美六亿人的蓝海市场",
            "为什么她一举成“精英”后",
            "揭秘黑石城火人节",
            "嘉倩：以恋爱心态追梦",
            "在美国教育下重审教育",
        ],
    },
    {
        "id": "go-global", "num": "02", "title": "走向世界：海外实习、留学与在地观察",
        "en": "GO GLOBAL",
        "intro": "从杜克到肯尼亚，从台湾到斯里兰卡——走出去的人，把见闻写成了回到岸上的地图。",
        "picks": [
            "我在杜克读全球卫生",
            "美国大学透视",
            "我在台湾的交换生经历",
            "肯尼亚旧事——申请哈佛之前的非洲心路旅程",
            "我在中美两国找工作的三条体会",
            "斯里兰卡留学体会",
            "中国企业在肯尼亚的劳工困境",
            "冬行日本",
            "西贡的纹路",
            "忆印度的一块碎片",
        ],
    },
    {
        "id": "gap-year", "num": "03", "title": "间隔年与另一种活法",
        "en": "GAP YEAR",
        "intro": "休学、辞职、去旅行——那几年，「间隔年」三个字第一次被认真讨论。",
        "picks": [
            "间隔年系列（一）：逃学辞职去旅行",
            "间隔年系列（二）：那些在路上的灵魂",
            "间隔年系列（三）：一定要去旅行么",
            "旅行无意义",
            "安芯：再谈年轻人的间隔年文化",
            "袁泽陆：休学创业，不一样的间隔年",
            "朱门：相识或不相识的你",
            "旅行本身，已是意义",
        ],
    },
    {
        "id": "return-home", "num": "04", "title": "返乡青年：回到故乡的年轻人",
        "en": "RETURNING YOUTH",
        "intro": "2014 年初，15 座城市的 Meetup 都在聊同一件事：回到故乡的年轻人，在做什么。",
        "picks": [
            "返乡，是为了更好的融合",
            "堂姐返乡相亲记",
            "一个非典型返乡青年的感受",
            "假期候鸟效应—大学生也试试返乡？",
            "我的返乡之旅",
            "从CAPE Meetup看返乡青年自组织实践",
            "南宁回乡青年的工作、生活和发展",
            "返乡青年的返乡故事和视野共享”活动回顾",
        ],
    },
    {
        "id": "changemaker", "num": "05", "title": "社会创新现场：Changemaker 们",
        "en": "CHANGEMAKERS",
        "intro": "社会企业、影响力投资、公益创新——看看那些不等着被改变的人，怎么动手改变。",
        "picks": [
            "孟加拉格莱珉之旅",
            "益行环球 | Ashoka",
            "益行环球 | 盖茨基金会",
            "孟加拉国：格莱珉银行和尤努斯中心",
            "90后的“时尚”公益：一个人同样勇敢",
            "我和米公益",
            "初识“影响力投资”",
            "寻找耐心资本",
            "以色列的花衬衣IT屌丝男",
            "Give Music a Chance",
        ],
    },
    {
        "id": "university", "num": "06", "title": "大学的另一种可能",
        "en": "UNIVERSITIES",
        "intro": "从芝加哥大学到清迈大学——「探访世界高校」一直想回答：大学还可以是什么样。",
        "picks": [
            "最昂贵的综合性大学——纽约大学",
            "学术的天堂——芝加哥大学",
            "野心勃勃的独立女性们——韦尔斯利学院",
            "森林中“反智力”的顶尖名校——达特茅斯学院",
            "范德堡大学—不应被遗忘的南方优雅",
            "柏林小记：自由并寂寞着的洪堡大学",
            "清迈：紫色的大学",
            "从Berkeley到Minerva，探索适应未来的教育",
        ],
    },
    {
        "id": "women", "num": "07", "title": "「她们」：女生们的行走与选择",
        "en": "HER VOICE",
        "intro": "女性作者、女性议题——那时候她们已经在写自己的故事。",
        "picks": [
            "作为女孩的那点小梦想",
            "单身女孩上路",
            "只有女人没有男孩的学校——曼荷莲学院",
            "女书店，以阅读消弭偏见",
            "女人与年龄",
            "两个复旦女生的十年人生路",
            "两个姑娘的丝绸之路分享会现场回顾",
            "美国女孩眼里的非洲女性",
            "台湾女孩的行动故事：为了世界的绿色",
            "中国女生的以色列Startup实习观察",
            "创业国度以色列背后的女人们",
            "为什么她一举成“精英”后，却铿锵回草根？",
        ],
    },
    {
        "id": "cape-origin", "num": "08", "title": "CAPE 的由来：从一篇博文到四周年",
        "en": "WHERE IT STARTED",
        "intro": "「CAPE 视角」——最初的几位，和运营团队写下的那些思考和故事。",
        "picks": [
            "世界之美 其实触手可及",
            "在路上",
            "自己之外，有一个很大的世界",
            "从Local Caper到CAPE Local",
            "三周年“命题作文” 开一扇窗，搭一座桥",
            "从CAPE到CAPExSG",
            "让“青年发展”成为重要的社会议题",
            "CAPE2.0：探索以青年为中心的成长支持体系",
        ],
    },
]


def main():
    idx = json.load(io.open(IDX, encoding="utf-8"))
    out = []
    for p in PATHS:
        items = []
        for s in p["picks"]:
            hit = [x for x in idx if x["t"] == s] or [x for x in idx if s in x["t"]]
            if not hit:
                print("  !! NOT FOUND:", repr(s))
                continue
            if len(hit) > 1:
                print("  (multi match %d: %s -> %s)" % (len(hit), s, [h["t"][:30] for h in hit[:3]]))
            x = hit[0]
            items.append({"t": x["t"], "u": x["u"], "d": x["d"], "a": x["a"], "c": x["c"][:1]})
        out.append({"id": p["id"], "num": p["num"], "title": p["title"], "en": p["en"],
                    "intro": p["intro"], "items": items})
    json.dump(out, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("paths:", len(out), "items:", sum(len(p["items"]) for p in out))
    for p in out:
        print(" ", p["num"], p["title"], len(p["items"]))


if __name__ == "__main__":
    main()
