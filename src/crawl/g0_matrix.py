# -*- coding: utf-8 -*-
"""G0 可行性实测：两平台同片覆盖矩阵

对每部候选电影，各拉取上限内的评论，统计：
  - 能否无登录获取 / 条数 / 单条评分覆盖率 / 时间跨度
产出：
  results/g0_matrix.csv        机器可读的矩阵
  samples/douban_<sid>.csv     豆瓣样本（G0 留证，供报告附录与仓库示例）
  samples/maoyan_<mid>.csv     猫眼样本
"""
import csv
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http_util import fetch, encode

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(ROOT, "results")
SAMPLES = os.path.join(ROOT, "samples")

# 片单：票房榜已匹配到的猫眼 id（见 results/maoyan_index.json）
FILMS = [
    ("好东西", "36154853", "1491059", "2024-11-22"),
    ("小小的我", "36498717", "1502244", "2024-12-27"),
    ("热辣滚烫", "36081094", "1478901", "2024-02-10"),
    ("第二十条", "36208094", "1489349", "2024-02-10"),
    ("飞驰人生2", "36369452", "1495728", "2024-02-10"),
    ("抓娃娃", "36653918", "1516983", "2024-07-16"),
    ("周处除三害", "36151692", "1488960", "2024-03-01"),
    ("默杀", "36877322", "1528124", "2024-07-03"),
    ("志愿军：存亡之战", "36296618", "1491310", "2024-09-30"),
]

DB_MAX = 150      # 豆瓣实测上限
MY_MAX = 150      # 猫眼实测可翻到 1000+，这里与豆瓣对齐
MY_PAGE = 30


def douban_comments(sid, want=DB_MAX):
    ref = f"https://m.douban.com/movie/subject/{sid}/"
    out, seen = [], set()
    start = 0
    while len(out) < want:
        url = (f"https://m.douban.com/rexxar/api/v2/movie/{sid}/interests"
               f"?count=50&order_by=time&start={start}")
        st, text, hd, err = fetch(url, referer=ref, delay=1.6)
        if err:
            break
        try:
            batch = json.loads(text).get("interests", [])
        except Exception:
            break
        if not batch:
            break
        for it in batch:
            cid = it.get("id")
            if not cid or cid in seen:
                continue
            seen.add(cid)
            r = it.get("rating") or {}
            out.append({
                "review_id": f"db_{cid}",
                "star": r.get("value"),
                "text": (it.get("comment") or "").replace("\n", " ").strip(),
                "time": it.get("create_time"),
                "ip": it.get("ip_location"),
                "votes": it.get("vote_count"),
            })
        start += 50
        if start > 300:
            break
    return out[:want]


def maoyan_comments(mid, want=MY_MAX):
    ref = f"https://www.maoyan.com/films/{mid}"
    out, seen = [], set()
    off = 0
    while len(out) < want:
        url = (f"https://m.maoyan.com/mmdb/comments/movie/{mid}.json"
               f"?v=yes&offset={off}&startTime=0&limit={MY_PAGE}")
        st, text, hd, err = fetch(url, referer=ref, delay=1.6)
        if err:
            break
        try:
            d = json.loads(text)
        except Exception:
            break
        cmts = d.get("cmts", [])
        if not cmts:
            break
        for c in cmts:
            cid = c.get("id")
            if not cid or cid in seen:
                continue
            seen.add(cid)
            ts = c.get("startTime") or c.get("time")
            if isinstance(ts, str) and len(ts) >= 10:
                ts_txt = ts
            else:
                try:
                    ts_txt = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(int(ts) / 1000))
                except Exception:
                    ts_txt = None
            out.append({
                "review_id": f"my_{cid}",
                "star10": c.get("score"),
                "text": (c.get("content") or "").replace("\n", " ").strip(),
                "time": ts_txt,
                "ip": c.get("ipLocName"),
                "votes": c.get("upCount"),
            })
        off += MY_PAGE
        if off > 2000:
            break
    return out[:want]


def save_csv(path, rows, fields):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main():
    os.makedirs(RES, exist_ok=True)
    os.makedirs(SAMPLES, exist_ok=True)
    matrix = []
    for name, sid, mid, release in FILMS:
        print(f"\n=== {name}  豆瓣{sid} / 猫眼{mid} ===")
        db = douban_comments(sid)
        db_star = sum(1 for r in db if r.get("star"))
        print(f"  豆瓣: {len(db)} 条, 带星 {db_star} ({db_star/max(len(db),1)*100:.0f}%), "
              f"时间 {db[-1]['time'] if db else '-'} ~ {db[0]['time'] if db else '-'}")
        save_csv(os.path.join(SAMPLES, f"douban_{sid}.csv"), db,
                 ["review_id", "star", "text", "time", "ip", "votes"])

        my = maoyan_comments(mid)
        my_star = sum(1 for r in my if r.get("star10"))
        print(f"  猫眼: {len(my)} 条, 带分 {my_star} ({my_star/max(len(my),1)*100:.0f}%), "
              f"时间 {my[-1]['time'] if my else '-'} ~ {my[0]['time'] if my else '-'}")
        save_csv(os.path.join(SAMPLES, f"maoyan_{mid}.csv"), my,
                 ["review_id", "star10", "text", "time", "ip", "votes"])

        matrix.append({
            "film": name, "release": release,
            "douban_id": sid, "douban_n": len(db), "douban_star_cover": round(db_star / max(len(db), 1), 3),
            "douban_time_min": min([r["time"] for r in db if r["time"]], default=None),
            "douban_time_max": max([r["time"] for r in db if r["time"]], default=None),
            "maoyan_id": mid, "maoyan_n": len(my), "maoyan_star_cover": round(my_star / max(len(my), 1), 3),
            "maoyan_time_min": min([r["time"] for r in my if r["time"]], default=None),
            "maoyan_time_max": max([r["time"] for r in my if r["time"]], default=None),
            "pass": (len(db) >= 50 and len(my) >= 50),
        })

    path = os.path.join(RES, "g0_matrix.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(matrix[0].keys()))
        w.writeheader()
        w.writerows(matrix)

    ok = sum(1 for m in matrix if m["pass"])
    tot_db = sum(m["douban_n"] for m in matrix)
    tot_my = sum(m["maoyan_n"] for m in matrix)
    print(f"\n{'='*60}")
    print(f"通过片数（两平台各 ≥50 条）: {ok}/{len(matrix)}")
    print(f"可采总计: 豆瓣 {tot_db} 条 / 猫眼 {tot_my} 条 / 合计 {tot_db + tot_my} 条")
    print(f"矩阵已存: {path}")


if __name__ == "__main__":
    main()
