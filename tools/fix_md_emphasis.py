# -*- coding: utf-8 -*-
"""把 WordPress 导出的 markdown 残留粗体 **…** 转成 <strong>…</strong>。

原因：WP 导出里大量 **粗体** 紧挨着中文标点（如 **泛公益类：**社会创新），
CommonMark 的 flanking 规则判定不能开/闭，导致渲染出来是字面星号。
HTML 块里的 ** 同样不会被解析。inline HTML <strong> 在 goldmark（unsafe=true）
下两种上下文都能正常渲染。

同一行内配对，两种策略依次尝试：
  1) 按 ** 二星 token 配对（处理 **a****b** 这种）
  2) 按连续星号 run 配对（处理 ****text**** / **text****** 这种）
都不行（奇数 / 空内文）的行原样保留并列出。

用法: python tools/fix_md_emphasis.py [--apply]
"""
import os, io, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")


def two_tokens(ln):
    """不在 <...> 标签内的 ** token 列表 [(start,end),...]"""
    p = []
    i = 0
    n = len(ln)
    in_tag = False
    while i < n:
        c = ln[i]
        if c == "<":
            in_tag = True
        elif c == ">":
            in_tag = False
        elif not in_tag and c == "*" and i + 1 < n and ln[i + 1] == "*":
            p.append((i, i + 2))
            i += 2
            continue
        i += 1
    return p


def run_tokens(ln):
    """不在 <...> 标签内的连续星号 run（长度>=2）[(start,end),...]"""
    r = []
    i = 0
    n = len(ln)
    in_tag = False
    while i < n:
        c = ln[i]
        if c == "<":
            in_tag = True
        elif c == ">":
            in_tag = False
        elif not in_tag and c == "*":
            j = i
            while j < n and ln[j] == "*":
                j += 1
            if j - i >= 2:
                r.append((i, j))
            i = j
            continue
        i += 1
    return r


def apply_pairs(ln, toks):
    if not toks or len(toks) % 2:
        return None
    out = []
    last = 0
    for a, b in zip(toks[0::2], toks[1::2]):
        inner = ln[a[1]:b[0]].strip()
        if not inner:
            return None
        out.append(ln[last:a[0]])
        out.append("<strong>" + inner + "</strong>")
        last = b[1]
    out.append(ln[last:])
    return "".join(out)


STRIPPED = [0]


def fix_line(ln):
    if "**" not in ln:
        return ln, 0
    nb = apply_pairs(ln, two_tokens(ln))
    if nb is None:
        nb = apply_pairs(ln, run_tokens(ln))
    if nb is None or nb == ln:
        # 跨行 ** 等无法配对 → 去掉残留星号，至少文字干净
        ns = re.sub(r"\*{2,}", "", ln)
        if ns[:1] in " 	" and ln[:1] not in " 	" and re.match(r"^[ 	]{4,}\S", ns):
            ns = ns.lstrip(" 	")  # 去掉 ** 后别把段落变成 4 空格缩进的代码块
        if ns != ln:
            STRIPPED[0] += 1
            return ns, 0
        return ln, 0
    return nb, nb.count("<strong>") - ln.count("<strong>")


def main():
    apply = "--apply" in sys.argv
    files = 0
    pairs = 0
    odd = []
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
            body = parts[2]
            out = []
            changed = 0
            touched = 0
            for i, ln in enumerate(body.split("\n")):
                nb, n = fix_line(ln)
                if nb != ln:
                    touched += 1
                if n:
                    changed += n
                elif "**" in ln and nb == ln:
                    odd.append((os.path.relpath(p, ROOT), i, ln[:110]))
                out.append(nb)
            if touched:
                files += 1
                pairs += changed
                if apply:
                    io.open(p, "w", encoding="utf-8", newline="").write(parts[0] + "---" + parts[1] + "---" + "\n".join(out))
    print(("APPLIED " if apply else "DRY-RUN ") + "files=%d pairs=%d stripped_lines=%d odd_lines=%d" % (files, pairs, STRIPPED[0], len(odd)))
    for f, i, s in odd[:40]:
        print("ODD", f, i, s)


if __name__ == "__main__":
    main()
