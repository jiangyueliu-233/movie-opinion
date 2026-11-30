# -*- coding: utf-8 -*-
"""把散落在各 json 里的关键数字汇总成一张「打分—文字」校准表（RQ2 的最终口径）。

核心表的三行测度里，只有「词典法」完全不依赖评分——它从没看过任何星级，
所以最干净：拿它当第三方读数，和两平台的评分分布对照，得到各自的「打分溢价」。
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.common import ROOT, save_json  # noqa: E402


def j(name):
    p = os.path.join(ROOT, "results", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def main():
    lex = j("metrics_lexicon.json")
    rq2t = j("rq2_text_vs_rating_textcnn.json")
    cross = j("rq2_cross_platform_tfidf.json")

    # 词典法：独立于评分
    rows = []
    for plat, nm in [("douban", "豆瓣"), ("maoyan", "猫眼")]:
        text_pos = lex[f"{plat}_lex_pos_rate"]
        text_neg = lex[f"{plat}_lex_neg_rate"]
        rate_pos = rq2t["dist"][plat]["rating"]["pos"]
        rate_neg = rq2t["dist"][plat]["rating"]["neg"]
        rows.append({"平台": nm, "词典判正": text_pos, "评分正": rate_pos, "溢价(正)": rate_pos - text_pos,
                     "词典判负": text_neg, "评分负": rate_neg, "溢价(负)": rate_neg - text_neg})

    print("=== 表A 词典法（完全不看评分）vs 用户评分 ===")
    for r in rows:
        print(f"{r['平台']}: 文字正 {r['词典判正']*100:.1f}%  评分正 {r['评分正']*100:.1f}%  "
              f"溢价 {r['溢价(正)']*100:+.1f}pp ｜ 文字负 {r['词典判负']*100:.1f}%  "
              f"评分负 {r['评分负']*100:.1f}%  溢价 {r['溢价(负)']*100:+.1f}pp")

    # 跨平台模型读数（只有 豆瓣→猫眼 可用）
    cp = cross["douban2maoyan"]
    print("\n=== 表B 豆瓣上训练的模型去读猫眼文字（零样本）===")
    print(f"  预测正 {cp['pred_dist']['pos']*100:.1f}%  vs 猫眼评分正 {cp['true_dist']['pos']*100:.1f}%"
          f"  → 溢价 {(cp['true_dist']['pos']-cp['pred_dist']['pos'])*100:+.1f}pp")
    print(f"  迁移准确率 {cp['acc']:.4f}（猫眼多数类基线 {cp['true_dist']['pos']:.4f}）")

    # 两种独立测度是否一致指向「猫眼溢价更大」
    prem_lex_db = rows[0]["溢价(正)"]
    prem_lex_my = rows[1]["溢价(正)"]
    prem_cp_my = cp["true_dist"]["pos"] - cp["pred_dist"]["pos"]
    verdict = prem_lex_my > prem_lex_db and prem_cp_my > 0
    print(f"\n两种测度一致性：词典法 猫眼({prem_lex_my*100:+.1f}pp) > 豆瓣({prem_lex_db*100:+.1f}pp)；"
          f"跨平台模型 猫眼 {prem_cp_my*100:+.1f}pp  → {'一致' if verdict else '不一致'}")

    out = {"table_lexicon": rows, "cross_platform_maoyan": {
        "model_text_pos": cp["pred_dist"]["pos"], "rating_pos": cp["true_dist"]["pos"],
        "premium": round(float(prem_cp_my), 4), "transfer_acc": cp["acc"]},
        "consistent": bool(verdict)}
    print("\n已写", save_json(out, "rq2_calibration.json"))

    # 写成 markdown 片段，供报告直接引用
    md = ["| 平台 | 文字正面率(词典) | 评分正面率 | 打分溢价 | 文字负面率(词典) | 评分负面率 |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['平台']} | {r['词典判正']*100:.1f}% | {r['评分正']*100:.1f}% | "
                  f"**{r['溢价(正)']*100:+.1f}pp** | {r['词典判负']*100:.1f}% | {r['评分负']*100:.1f}% |")
    with open(os.path.join(ROOT, "results", "tableA_calibration.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print("已写 results/tableA_calibration.md")


if __name__ == "__main__":
    main()
