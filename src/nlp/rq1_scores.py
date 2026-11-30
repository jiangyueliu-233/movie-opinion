# -*- coding: utf-8 -*-
"""RQ1：两平台作品级评分的水平差、区分度、排序一致性"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(ROOT, "results")


def spearman(a, b):
    ra = pd.Series(a).rank().values
    rb = pd.Series(b).rank().values
    return float(np.corrcoef(ra, rb)[0, 1])


def boot_ci(x, n=5000, seed=42):
    rng = np.random.default_rng(seed)
    x = np.asarray(x, dtype=float)
    m = [rng.choice(x, size=len(x), replace=True).mean() for _ in range(n)]
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def main():
    df = pd.read_csv(os.path.join(RES, "film_scores.csv"), encoding="utf-8-sig").dropna()
    n = len(df)
    db, my, gap = df["douban_rate"].values, df["maoyan_rate"].values, df["diff"].values

    lo, hi = boot_ci(gap)
    out = {
        "n_films": n,
        "douban_mean": round(float(db.mean()), 3),
        "douban_std": round(float(db.std(ddof=1)), 3),
        "douban_range": round(float(db.max() - db.min()), 2),
        "douban_min": float(db.min()), "douban_max": float(db.max()),
        "douban_levels": int(len(set(db))),
        "maoyan_mean": round(float(my.mean()), 3),
        "maoyan_std": round(float(my.std(ddof=1)), 3),
        "maoyan_range": round(float(my.max() - my.min()), 2),
        "maoyan_min": float(my.min()), "maoyan_max": float(my.max()),
        "maoyan_levels": int(len(set(my))),
        "gap_mean": round(float(gap.mean()), 3),
        "gap_ci95": [round(lo, 3), round(hi, 3)],
        "gap_min": round(float(gap.min()), 2), "gap_max": round(float(gap.max()), 2),
        "pearson_level": round(float(np.corrcoef(db, my)[0, 1]), 3),
        "spearman_rank": round(spearman(db, my), 3),
        "pearson_douban_vs_gap": round(float(np.corrcoef(db, gap)[0, 1]), 3),
        "maoyan_cv": round(float(my.std(ddof=1) / my.mean()), 4),
        "douban_cv": round(float(db.std(ddof=1) / db.mean()), 4),
    }
    print("=== RQ1 作品级评分（n=%d）===" % n)
    for k, v in out.items():
        print(f"  {k:26s} {v}")

    df["rank_douban"] = df["douban_rate"].rank(ascending=False)
    df["rank_maoyan"] = df["maoyan_rate"].rank(ascending=False)
    df["rank_shift"] = df["rank_douban"] - df["rank_maoyan"]
    print("\n排序变动最大的 5 部：")
    print(df.reindex(df["rank_shift"].abs().sort_values(ascending=False).index)
          [["film", "douban_rate", "maoyan_rate", "diff", "rank_douban", "rank_maoyan", "rank_shift"]]
          .head(5).to_string(index=False))

    import json
    with open(os.path.join(RES, "rq1_scores_stats.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    df.to_csv(os.path.join(RES, "rq1_film_table.csv"), index=False, encoding="utf-8-sig")
    print("\nsaved results/rq1_scores_stats.json, results/rq1_film_table.csv")


if __name__ == "__main__":
    main()
