# -*- coding: utf-8 -*-
"""WP-03 第 2 步：全量采集 + 统一语料

对 results/film_list.csv 中 usable=True 的每一部：
  - 豆瓣 rexxar interests 翻 3 页（150 条）
  - 猫眼 mmdb comments 翻 5 页（150 条）
  - 各自落 data_raw/{platform}_{filmkey}.json（原始响应留存，便于复现与核查）
统一成 data_processed/corpus.csv：
  review_id, platform, film, film_key, star_raw, scale, star_norm10, text, text_len, time, ip, votes
另出 results/film_scores.csv：片名 + 两平台作品级评分（豆瓣 subject_abstract / 猫眼 asgard meta）。
"""
import csv
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http_util import fetch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(ROOT, "results")
RAW = os.path.join(ROOT, "data_raw")
PROC = os.path.join(ROOT, "data_processed")

DB_PAGE, DB_WANT = 50, 150
MY_PAGE, MY_WANT = 30, 150
RE_MY_SCORE = re.compile(r"猫眼购票评分\s*([\d.]+)")


def douban_comments(sid, name):
    ref = f"https://m.douban.com/movie/subject/{sid}/"
    out, seen, start = [], set(), 0
    while len(out) < DB_WANT and start <= 300:
        url = (f"https://m.douban.com/rexxar/api/v2/movie/{sid}/interests"
               f"?count={DB_PAGE}&order_by=time&start={start}")
        st, text, hd, err = fetch(url, referer=ref, delay=1.5)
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
            star = r.get("value")
            out.append({
                "review_id": f"db_{cid}",
                "platform": "douban",
                "film": name,
                "star_raw": star,
                "scale": 5,
                "star_norm10": round(star * 2, 2) if star else None,
                "text": (it.get("comment") or "").replace("\n", " ").strip(),
                "time": it.get("create_time"),
                "ip": it.get("ip_location"),
                "votes": it.get("vote_count"),
            })
        start += DB_PAGE
    return out[:DB_WANT]


def maoyan_comments(mid, name):
    ref = f"https://www.maoyan.com/films/{mid}"
    out, seen, off = [], set(), 0
    while len(out) < MY_WANT and off <= 2000:
        url = (f"https://m.maoyan.com/mmdb/comments/movie/{mid}.json"
               f"?v=yes&offset={off}&startTime=0&limit={MY_PAGE}")
        st, text, hd, err = fetch(url, referer=ref, delay=1.5)
        if err:
            break
        try:
            cmts = json.loads(text).get("cmts", [])
        except Exception:
            break
        if not cmts:
            break
        for c in cmts:
            cid = c.get("id")
            if not cid or cid in seen:
                continue
            seen.add(cid)
            score = c.get("score")
            ts = c.get("startTime") or c.get("time")
            if not (isinstance(ts, str) and len(ts) >= 10):
                try:
                    ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(int(ts) / 1000))
                except Exception:
                    ts = None
            out.append({
                "review_id": f"my_{cid}",
                "platform": "maoyan",
                "film": name,
                "star_raw": score,
                "scale": 10,
                "star_norm10": score,
                "text": (c.get("content") or "").replace("\n", " ").strip(),
                "time": ts,
                "ip": c.get("ipLocName") or c.get("cityName"),
                "votes": c.get("upCount"),
            })
        off += MY_PAGE
    return out[:MY_WANT]


def film_scores(dbid, mid, name):
    db = my = None
    st, text, hd, err = fetch(f"https://movie.douban.com/j/subject_abstract?subject_id={dbid}",
                              referer="https://movie.douban.com/", delay=1.5)
    if not err:
        try:
            db = float(json.loads(text)["subject"]["rate"])
        except Exception:
            pass
    st, text, hd, err = fetch(f"https://m.maoyan.com/asgard/movie/{mid}",
                              referer="https://m.maoyan.com/", delay=1.5, mobile=True)
    if not err:
        m = RE_MY_SCORE.search(text)
        my = float(m.group(1)) if m else None
    return {"film": name, "douban_rate": db, "maoyan_rate": my,
            "diff": round(my - db, 2) if (my is not None and db is not None) else None}


def main():
    for d in (RES, RAW, PROC):
        os.makedirs(d, exist_ok=True)
    rows = [r for r in csv.DictReader(open(os.path.join(RES, "film_list.csv"), encoding="utf-8-sig"))
            if str(r.get("usable")) == "True"]
    print(f"待采集 {len(rows)} 部\n")

    corpus, scores = [], []
    for i, r in enumerate(rows, 1):
        name, sid, mid = r["title"], r["douban_id"], r["maoyan_id"]
        print(f"[{i}/{len(rows)}] {name}  豆瓣{sid} / 猫眼{mid}")
        db = douban_comments(sid, name)
        my = maoyan_comments(mid, name)
        json.dump(db, open(os.path.join(RAW, f"douban_{sid}.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        json.dump(my, open(os.path.join(RAW, f"maoyan_{mid}.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        sc = film_scores(sid, mid, name)
        scores.append(sc)
        print(f"      豆瓣 {len(db):>3d} 条（带星 {sum(1 for x in db if x['star_raw'])}）  "
              f"猫眼 {len(my):>3d} 条（带分 {sum(1 for x in my if x['star_raw'])}）  "
              f"评分 {sc['douban_rate']} / {sc['maoyan_rate']}")
        corpus.extend(db)
        corpus.extend(my)

    for x in corpus:
        x["text_len"] = len(x["text"] or "")

    cpath = os.path.join(PROC, "corpus.csv")
    fields = ["review_id", "platform", "film", "star_raw", "scale", "star_norm10",
              "text", "text_len", "time", "ip", "votes"]
    with open(cpath, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(corpus)

    spath = os.path.join(RES, "film_scores.csv")
    with open(spath, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(scores[0].keys()))
        w.writeheader()
        w.writerows(scores)

    nd = sum(1 for x in corpus if x["platform"] == "douban")
    nm = sum(1 for x in corpus if x["platform"] == "maoyan")
    print(f"\n合计 {len(corpus)} 条（豆瓣 {nd} / 猫眼 {nm}），{len(rows)} 部片")
    print("语料:", cpath)
    print("评分:", spath)


if __name__ == "__main__":
    main()
