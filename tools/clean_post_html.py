# -*- coding: utf-8 -*-
r"""清理 WordPress 遗留的正文 HTML 排版问题（全站 content/**/*.md 的正文部分）。

处理项：
  1. 去掉纯展示属性：style / class / width / height / srcset / sizes / align / border ...
  2. 缩进的 HTML 行去缩进（否则 Goldmark 的 HTML 块在空行处断开后，后续被当成代码块，
     原样显示 <p style=...> 之类的标签）
  3. 删空段落 <p>&nbsp;</p> / <p></p> / <p><br></p>，去 <p> 包标题
  4. 删掉正文里与 featured_image 重复的那张封面图（新版文章页封面已单独渲染）
  5. &nbsp; → 空格；收敛多余空行
  6. 去掉 WordPress <wbr> 标签；img 属性里的反斜杠转义还原（\_ → _）

用法: python tools/clean_post_html.py [--apply]
不带 --apply 只统计不动文件。
"""
import os, io, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")

STYLE = re.compile(r"""\s+style\s*=\s*("[^"]*"|'[^']*')""", re.I)
CLASS = re.compile(r"""\s+class\s*=\s*("[^"]*"|'[^']*')""", re.I)
GEO = re.compile(r"""\s+(?:width|height|srcset|sizes|align|border|hspace|vspace|cellpadding|cellspacing|valign|frameborder|scrolling)\s*=\s*("[^"]*"|'[^']*'|\d+)""", re.I)
EMPTY_P = re.compile(r"<p>\s*(?:&nbsp;\s*|<br\s*/?>\s*|\s)*</p>", re.I)
P_HEAD = re.compile(r"<p>\s*(<h[1-6]>.*?</h[1-6]>)\s*</p>", re.S | re.I)
IMG_TAG = re.compile(r"<img\b[^>]*>", re.I)
SRC = re.compile(r"""src\s*=\s*("[^"]*"|'[^']*')""", re.I)
TAG_EMPTY_ATTR = re.compile(r"<([a-zA-Z][a-zA-Z0-9]*)\s+>")
BQ_INDENT = re.compile(r"^((?:[ \t]*>)+)([ \t]{2,})(.*)$")
WBR = re.compile(r"<wbr\b[^>]*>|</wbr\s*>", re.I)
ESC_ATTR = re.compile(r"\\([_\-*])")
EMPTY_MD_H = re.compile(r"^[ \t]*#{1,6}[ \t]*$")
LIST_INDENT = re.compile(r"^([ \t]*(?:\d+[.)]|[-*+]))[ \t]{2,}(?=\S)")
INDENT_PARA = re.compile(r"^ {4,}(?=\S)")
EMPTY_PRE = re.compile(r"<pre>\s*</pre>", re.I)
EMPTY_HTAG = re.compile(r"<h([1-6])>[\s>]*</h\1>", re.I)


def normsrc(s):
    s = s.strip().strip("'\"")
    return urllib.parse.unquote(s)


def clean_body(body, featured):
    """迭代到不动点：去 <wbr> / &nbsp; 后可能又露出空段落或缩进，需要多轮。"""
    b = body
    tot = {}
    for _ in range(6):
        nb, n = _clean_once(b, featured)
        for k in n:
            tot[k] = tot.get(k, 0) + n[k]
        if nb == b:
            break
        b = nb
    return b, tot


