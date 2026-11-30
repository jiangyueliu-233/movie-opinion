# -*- coding: utf-8 -*-
"""导出可入库的小样本：两平台各 50 条，共 100 条。

全量语料（7800 条）不入版本库；这个文件用于让读者检查数据格式并跑通管线。
输出 samples/sample_100.csv
"""
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = os.path.join(ROOT, "data_processed", "corpus.csv")
OUT = os.path.join(ROOT, "samples", "sample_100.csv")

COLS = ["platform", "film", "star_raw", "scale", "star_norm10", "text", "text_len", "time"]


def main():
    d = pd.read_csv(CORPUS)
    d = d[d.text.str.len() >= 6]
    parts = []
    for plat, n in [("douban", 50), ("maoyan", 50)]:
        sub = d[d.platform == plat]
        # 按影片分层，避免样本全落在同一部片上
        parts.append(sub.groupby("film", group_keys=False).head(
            max(1, n // sub.film.nunique() + 1)).head(n))
    s = pd.concat(parts).sample(frac=1.0, random_state=42)[COLS]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    s.to_csv(OUT, index=False, encoding="utf-8-sig")
    print("写出", OUT, s.shape)
    print(s.groupby("platform").size().to_string())


if __name__ == "__main__":
    main()
