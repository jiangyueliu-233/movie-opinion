# -*- coding: utf-8 -*-
"""表 1：逐片评分（按豆瓣排序等距抽 8 部，覆盖区间两端）+ 全样本均值行。"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = os.path.join(ROOT, "results", "film_scores.csv")
d = pd.read_csv(src).sort_values("douban_rate").reset_index(drop=True)
n = len(d)
k = min(8, n)
idx = np.unique(np.linspace(0, n - 1, k).round().astype(int))
sel = d.iloc[idx][["film", "douban_rate", "maoyan_rate", "diff"]].copy()

header = ["影片", "豆瓣", "猫眼", "差值"]
rows = []
for _, r in sel.iterrows():
    name = r["film"] if len(r["film"]) <= 12 else r["film"][:11] + "…"
    rows.append([name, f"{r.douban_rate:.1f}", f"{r.maoyan_rate:.1f}", f"{r['diff']:+.1f}"])
rows.append(["全样本均值（26 部）",
             f"{d.douban_rate.mean():.1f}",
             f"{d.maoyan_rate.mean():.1f}",
             f"{d['diff'].mean():+.1f}"])

out = pd.DataFrame(rows, columns=header)
out.to_csv(os.path.join(ROOT, "results", "table2_films.csv"), index=False, encoding="utf-8-sig")
with open(os.path.join(ROOT, "results", "table2_films.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write("| " + " | ".join(header) + " |\n")
    f.write("|" + "---|" * len(header) + "\n")
    for r in rows:
        f.write("| " + " | ".join(r) + " |\n")

print("films:", len(sel), "| douban_mean %.3f maoyan_mean %.3f diff %.3f" %
      (d.douban_rate.mean(), d.maoyan_rate.mean(), d["diff"].mean()))
print(out.to_string(index=False))
