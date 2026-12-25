# -*- coding: utf-8 -*-
"""部署后清 Cloudflare 边缘缓存（capechina.org）。

用法: python tools/cf_purge.py
Token: ~/.claude/secrets/cape-cf-token.txt（权限 Zone→Cache Purge:Edit + Zone→Read，不进 git）
"""
import os, json, urllib.request

TOKEN_FILE = os.path.join(os.path.expanduser("~"), ".claude", "secrets", "cape-cf-token.txt")
ZONE_ID = "5fe960a0d77fe4fa4f85827b4ac8195a"


def main():
    token = open(TOKEN_FILE, encoding="utf-8").read().strip()
    req = urllib.request.Request(
        "https://api.cloudflare.com/client/v4/zones/%s/purge_cache" % ZONE_ID,
        data=json.dumps({"purge_everything": True}).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        print("purge:", r.status, r.read().decode()[:160])


if __name__ == "__main__":
    main()
