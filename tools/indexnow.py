# -*- coding: utf-8 -*-
"""部署后向 IndexNow（Bing / Yandex 等，被 ChatGPT、Copilot 等搜索引用）提交全站 URL。

用法: python tools/indexnow.py [--limit N]
读取 static/<key>.txt（32 位 hex 文件名，即 key）与 docs/sitemap.xml。
"""
import os, io, re, json, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "static")
SITEMAP = os.path.join(ROOT, "docs", "sitemap.xml")


def find_key():
    for f in os.listdir(STATIC):
        if re.fullmatch(r"[0-9a-f]{32}\.txt", f):
            with io.open(os.path.join(STATIC, f), encoding="utf-8") as fh:
                return fh.read().strip(), f[:-4]
    raise SystemExit("no indexnow key file in static/")


def main():
    key, keyname = find_key()
    xml = io.open(SITEMAP, encoding="utf-8").read()
    urls = re.findall(r"<loc>(.*?)</loc>", xml)
    urls = [u for u in urls if u.startswith("https://capechina.org/")]
    if "--limit" in sys.argv:
        urls = urls[: int(sys.argv[sys.argv.index("--limit") + 1])]
    body = json.dumps({
        "host": "capechina.org",
        "key": key,
        "keyLocation": "https://capechina.org/%s.txt" % keyname,
        "urlList": urls[:10000],
    }).encode()
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow", data=body,
        headers={"Content-Type": "application/json; charset=utf-8"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print("indexnow:", r.status, r.read().decode()[:200], "| urls:", len(urls))
    except urllib.error.HTTPError as e:
        print("indexnow HTTP", e.code, e.read().decode()[:200])


if __name__ == "__main__":
    main()
