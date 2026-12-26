# -*- coding: utf-8 -*-
"""回访（Revisit）：扫描 content/revisit/*.md，关联原文与作者，输出 data/revisits.json。

输入: content/revisit/*.md（front matter: title/date/author/original_url/excerpt/image）
      data/posts_meta.json · data/writers.json · data/img_opt.json
输出: data/revisits.json
用法: python tools/build_revisits.py
"""
import io, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REV_DIR = os.path.join(ROOT, "content", "revisit")
OUT = os.path.join(ROOT, "data", "revisits.json")


def read(fn):
    with io.open(fn, encoding="utf-8", errors="ignore") as f:
        return f.read()


def fm_parts(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, re.S)
    if not m:
        return "", text
    return m.group(1), text[m.end():]


def field(head, name):
    m = re.search(r"^" + name + r":\s*(.*)$", head, re.M)
    if not m:
        return ""
    v = m.group(1).strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        v = v[1:-1]
    return v


def plain_excerpt(body, n=96):
    s = re.sub(r"<[^>]+>", " ", body)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"[#>*_`\-]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return (s[:n] + "…") if len(s) > n else s


def main():
    pm = json.load(io.open(os.path.join(ROOT, "data", "posts_meta.json"), encoding="utf-8"))
    opt = json.load(io.open(os.path.join(ROOT, "data", "img_opt.json"), encoding="utf-8"))
    writers = json.load(io.open(os.path.join(ROOT, "data", "writers.json"), encoding="utf-8"))
    writer_url = {w["name"]: w["url"] for w in writers}

    items = []
    if os.path.isdir(REV_DIR):
        for fn in sorted(os.listdir(REV_DIR)):
            if not fn.endswith(".md") or fn.startswith("_"):
                continue
            text = read(os.path.join(REV_DIR, fn))
            head, body = fm_parts(text)
            if re.search(r"^draft:\s*true", head, re.M):
                continue
            slug = fn[:-3]
            url = field(head, "url") or ("/revisit/" + slug + "/")
            author = field(head, "author")
            original = field(head, "original_url")
            orig = pm.get(original, {})
            if original and not orig:
                print("WARN original_url not in posts_meta:", original, "|", fn)
            cover = orig.get("cover", "")
            image = field(head, "image")
            items.append({
                "slug": slug,
                "url": url,
                "title": field(head, "title"),
                "author": author,
                "author_url": writer_url.get(author, ""),
                "date": field(head, "date")[:10],
                "excerpt": field(head, "excerpt") or plain_excerpt(body),
                "original_url": original,
                "original_title": orig.get("title", "") or field(head, "original_title"),
                "original_date": orig.get("date", ""),
                "original_byline": orig.get("byline", ""),
                "original_cover": (opt.get(cover, cover) if cover else ""),
                "image": (opt.get(image, image) if image else ""),
            })

    items.sort(key=lambda x: (x["date"], x["slug"]), reverse=True)
    data = {"count": len(items), "items": items}
    json.dump(data, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("revisits:", len(items))
    for it in items:
        print("  -", it["date"], it["author"], "→", it["original_url"], "|", it["title"])


if __name__ == "__main__":
    main()
