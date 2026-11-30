# -*- coding: utf-8 -*-
"""WP-03 第 1 步：片单匹配与可用性验证

从猫眼全年票房榜（results/maoyan_index.json，300 部）里筛 2023–2024 上映的片，
用豆瓣 suggest 接口按「片名 + 年份」双重匹配豆瓣 id，再双平台各探一次确认有评论。
产出 results/film_list.csv（候选 + 匹配结果 + 可用性标记）。
"""
import csv
import json
import os
import re
import sys
import time
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http_util import fetch, UA_MOBILE

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(ROOT, "results")

YEARS = ("2023", "2024")


def load_index():
    with open(os.path.join(RES, "maoyan_index.json"), encoding="utf-8") as f:
        return json.load(f)


def match_douban(title, year):
    """返回 (douban_id, 命中标题, 命中类型) 或 (None, None, 原因)"""
    url = f"https://movie.douban.com/j/subject_suggest?q={quote(title)}"
    st, text, hd, err = fetch(url, referer="https://movie.douban.com/", delay=1.8)
    if err:
        return None, None, f"err:{err}"
    try:
        items = json.loads(text)
    except Exception:
        return None, None, "json_fail"
    if not items:
        return None, None, "no_hit"
    # 优先精确同名 + 同年份
    for it in items:
        if it.get("title") == title and it.get("year") == year and it.get("type") == "movie":
            return it.get("id"), it.get("title"), "exact"
    # 退一步：同名、年份差一年以内（重映/跨年情况）
    for it in items:
        if it.get("title") == title and it.get("type") == "movie":
            y = it.get("year") or ""
            if y and abs(int(y) - int(year)) <= 1:
                return it.get("id"), it.get("title"), f"year_near:{y}"
    return None, None, f"no_exact(first={items[0].get('title')}/{items[0].get('year')})"


def probe_douban(sid):
    url = (f"https://m.douban.com/rexxar/api/v2/movie/{sid}/interests"
           f"?count=50&order_by=time&start=0")
    st, text, hd, err = fetch(url, referer=f"https://m.douban.com/movie/subject/{sid}/", delay=1.8)
    if err:
        return 0, err
    try:
        return len(json.loads(text).get("interests", [])), None
    except Exception as e:
        return 0, str(e)[:60]


def probe_maoyan(mid):
    url = (f"https://m.maoyan.com/mmdb/comments/movie/{mid}.json"
           f"?v=yes&offset=0&startTime=0&limit=30")
    st, text, hd, err = fetch(url, referer=f"https://www.maoyan.com/films/{mid}", delay=1.8)
    if err:
        return 0, err
    try:
        return len(json.loads(text).get("cmts", [])), None
    except Exception as e:
        return 0, str(e)[:60]


def main():
    idx = load_index()
    cands = []
    for title, info in idx.items():
        m = re.match(r"(\d{4})-\d{2}-\d{2}", info.get("date", ""))
        if not m or m.group(1) not in YEARS:
            continue
        cands.append((title, info["maoyan_id"], m.group(1), info.get("date", "")))

    print(f"2023–2024 候选 {len(cands)} 部\n")
    rows = []
    for title, mid, year, date in cands:
        sid, hit_title, note = match_douban(title, year)
        row = {"title": title, "year": year, "release": date, "maoyan_id": mid,
               "douban_id": sid, "match_note": note,
               "douban_probe": None, "maoyan_probe": None, "usable": False}
        if sid:
            n_db, e1 = probe_douban(sid)
            n_my, e2 = probe_maoyan(mid)
            row["douban_probe"] = n_db
            row["maoyan_probe"] = n_my
            row["usable"] = (n_db >= 20 and n_my >= 20)
            print(f"{title:16s} {year}  豆瓣{sid} probe={n_db:<3d}  猫眼{mid} probe={n_my:<3d}  "
                  f"{'OK' if row['usable'] else '不足'}  [{note}]")
        else:
            print(f"{title:16s} {year}  猫眼{mid}  豆瓣未匹配  [{note}]")
        rows.append(row)
        time.sleep(1.2)

    path = os.path.join(RES, "film_list.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    ok = [r for r in rows if r["usable"]]
    print(f"\n可用片 {len(ok)}/{len(rows)}，已存 {path}")
    print("可用片单：" + "、".join(r["title"] for r in ok))


if __name__ == "__main__":
    main()
