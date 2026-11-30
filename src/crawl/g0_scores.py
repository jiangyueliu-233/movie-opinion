# -*- coding: utf-8 -*-
"""G0 补充：两平台作品级评分（与评论采样窗无关，可直接跨平台比较）"""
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

FILMS = [
    ("好东西", "36154853", "1491059"),
    ("小小的我", "36498717", "1502244"),
    ("热辣滚烫", "36081094", "1478901"),
    ("第二十条", "36208094", "1489349"),
    ("飞驰人生2", "36369452", "1495728"),
    ("抓娃娃", "36653918", "1516983"),
    ("周处除三害", "36151692", "1488960"),
    ("默杀", "36877322", "1528124"),
    ("志愿军：存亡之战", "36296618", "1491310"),
]

RE_MY_SCORE = re.compile(r"猫眼购票评分\s*([\d.]+)")


def douban_rate(sid):
    url = f"https://movie.douban.com/j/subject_abstract?subject_id={sid}"
    st, text, hd, err = fetch(url, referer="https://movie.douban.com/", delay=2.0)
    if err:
        return None, None, err
    try:
        d = json.loads(text)["subject"]
        return d.get("rate"), d.get("star"), None
    except Exception as e:
        return None, None, str(e)[:80]


def maoyan_rate(mid):
    url = f"https://m.maoyan.com/asgard/movie/{mid}"
    st, text, hd, err = fetch(url, referer="https://m.maoyan.com/", delay=2.0)
    if err:
        return None, err
    m = RE_MY_SCORE.search(text)
    return (float(m.group(1)) if m else None), None


def main():
    rows = []
    for name, sid, mid in FILMS:
        db_rate, db_star, e1 = douban_rate(sid)
        my_rate, e2 = maoyan_rate(mid)
        diff = round(my_rate - db_rate, 2) if (my_rate and db_rate) else None
        rows.append({
            "film": name, "douban_rate": db_rate, "douban_star5": db_star,
            "maoyan_rate": my_rate, "diff_maoyan_minus_douban": diff,
            "err_douban": e1, "err_maoyan": e2,
        })
        print(f"{name:14s} 豆瓣 {db_rate}  猫眼 {my_rate}  差 {diff}")
        time.sleep(1.2)

    path = os.path.join(RES, "g0_scores.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    diffs = [r["diff_maoyan_minus_douban"] for r in rows if r["diff_maoyan_minus_douban"] is not None]
    print(f"\n平均平台差: {sum(diffs)/len(diffs):+.2f} 分（猫眼 − 豆瓣），范围 {min(diffs):+.1f} ~ {max(diffs):+.1f}")
    print("saved:", path)


if __name__ == "__main__":
    main()
