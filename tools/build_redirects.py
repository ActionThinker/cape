# -*- coding: utf-8 -*-
"""全站链接修复 P3：旧路径跳转页 + favicon。
用法: python tools/build_redirects.py
产出: static/<旧路径>/index.html （meta refresh + canonical）; static/favicon.ico
"""
import os, io

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "static")

# 旧路径（hicape 时代 WP 结构）→ 现路径
EXACT = {
    "/category/column/zhengqingzhi/": "/categories/庄巧祎/",
    "/category/column/huanghongxiang/page/2/": "/categories/黄泓翔/",
    "/category/column/董弈/": "/categories/董弈/",
    "/category/peoples/column/zhaoxuan/": "/categories/赵轩/",
    "/category/cape-meetup/": "/categories/cape-meetup/",
    "/category/cape/cape-weekly/": "/categories/cape周刊/",
    "/category/cape-talks/": "/categories/cape-talk/",
    "/category/peoples/interview/": "/categories/cape-talk/",
    "/people/": "/writers/",
    "/meetup-calendar/": "/meetup/",
    "/2011/07/yingying-in-turkey/": "/2011/08/amazing-experience-in-turkey/",
    "/2011/07/sandy-in-kenya/": "/2011/08/sandy-kenya-1/",
    "/2013/02/helpx-australian-farm-practice/sam_6107_副本/": "/2013/02/helpx-australian-farm-practice/",
    "/2013/02/helpx-australian-farm-practice/sam_6018/": "/2013/02/helpx-australian-farm-practice/",
    "/2013/02/helpx-australian-farm-practice/sam_5969/": "/2013/02/helpx-australian-farm-practice/",
    "/2013/02/helpx-australian-farm-practice/img_3905/": "/2013/02/helpx-australian-farm-practice/",
    "/category/column/antonio/": "/writers/antonio/",
    "/w/TED": "/cape-worldmap/",
}
PREFIX = {
    "/ai1ec_event/": "/meetup/",
    "/event/": "/meetup/",
    "/w/": "/cape-worldmap/",
}
# 附件页（/2013/01/volunteers-of-kenya-life/4-22/ 等）→ 父文章
PARENT = ["/2013/01/volunteers-of-kenya-life/"]


def page(target):
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<title>跳转…</title><meta name="robots" content="noindex">'
            '<link rel="canonical" href="https://capechina.org%s">'
            '<meta http-equiv="refresh" content="0; url=%s">'
            '<script>location.replace(%s);</script></head>'
            '<body>正在跳转到 <a href="%s">%s</a>…</body></html>'
            % (target, target, '"%s"' % target, target, target))


def write_redirect(old, target):
    if ":" in old:
        return False
    p = os.path.join(STATIC, old.lstrip("/").rstrip("/"), "index.html")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    io.open(p, "w", encoding="utf-8").write(page(target))
    return True


def make_favicon():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return
    size = 64
    im = Image.new("RGB", (size, size), (166, 59, 42))
    d = ImageDraw.Draw(im)
    font = None
    for fp in (r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\msyh.ttc",
               r"C:\Windows\Fonts\georgia.ttf", r"C:\Windows\Fonts\times.ttf"):
        if os.path.exists(fp):
            try:
                font = ImageFont.truetype(fp, 46)
                break
            except Exception:
                pass
    txt = "C"
    if font:
        b = d.textbbox((0, 0), txt, font=font)
        d.text(((size - (b[2] - b[0])) / 2 - b[0], (size - (b[3] - b[1])) / 2 - b[1]), txt,
               font=font, fill=(242, 236, 222))
    else:
        d.rectangle((20, 20, 44, 44), fill=(242, 236, 222))
    im.save(os.path.join(STATIC, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])


def main():
    n = 0
    for old, tgt in EXACT.items():
        write_redirect(old, tgt); n += 1

    # 目录级前缀（只处理已知缺失名单里的子路径在输出阶段由调用方补充）
    extra = []
    for fn in ("redirect_extra.txt",):
        fp = os.path.join(ROOT, "tools", fn)
        if os.path.exists(fp):
            for line in io.open(fp, encoding="utf-8").read().splitlines():
                if line.strip():
                    extra.append(line.strip())
    for old in extra:
        tgt = None
        for pre, t in PREFIX.items():
            if old.startswith(pre):
                tgt = t; break
        if not tgt:
            for par in PARENT:
                if old.startswith(par) and old != par:
                    tgt = par; break
        if tgt:
            write_redirect(old, tgt); n += 1

    make_favicon()
    print("redirects written:", n, "| favicon:", os.path.exists(os.path.join(STATIC, "favicon.ico")))


if __name__ == "__main__":
    main()
