# -*- coding: utf-8 -*-
"""G0 探针 · 豆瓣侧

只回答四个问题，不采集全量：
  Q1 电影页评分 / 评分人数能否无登录拿到？
  Q2 短评页能否无登录拿到？一页多少条？翻页上限？
  Q3 短评是否带"单条星评"？（决定 RQ3 走方案 A 还是 B）
  Q4 长评是否带 力荐/推荐/还行/较差/很差 五档标签？

输出：results/g0_douban.json + docs/g0_douban.md（人读版）
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http_util import fetch, encode

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(ROOT, "results")
DOCS = os.path.join(ROOT, "docs")

# 候选片单：近两年国产院线片，豆瓣与猫眼都应覆盖
CANDIDATES = [
    "好东西",
    "小小的我",
    "热辣滚烫",
    "第二十条",
    "飞驰人生2",
    "抓娃娃",
    "周处除三害",
    "默杀",
    "志愿军：存亡之战",
]

RE_AVG = re.compile(r'property="v:average">\s*([\d.]+)\s*<')
RE_VOTES = re.compile(r'property="v:votes">\s*([\d,]+)\s*<')
RE_TITLE = re.compile(r'property="v:itemreviewed">\s*([^<]+)\s*<')
RE_YEAR = re.compile(r'<span class="year">\(([^)]+)\)</span>')
# 短评条目
RE_COMMENT_ITEM = re.compile(r'<div class="comment-item"[^>]*data-cid="(\d+)"')
# 单条星评：豆瓣用 allstarNN rating 表示
RE_STAR = re.compile(r'class="allstar(\d+) rating"')
RE_COMMENT_TIME = re.compile(r'<span class="comment-time[^"]*" title="([^"]+)"')
RE_SHORT_TEXT = re.compile(r'<span class="short">\s*(.*?)\s*</span>', re.S)
# 长评态度
RE_REVIEW_LABEL = re.compile(r'<span class="(?:main-title-rating|review-rating)"[^>]*>\s*([^<]*?)\s*</span>')


def resolve(name):
    """用 subject_suggest 拿豆瓣 id。"""
    url = f"https://movie.douban.com/j/subject_suggest?q={encode(name)}"
    st, text, hd, err = fetch(url, delay=2.5)
    if err:
        return None, err
    try:
        items = json.loads(text)
    except Exception:
        return None, "json 解析失败"
    movies = [x for x in items if x.get("type") == "movie"]
    if not movies:
        return None, "无 movie 类型结果"
    top = movies[0]
    return {"id": top["id"], "title": top.get("title"), "year": top.get("year")}, None


def probe_subject(sid):
    url = f"https://movie.douban.com/subject/{sid}/"
    st, text, hd, err = fetch(url, delay=3.0)
    out = {"url": url, "http": st, "err": err, "len": len(text)}
    if err:
        return out
    m = RE_AVG.search(text)
    v = RE_VOTES.search(text)
    out["rating"] = float(m.group(1)) if m else None
    out["votes"] = int(v.group(1).replace(",", "")) if v else None
    t = RE_TITLE.search(text)
    out["title"] = t.group(1) if t else None
    y = RE_YEAR.search(text)
    out["year"] = y.group(1) if y else None
    out["redirected_to_login"] = ("accounts/login" in text[:2000]) or ("sec.douban.com" in url)
    return out


def probe_comments(sid, status="P"):
    """短评页；status=P 只看好评，用于判断条目结构。"""
    url = f"https://movie.douban.com/subject/{sid}/comments?start=0&limit=20&status={status}&sort=new_score"
    st, text, hd, err = fetch(url, delay=3.0, referer=f"https://movie.douban.com/subject/{sid}/")
    out = {"url": url, "http": st, "err": err, "len": len(text)}
    if err:
        return out
    cids = RE_COMMENT_ITEM.findall(text)
    out["n_items"] = len(cids)
    out["has_star_rating"] = len(RE_STAR.findall(text))
    out["star_values"] = RE_STAR.findall(text)[:8]
    out["has_comment_time"] = len(RE_COMMENT_TIME.findall(text))
    out["sample_times"] = RE_COMMENT_TIME.findall(text)[:3]
    shorts = RE_SHORT_TEXT.findall(text)
    out["n_short_text"] = len(shorts)
    out["first_short"] = re.sub(r"<[^>]+>", "", shorts[0])[:80] if shorts else None
    out["login_wall"] = ("登录" in text and len(cids) == 0)
    return out


def probe_reviews(sid):
    """长评页；看是否带五档态度标签。"""
    url = f"https://movie.douban.com/subject/{sid}/reviews?start=0"
    st, text, hd, err = fetch(url, delay=3.0, referer=f"https://movie.douban.com/subject/{sid}/")
    out = {"url": url, "http": st, "err": err, "len": len(text)}
    if err:
        return out
    out["n_review_rows"] = text.count('class="review-item"')
    labels = [x.strip() for x in RE_REVIEW_LABEL.findall(text) if x.strip()]
    out["labels"] = labels[:10]
    out["has_any_label"] = len(labels) > 0
    for kw in ["力荐", "推荐", "还行", "较差", "很差"]:
        out[f"label_{kw}"] = kw in text
    return out


def main():
    os.makedirs(RES, exist_ok=True)
    report = {"platform": "douban", "candidates": []}
    for name in CANDIDATES:
        row = {"query": name}
        meta, err = resolve(name)
        if err:
            row["resolve_err"] = err
            report["candidates"].append(row)
            print(f"[resolve-fail] {name}: {err}")
            continue
        row.update(meta)
        sub = probe_subject(meta["id"])
        row["subject"] = sub
        cm = probe_comments(meta["id"])
        row["comments"] = cm
        rv = probe_reviews(meta["id"])
        row["reviews"] = rv
        report["candidates"].append(row)
        print(f"{name:12s} id={meta['id']:>9s} rating={sub.get('rating')} "
              f"votes={sub.get('votes')} 短评={cm.get('n_items')} 星评={cm.get('has_star_rating')} "
              f"长评标签={rv.get('labels')[:3]}")

    with open(os.path.join(RES, "g0_douban.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("\nsaved:", os.path.join(RES, "g0_douban.json"))


if __name__ == "__main__":
    main()
