# -*- coding: utf-8 -*-
"""同步飞书「留言墙」：把状态=已公开 的留言写入 data/voices.json（公开页面用）。

前置：lark-cli 已登录（用户身份），Base「CAPE 网站互动」已建好。
用法: python tools/sync_feishu.py
"""
import datetime, io, json, os, shutil, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "voices.json")
BASE_TOKEN = "MNQObAy8iaQqinsssvvctW1Cn3A"
TABLE_ID = "tblrPLHXkZyIpKgd"          # 留言墙
IDENTITY_ORDER = ["顾问", "团队成员", "作者", "读者", "合作伙伴", "Meetup 发起人", "Meetup 参与者", "好朋友", "其他"]
PUBLIC = "已公开"


def fetch_records():
    exe = shutil.which("lark-cli") or "lark-cli"
    tmp = os.path.join(tempfile.gettempdir(), "cape_voices_records.ndjson")
    if os.path.exists(tmp):
        os.remove(tmp)
    cmd = [exe, "base", "+record-list", "--base-token", BASE_TOKEN, "--table-id", TABLE_ID,
           "--format", "ndjson", "--output", tmp, "--overwrite"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if r.returncode != 0 or not os.path.exists(tmp):
        raise SystemExit("lark-cli record-list failed: " + (r.stderr or r.stdout)[:400])
    rows = []
    with io.open(tmp, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def as_list(v):
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x) for x in v if x not in (None, "")]
    if isinstance(v, str):
        return [v] if v else []
    return [str(v)]


def main():
    rows = fetch_records()
    old = {}
    if os.path.exists(OUT):
        try:
            old_data = json.load(io.open(OUT, encoding="utf-8"))
            old = {x.get("id"): x.get("date", "") for x in old_data.get("items", []) if x.get("id")}
        except Exception:
            old = {}
    today = datetime.date.today().strftime("%Y-%m-%d")
    items = []
    for r in rows:
        if PUBLIC not in as_list(r.get("状态")):
            continue
        rid = r.get("record_id") or r.get("id") or ""
        name = str(r.get("称呼") or "").strip()
        text = str(r.get("想说的话") or "").strip()
        if not text:
            continue
        identities = [x for x in as_list(r.get("身份")) if x]
        year = str(r.get("年份或文章") or "").strip()
        items.append({
            "id": rid,
            "name": name or "匿名",
            "identities": identities,
            "text": text,
            "year": year,
            "date": old.get(rid) or today,
        })
    items.sort(key=lambda x: x["date"], reverse=True)
    groups = []
    for g in IDENTITY_ORDER:
        n = sum(1 for it in items if g in it["identities"])
        if n:
            groups.append({"name": g, "count": n})
    data = {"count": len(items), "updated": today, "groups": groups, "items": items}
    json.dump(data, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("voices:", len(items), "| public:", len(items), "| groups:", [(g["name"], g["count"]) for g in groups])


if __name__ == "__main__":
    main()
