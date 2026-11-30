# -*- coding: utf-8 -*-
"""表2：逐片评分对照（从 26 部片里按豆瓣评分等距抽 10 部，覆盖全距）。

输出 results/table2_films.csv 与 results/table2_films.md
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.common import ROOT  # noqa: E402

RES = os.path.join(ROOT, "results")


def main():
    d = pd.read_csv(os.path.join(RES, "film_scores.csv"))
    d = d.sort_values("douban_rate").reset_index(drop=True)
    n = len(d)
    idx = sorted(set(np.linspace(0, n - 1, 10).round().astype(int).tolist()))
    t = d.iloc[idx].copy()
    t["rank_douban"] = t.index + 1
    t = t[["film", "douban_rate", "maoyan_rate", "diff"]]

    t.columns = ["影片", "豆瓣", "猫眼", "差值"]
    t = t.reset_index(drop=True)

    # 全样本基准行
    base = pd.DataFrame([{"影片": "全样本均值（26 部）",
                          "豆瓣": round(d.douban_rate.mean(), 2),
                          "猫眼": round(d.maoyan_rate.mean(), 2),
                          "差值": round(d["diff"].mean(), 2)}])

    out = pd.concat([t, base], ignore_index=True)
    out.to_csv(os.path.join(RES, "table2_films.csv"), index=False, encoding="utf-8-sig")

    with open(os.path.join(RES, "table2_films.md"), "w", encoding="utf-8") as f:
        f.write("| 影片 | 豆瓣 | 猫眼 | 差值 |\n|---|---|---|---|\n")
        for _, r in out.iterrows():
            f.write(f"| {r['影片']} | {r['豆瓣']:.1f} | {r['猫眼']:.1f} | +{r['差值']:.1f} |\n")

    print(out.to_string(index=False))
    print()
    print("全 26 部：豆瓣 %.3f  猫眼 %.3f  差 %.3f  (std %.3f / %.3f)"
          % (d.douban_rate.mean(), d.maoyan_rate.mean(), d["diff"].mean(),
             d.douban_rate.std(ddof=1), d.maoyan_rate.std(ddof=1)))
    print("极小 %.1f / 极大 %.1f" % (d["diff"].min(), d["diff"].max()))


if __name__ == "__main__":
    main()
