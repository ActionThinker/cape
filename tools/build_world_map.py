# -*- coding: utf-8 -*-
"""生成「世界足迹」数据与地图 SVG。
输入: content/post/*.md, tools/geo/ne110.geojson (Natural Earth 110m admin-0)
输出: data/world_footprint.json, static/img/world-footprint.svg
用法: python tools/build_world_map.py
"""
import os, io, re, json, math

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, "content", "post")
GEOJSON = os.path.join(ROOT, "tools", "geo", "ne110.geojson")
OUT_JSON = os.path.join(ROOT, "data", "world_footprint.json")
OUT_SVG = os.path.join(ROOT, "static", "img", "world-footprint.svg")

# (中文名, 别名/正则, 大洲, Natural Earth NAME_ZH)
COUNTRIES = [
    ("日本", r"日本|Japan", "亚洲", None),
    ("韩国", r"韩国|Korea", "亚洲", "大韩民国"),
    ("朝鲜", r"朝鲜", "亚洲", "朝鲜民主主义人民共和国"),
    ("印度", r"印度(?!尼西亚|洋)", "亚洲", None),
    ("印度尼西亚", r"印度尼西亚|印尼|Indonesia", "亚洲", None),
    ("马来西亚", r"马来西亚|大马|Malaysia", "亚洲", None),
    ("新加坡", r"新加坡|Singapore", "亚洲", None),
    ("泰国", r"泰国|Thailand", "亚洲", None),
    ("越南", r"越南|Vietnam", "亚洲", None),
    ("柬埔寨", r"柬埔寨|Cambodia", "亚洲", None),
    ("缅甸", r"缅甸|Myanmar", "亚洲", None),
    ("老挝", r"老挝|Laos", "亚洲", None),
    ("菲律宾", r"菲律宾|Philippines", "亚洲", None),
    ("尼泊尔", r"尼泊尔|Nepal", "亚洲", None),
    ("斯里兰卡", r"斯里兰卡|Sri Lanka", "亚洲", None),
    ("巴基斯坦", r"巴基斯坦|Pakistan", "亚洲", None),
    ("孟加拉国", r"孟加拉", "亚洲", None),
    ("蒙古", r"(?<!内)蒙古", "亚洲", "蒙古国"),
    ("哈萨克斯坦", r"哈萨克", "亚洲", None),
    ("以色列", r"以色列|Israel", "亚洲", None),
    ("约旦", r"约旦", "亚洲", None),
    ("黎巴嫩", r"黎巴嫩", "亚洲", None),
    ("伊朗", r"伊朗", "亚洲", None),
    ("伊拉克", r"伊拉克", "亚洲", None),
    ("叙利亚", r"叙利亚", "亚洲", None),
    ("沙特阿拉伯", r"沙特", "亚洲", None),
    ("阿联酋", r"阿联酋|迪拜|\bUAE\b|Dubai", "亚洲", "阿拉伯联合酋长国"),
    ("土耳其", r"土耳其|Turkey", "亚洲", None),
    ("卡塔尔", r"卡塔尔", "亚洲", None),
    ("乌兹别克斯坦", r"乌兹别克", "亚洲", None),
    ("吉尔吉斯斯坦", r"吉尔吉斯", "亚洲", None),
    ("英国", r"英国|英格兰|\bUK\b|Britain|England", "欧洲", None),
    ("法国", r"法国|France", "欧洲", None),
    ("德国", r"德国|Germany", "欧洲", None),
    ("意大利", r"意大利|Italy", "欧洲", None),
    ("西班牙", r"西班牙|Spain", "欧洲", None),
    ("葡萄牙", r"葡萄牙", "欧洲", None),
    ("荷兰", r"荷兰|Netherlands|Holland", "欧洲", None),
    ("比利时", r"比利时", "欧洲", None),
    ("瑞士", r"瑞士", "欧洲", None),
    ("奥地利", r"奥地利", "欧洲", None),
    ("瑞典", r"瑞典|Sweden", "欧洲", None),
    ("挪威", r"挪威|Norway", "欧洲", None),
    ("丹麦", r"丹麦|Denmark", "欧洲", None),
    ("芬兰", r"芬兰|Finland", "欧洲", None),
    ("冰岛", r"冰岛", "欧洲", None),
    ("爱尔兰", r"爱尔兰", "欧洲", None),
    ("波兰", r"波兰", "欧洲", None),
    ("捷克", r"捷克", "欧洲", None),
    ("匈牙利", r"匈牙利", "欧洲", None),
    ("希腊", r"希腊", "欧洲", None),
    ("俄罗斯", r"俄罗斯|Russia", "欧洲", None),
    ("乌克兰", r"乌克兰", "欧洲", None),
    ("罗马尼亚", r"罗马尼亚", "欧洲", None),
    ("塞尔维亚", r"塞尔维亚", "欧洲", None),
    ("克罗地亚", r"克罗地亚", "欧洲", None),
    ("卢森堡", r"卢森堡", "欧洲", None),
    ("摩纳哥", r"摩纳哥", "欧洲", None),
    ("爱沙尼亚", r"爱沙尼亚", "欧洲", None),
    ("拉脱维亚", r"拉脱维亚", "欧洲", None),
    ("立陶宛", r"立陶宛", "欧洲", None),
    ("保加利亚", r"保加利亚", "欧洲", None),
    ("肯尼亚", r"肯尼亚|Kenya", "非洲", None),
    ("坦桑尼亚", r"坦桑尼亚", "非洲", None),
    ("南非", r"南非", "非洲", None),
    ("埃及", r"埃及|Egypt", "非洲", None),
    ("摩洛哥", r"摩洛哥", "非洲", None),
    ("加纳", r"加纳|Ghana", "非洲", None),
    ("尼日利亚", r"尼日利亚", "非洲", None),
    ("埃塞俄比亚", r"埃塞俄比亚", "非洲", None),
    ("乌干达", r"乌干达", "非洲", None),
    ("卢旺达", r"卢旺达", "非洲", None),
    ("喀麦隆", r"喀麦隆", "非洲", None),
    ("塞内加尔", r"塞内加尔", "非洲", None),
    ("马里", r"马里(?!兰)", "非洲", None),
    ("科特迪瓦", r"科特迪瓦", "非洲", None),
    ("苏丹", r"(?<!南)苏丹", "非洲", None),
    ("索马里", r"索马里", "非洲", None),
    ("津巴布韦", r"津巴布韦", "非洲", None),
    ("赞比亚", r"赞比亚", "非洲", None),
    ("莫桑比克", r"莫桑比克", "非洲", None),
    ("纳米比亚", r"纳米比亚", "非洲", None),
    ("博茨瓦纳", r"博茨瓦纳", "非洲", None),
    ("马达加斯加", r"马达加斯加", "非洲", None),
    ("毛里求斯", r"毛里求斯", "非洲", None),
    ("阿尔及利亚", r"阿尔及利亚", "非洲", None),
    ("突尼斯", r"突尼斯", "非洲", None),
    ("利比亚", r"利比亚", "非洲", None),
    ("刚果共和国", r"刚果共和国|刚果（布）", "非洲", None),
    ("刚果民主共和国", r"刚果民主共和国|刚果（金）", "非洲", None),
    ("马拉维", r"马拉维", "非洲", None),
    ("布基纳法索", r"布基纳法索", "非洲", None),
    ("几内亚", r"(?<!巴布亚新)(?<!赤道)几内亚", "非洲", None),
    ("塞拉利昂", r"塞拉利昂", "非洲", None),
    ("利比里亚", r"利比里亚", "非洲", None),
    ("加蓬", r"加蓬", "非洲", None),
    ("多哥", r"多哥", "非洲", None),
    ("贝宁", r"贝宁", "非洲", None),
    ("美国", r"美国|\bUSA\b|\bUnited States\b|\bAmerica\b|美利坚", "北美洲", None),
    ("加拿大", r"加拿大|Canada", "北美洲", None),
    ("墨西哥", r"墨西哥|Mexico", "北美洲", None),
    ("古巴", r"古巴", "北美洲", None),
    ("牙买加", r"牙买加", "北美洲", None),
    ("危地马拉", r"危地马拉", "北美洲", None),
    ("哥斯达黎加", r"哥斯达黎加", "北美洲", None),
    ("巴拿马", r"巴拿马", "北美洲", None),
    ("洪都拉斯", r"洪都拉斯", "北美洲", None),
    ("萨尔瓦多", r"萨尔瓦多", "北美洲", None),
    ("尼加拉瓜", r"尼加拉瓜", "北美洲", None),
    ("多米尼加", r"多米尼加", "北美洲", None),
    ("海地", r"海地", "北美洲", None),
    ("巴哈马", r"巴哈马", "北美洲", None),
    ("特立尼达和多巴哥", r"特立尼达", "北美洲", None),
    ("巴西", r"巴西|Brazil", "南美洲", None),
    ("阿根廷", r"阿根廷|Argentina", "南美洲", None),
    ("智利", r"智利|Chile", "南美洲", None),
    ("秘鲁", r"秘鲁|Peru", "南美洲", None),
    ("哥伦比亚", r"哥伦比亚(?!大学)", "南美洲", None),
    ("玻利维亚", r"玻利维亚", "南美洲", None),
    ("厄瓜多尔", r"厄瓜多尔", "南美洲", None),
    ("委内瑞拉", r"委内瑞拉", "南美洲", None),
    ("乌拉圭", r"乌拉圭", "南美洲", None),
    ("巴拉圭", r"巴拉圭", "南美洲", None),
    ("圭亚那", r"圭亚那", "南美洲", None),
    ("澳大利亚", r"澳大利亚|澳洲|Australia", "大洋洲", None),
    ("新西兰", r"新西兰|New Zealand", "大洋洲", None),
    ("斐济", r"斐济|Fiji", "大洋洲", None),
    ("巴布亚新几内亚", r"巴布亚新几内亚", "大洋洲", None),
    ("萨摩亚", r"萨摩亚", "大洋洲", None),
    ("汤加", r"汤加", "大洋洲", None),
    ("瓦努阿图", r"瓦努阿图", "大洋洲", None),
]