def _clean_once(body, featured):
    b = body
    n = {"misc": 0}
    n["style"] = len(STYLE.findall(b))
    n["class"] = len(CLASS.findall(b))
    n["geo"] = len(GEO.findall(b))

    # 1) 展示属性
    b = STYLE.sub("", b)
    b = CLASS.sub("", b)
    b = GEO.sub("", b)
    b = TAG_EMPTY_ATTR.sub(r"<\1>", b)

    # 2) 缩进 HTML 行去缩进；引用块 > 后多余缩进收敛为 1 个空格（否则 4 空格会被当代码块）
    lines = b.split("\n")
    out_lines = []
    n["deindent"] = 0
    for ln in lines:
        s2 = ln
        m = BQ_INDENT.match(ln)
        if m:
            s2 = m.group(1) + " " + m.group(3)
        elif ln.lstrip(" \t").startswith("<") and ln != ln.lstrip(" \t"):
            s2 = ln.lstrip(" \t")
        if s2 != ln:
            n["deindent"] += 1
        out_lines.append(s2)
    b = "\n".join(out_lines)

    # 2b) WP 导出残留：空标题行（###）、列表标记后过多空格、独立 4 空格缩进段落（都会变代码块）
    lines = b.split("\n")
    out_lines = []
    for ln in lines:
        prev_blank = (len(out_lines) == 0) or (out_lines[-1].strip() == "")
        if EMPTY_MD_H.match(ln):
            n["misc"] += 1
            continue
        s2 = LIST_INDENT.sub(r"\1 ", ln)
        if s2 != ln:
            n["misc"] += 1
        if prev_blank and INDENT_PARA.match(s2) and not s2.lstrip().startswith("<"):
            s2 = s2.lstrip(" \t")
            n["misc"] += 1
        out_lines.append(s2)
    b = "\n".join(out_lines)

    # 3) 空段落 / <p> 包标题
    for _ in range(3):
        b2 = EMPTY_P.sub("", b)
        if b2 == b:
            break
        b = b2
    b = P_HEAD.sub(r"\1", b)
    # 空 <pre></pre> / 空 <hN></hN>
    n["misc"] += len(EMPTY_PRE.findall(b)) + len(EMPTY_HTAG.findall(b))
    b = EMPTY_PRE.sub("", b)
    b = EMPTY_HTAG.sub("", b)

    # 4) 正文里重复的封面图
    n["dupcover"] = 0
    if featured:
        fp = urllib.parse.unquote(featured.strip())
        for m in IMG_TAG.finditer(b):
            sm = SRC.search(m.group(0))
            if not sm:
                continue
            src = normsrc(sm.group(1))
            if src == fp or src.endswith(fp) or src.endswith(fp.lstrip("/")):
                b = b[:m.start()] + b[m.end():]
                n["dupcover"] = 1
                break

    # 4b) WordPress <wbr> 换行提示标签；img 属性里的反斜杠转义（\_ → _）；
    #     补回丢失的 alt 闭合引号（否则 goldmark 认不出 HTML 块，整行被转义成文本）
    n["misc"] += len(WBR.findall(b))
    b = WBR.sub("", b)

    def _fix_img(m):
        tag = ESC_ATTR.sub(r"\1", m.group(0))
        if tag.count('"') % 2 == 1:
            n["misc"] += 1
            if tag.endswith("/>"):
                tag = tag[:-2].rstrip() + '" />'
            elif tag.endswith(">"):
                tag = tag[:-1].rstrip() + '" >'
        return tag

    b = IMG_TAG.sub(_fix_img, b)

    # 5) &nbsp; / 空行
    b = b.replace("&nbsp;", " ").replace(" ", " ")
    b = re.sub(r"\n{3,}", "\n\n", b)
    b = re.sub(r"[ \t]+\n", "\n", b)
    return b, n


def split_fm(text):
    if not text.startswith("---"):
        return None, None, None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None, None, None
    return "---", parts[1], parts[2]


def get_featured(head):
    m = re.search(r"^featured_image:\s*(.+)$", head, re.M)
    if not m:
        return ""
    return m.group(1).strip().strip("'\"")


def main():
    apply = "--apply" in sys.argv
    tot = {"files": 0, "style": 0, "class": 0, "geo": 0, "deindent": 0, "dupcover": 0, "misc": 0}
    for root, _, fs in os.walk(CONTENT):
        if "wp-content" in root:
            continue
        for f in fs:
            if not f.endswith(".md"):
                continue
            p = os.path.join(root, f)
            text = io.open(p, encoding="utf-8", errors="ignore").read()
            p0, head, body = split_fm(text)
            if p0 is None:
                continue
            featured = get_featured(head)
            nb, n = clean_body(body, featured)
            if nb == body:
                continue
            tot["files"] += 1
            for k in n:
                tot[k] = tot.get(k, 0) + n[k]
            if apply:
                io.open(p, "w", encoding="utf-8", newline="").write(p0 + head + "---" + nb)
    print(("APPLIED " if apply else "DRY-RUN ") + str(tot))


if __name__ == "__main__":
    main()
