# -*- coding: utf-8 -*-
"""长度分层稳健性：检验主要结论是否由评论长度驱动。

用 300 条人工盲标样本（附文本长度）与无泄漏留出预测 holdout_per_item.csv，
按长度三分档，逐档看三件事：
  1) 人工标签的正面占比（文本侧）在两平台是否仍是猫眼更高；
  2) 评分均值（评分侧）在两平台是否仍是猫眼更高；
  3) TextCNN 对人工标签的准确率是否在豆瓣一侧始终更低。

输出 results/length_robustness.csv 与 .json。
"""
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load():
    smp = pd.read_csv(os.path.join(ROOT, "annotation", "annotation_samples.csv"), encoding="utf-8-sig")
    lab = json.load(open(os.path.join(ROOT, "annotation", "labels.json"), encoding="utf-8"))
    smp["label"] = smp["anno_id"].map(lab)
    smp["len"] = smp["text"].astype(str).str.len()
    per = pd.read_csv(os.path.join(ROOT, "results", "holdout_per_item.csv"), encoding="utf-8-sig")
    df = smp.merge(per[["anno_id", "textcnn", "tfidf_lr", "lexicon"]], on="anno_id", how="left")
    df["hit"] = (df["textcnn"] == df["label"]).astype(int)
    df["hit_lr"] = (df["tfidf_lr"] == df["label"]).astype(int)
    df["hit_lex"] = (df["lexicon"] == df["label"]).astype(int)
    df["pos_h"] = (df["label"] == "pos").astype(int)
    return df


def main():
    df = load()
    q = df["len"].quantile([1 / 3, 2 / 3]).tolist()
    edges = [0, q[0], q[1], 10 ** 6]
    names = [f"短（≤{int(q[0])} 字）", f"中（{int(q[0])+1}–{int(q[1])} 字）", f"长（>{int(q[1])} 字）"]
    df["band"] = pd.cut(df["len"], bins=edges, labels=names, include_lowest=True)

    rows = []
    for b in names:
        s = df[df["band"] == b]
        for plat in ["douban", "maoyan"]:
            p = s[s["platform"] == plat]
            rows.append({
                "长度档": b,
                "平台": "豆瓣" if plat == "douban" else "猫眼",
                "n": len(p),
                "人工正面占比": round(p["pos_h"].mean(), 4),
                "评分均值(10分制)": round(p["star_norm10"].mean(), 3),
                "TextCNN准确率": round(p["hit"].mean(), 4),
                "TFIDF+LR准确率": round(p["hit_lr"].mean(), 4),
                "词典法准确率": round(p["hit_lex"].mean(), 4),
            })
    tab = pd.DataFrame(rows)
    tab.to_csv(os.path.join(ROOT, "results", "length_robustness.csv"), index=False, encoding="utf-8-sig")

    # 方向性检验：每一档里，猫眼是否仍然「评分更高、文本更正面、TextCNN 更准」
    out = {"quantile_edges": [round(x, 1) for x in q], "bands": names, "rows": rows}
    for b in names:
        s = df[df["band"] == b]
        d, m = s[s.platform == "douban"], s[s.platform == "maoyan"]
        out[b] = {
            "rating_gap": round(float(m["star_norm10"].mean() - d["star_norm10"].mean()), 3),
            "text_pos_gap": round(float(m["pos_h"].mean() - d["pos_h"].mean()), 4),
            "cnn_gap": round(float(m["hit"].mean() - d["hit"].mean()), 4),
            "n_douban": int(len(d)), "n_maoyan": int(len(m)),
        }
    json.dump(out, open(os.path.join(ROOT, "results", "length_robustness.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print(tab.to_string(index=False))
    print()
    for b in names:
        o = out[b]
        print(f"{b}: 评分差 {o['rating_gap']:+.2f} / 文本正面差 {o['text_pos_gap']*100:+.1f}pp / "
              f"TextCNN 差 {o['cnn_gap']*100:+.1f}pp  (n={o['n_douban']}+{o['n_maoyan']})")


if __name__ == "__main__":
    main()