COMPILED = [(n, re.compile(p, re.I), c, ne) for n, p, c, ne in COUNTRIES]

# 110m 数据里没有的微小国家：手动给经纬度（仍可显示气泡，但无国界多边形）
MANUAL_LONLAT = {
    "新加坡": (103.8, 1.35),
    "毛里求斯": (57.55, -20.28),
    "萨摩亚": (-172.1, -13.76),
    "汤加": (-175.2, -21.18),
}


def read_posts():
    out = []
    for fn in os.listdir(POSTS):
        if not fn.endswith(".md"):
            continue
        s = io.open(os.path.join(POSTS, fn), encoding="utf-8", errors="ignore").read()
        parts = s.split("---", 2)
        body = parts[2] if len(parts) > 2 else s
        body = re.sub(r"<[^>]+>", " ", body)
        out.append((fn, body))
    return out


def main():
    posts = read_posts()
    geo = json.load(io.open(GEOJSON, encoding="utf-8"))
    feats = {}
    for f in geo["features"]:
        zh = f["properties"].get("NAME_ZH")
        if zh:
            feats[zh] = f

    rows = []
    posts_with_any = set()
    for name, pat, cont, ne in COMPILED:
        pcount = 0
        mcount = 0
        for fn, body in posts:
            hits = pat.findall(body)
            if hits:
                pcount += 1
                mcount += len(hits)
                posts_with_any.add(fn)
        if pcount == 0:
            continue
        zh = ne or name
        f = feats.get(zh)
        if not f and name not in MANUAL_LONLAT:
            print("  !! no geojson match:", name, zh)
            continue
        rows.append({"name": name, "ne": zh, "continent": cont, "posts": pcount, "mentions": mcount,
                     "feature": f})

    rows.sort(key=lambda r: (-r["mentions"], r["name"]))
    continents = {}
    for r in rows:
        c = continents.setdefault(r["continent"], {"name": r["continent"], "countries": 0, "mentions": 0, "posts": 0})
        c["countries"] += 1
        c["mentions"] += r["mentions"]
    for cname in continents:
        pats = [pat for (name, pat, cont, ne) in COMPILED if cont == cname]
        n = sum(1 for fn, body in posts if any(p.search(body) for p in pats))
        continents[cname]["posts"] = n

    # ---------- projection + svg ----------
    W, H = 1000.0, 395.0
    LON0, LON1 = -180.0, 180.0
    LAT_TOP, LAT_BOT = 84.0, -58.0

    def proj(lon, lat):
        x = (lon - LON0) / (LON1 - LON0) * W
        y = (LAT_TOP - lat) / (LAT_TOP - LAT_BOT) * H
        return x, y

    def ring_d(ring):
        pts = []
        for lon, lat in ring:
            x, y = proj(lon, lat)
            pts.append("%.1f,%.1f" % (x, y))
        return "M" + "L".join(pts) + "Z"

    def feat_d(f):
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        ds = []
        for poly in polys:
            for ring in poly[:1]:
                ds.append(ring_d(ring))
        return "".join(ds)

    def centroid(f):
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        best = None
        bestarea = 0
        for poly in polys:
            ring = poly[0]
            pts = [proj(lo, la) for lo, la in ring]
            a = 0.0
            cx = 0.0
            cy = 0.0
            for i in range(len(pts) - 1):
                x0, y0 = pts[i]
                x1, y1 = pts[i + 1]
                cr = x0 * y1 - x1 * y0
                a += cr
                cx += (x0 + x1) * cr
                cy += (y0 + y1) * cr
            a *= 0.5
            if abs(a) > abs(bestarea):
                bestarea = a
                best = (cx / (6 * a), cy / (6 * a)) if a else pts[0]
        return best

    maxm = max(r["mentions"] for r in rows)
    hit = {r["ne"]: r for r in rows}

    def color(t):
        c0 = (0xE2, 0xD2, 0xBA)
        c1 = (0xA6, 0x3B, 0x2A)
        return "#%02X%02X%02X" % tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))

    paths = []
    for f in geo["features"]:
        zh = f["properties"].get("NAME_ZH")
        if zh in ("中华人民共和国", "中华民国", "南极洲"):
            if zh == "中华人民共和国":
                paths.append('<path class="land home" d="%s"/>' % feat_d(f))
            continue
        d = feat_d(f)
        if not d:
            continue
        r = hit.get(zh)
        if r:
            t = (r["mentions"] / maxm) ** 0.5
            paths.append('<path class="hit" fill="%s" d="%s"><title>%s · %d 次</title></path>'
                         % (color(t), d, r["name"], r["mentions"]))
        else:
            paths.append('<path class="land" d="%s"/>' % d)

    top = rows[:14]
    bub = []
    for r in top:
        if r["feature"] is None:
            lon, lat = MANUAL_LONLAT[r["name"]]
            cx, cy = proj(lon, lat)
        else:
            cx, cy = centroid(r["feature"])
        rr = 3.2 + 14.0 * math.sqrt(r["mentions"] / maxm)
        bub.append('<circle cx="%.1f" cy="%.1f" r="%.1f" class="bub"><title>%s · %d 次 · %d 篇</title></circle>'
                   % (cx, cy, rr, r["name"], r["mentions"], r["posts"]))

    # 地图标签：前 10 个国家（anchor, dx, dy）
    LABELS = {
        "美国": ("start", 21, 5),
        "印度": ("end", -14, 5),
        "巴西": ("start", 15, 5),
        "日本": ("end", -14, 5),
        "土耳其": ("middle", 0, -15),
        "以色列": ("end", -12, 5),
        "肯尼亚": ("start", 13, 5),
        "英国": ("end", -11, 4),
        "新加坡": ("middle", 3, 23),
        "新西兰": ("end", -11, 4),
    }
    labels = []
    for r in rows[:14]:
        if r["name"] not in LABELS:
            continue
        if r["feature"] is None:
            lon, lat = MANUAL_LONLAT[r["name"]]
            cx, cy = proj(lon, lat)
        else:
            cx, cy = centroid(r["feature"])
        anchor, dx, dy = LABELS[r["name"]]
        labels.append('<text x="%.1f" y="%.1f" text-anchor="%s" class="bl">%s %s</text>'
                      % (cx + dx, cy + dy, anchor, r["name"], format(r["mentions"], ",")))

    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" '
           'aria-label="CAPE 文章提及国家分布地图">'
           '<style>.land{fill:#E8DFCB;stroke:#CDBFA2;stroke-width:.5}'
           '.land.home{fill:#E0D3B8}'
           '.hit{stroke:#F2ECDE;stroke-width:.6}'
           '.bub{fill:#1B1813;fill-opacity:.82;stroke:#F2ECDE;stroke-width:1.4}'
           '.bl{font-family:Georgia,"Noto Serif SC","Songti SC","SimSun",serif;font-size:13px;'
           'font-weight:700;fill:#1B1813;paint-order:stroke;stroke:#F2ECDE;stroke-width:3.5px;'
           'stroke-linejoin:round}</style>'
           '<g>%s</g><g>%s</g><g>%s</g></svg>') % (W, H, "".join(paths), "".join(bub), "".join(labels))

    os.makedirs(os.path.dirname(OUT_SVG), exist_ok=True)
    io.open(OUT_SVG, "w", encoding="utf-8").write(svg)

    out = {
        "total_countries": len(rows),
        "total_mentions": sum(r["mentions"] for r in rows),
        "total_posts": len(posts_with_any),
        "continents": sorted(continents.values(), key=lambda c: -c["mentions"]),
        "countries": [
            {"name": r["name"], "continent": r["continent"], "posts": r["posts"], "mentions": r["mentions"]}
            for r in rows
        ],
    }
    json.dump(out, io.open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("countries:", len(rows), "mentions:", out["total_mentions"])
    for r in rows[:20]:
        print("  %-10s %-4s posts=%4d mentions=%5d" % (r["name"], r["continent"], r["posts"], r["mentions"]))
    print("continents:", [(c["name"], c["countries"], c["posts"], c["mentions"]) for c in out["continents"]])
    print("svg bytes:", len(svg))


if __name__ == "__main__":
    main()
