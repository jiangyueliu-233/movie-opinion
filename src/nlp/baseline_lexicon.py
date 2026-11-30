# -*- coding: utf-8 -*-
"""路 1：词典法基线。

思路：jieba 分词 → 情感词命中 → 向前 3 个词内检索否定词与程度副词 → 加权求和
      → 按文本长度归一 → 双阈值切三档。
无训练过程，因此直接在全量弱标签上评估，并分平台报告（这本身就是 RQ2 的输入）。
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.common import ROOT, load_corpus, labelled, metrics, save_json  # noqa: E402

import jieba  # noqa: E402

jieba.setLogLevel(60)

with open(os.path.join(ROOT, "src", "nlp", "lexicon_zh.json"), encoding="utf-8") as f:
    LEX = json.load(f)

POS = {w: 1.0 for w in LEX["positive"]}
NEG = {w: -1.0 for w in LEX["negative"]}
NEGATION = set(LEX["negation"])
DEGREE = LEX["degree"]
# 词典里没有、但影视评论高频的口语褒贬
EXTRA = {
    "yyds": 1.5, "爱了": 1.2, "好顶": 1.2, "顶": 0.9, "赞": 1.0, "吹爆": 1.5,
    "不错": 1.0, "可以": 0.5, "还行": 0.4, "中规中矩": 0.0, "一般": -0.2,
    "不行": -1.0, "不行了": -0.8, "劝退": -1.3, "避雷": -1.4, "踩雷": -1.3,
    "差": -1.0, "烂": -1.3, "水": -0.8, "拉胯": -1.3, "崩坏": -1.3,
    "哭": 0.3, "笑": 0.4, "爽": 1.1, "燃": 1.1, "绝": 1.2,
}
POLARITY = {**POS, **NEG, **EXTRA}


def score_text(text):
    toks = [t for t in jieba.lcut(text) if t.strip()]
    if not toks:
        return 0.0, 0
    total, hits = 0.0, 0
    for i, t in enumerate(toks):
        base = POLARITY.get(t)
        if base is None:
            continue
        mul = 1.0
        # 前 3 个 token 内找否定 / 程度
        for j in range(max(0, i - 3), i):
            w = toks[j]
            if w in NEGATION:
                mul *= -0.9
            elif w in DEGREE:
                mul *= DEGREE[w]
        total += base * mul
        hits += 1
    return total, hits


def to_label(s, hits, tau_hi=0.6, tau_lo=-0.4):
    if hits == 0:
        return "neu"
    if s >= tau_hi:
        return "pos"
    if s <= tau_lo:
        return "neg"
    return "neu"


def main():
    df = load_corpus()
    df = labelled(df)
    print(f"带弱标签样本：{len(df)}  豆瓣 {(df.platform=='douban').sum()}  猫眼 {(df.platform=='maoyan').sum()}")

    scores, hits = [], []
    for t in df["text"]:
        s, h = score_text(t)
        scores.append(s)
        hits.append(h)
    df["lex_score"] = scores
    df["lex_hits"] = hits
    df["lex_pred"] = [to_label(s, h) for s, h in zip(scores, hits)]

    out = {"model": "lexicon", "tau": [0.6, -0.4]}
    for name, sub in [("all", df), ("douban", df[df.platform == "douban"]), ("maoyan", df[df.platform == "maoyan"])]:
        m = metrics(sub["label"].tolist(), sub["lex_pred"].tolist())
        out[name] = m
        print(f"\n[{name}] n={m['n']} acc={m['accuracy']:.4f} macroF1={m['macro_f1']:.4f}")
        print("   per-class F1:", m["per_class_f1"])
        print("   预测分布:", {k: round(v, 3) for k, v in
                          sub["lex_pred"].value_counts(normalize=True).items()})

    # 词典预测与评分(弱标签)的一致性 —— RQ2 的原始素材
    for p in ["douban", "maoyan"]:
        sub = df[df.platform == p]
        pos_rate = (sub["lex_pred"] == "pos").mean()
        neg_rate = (sub["lex_pred"] == "neg").mean()
        out[f"{p}_lex_pos_rate"] = round(float(pos_rate), 4)
        out[f"{p}_lex_neg_rate"] = round(float(neg_rate), 4)
        print(f"\n{p}: 词典判正 {pos_rate:.1%} / 判负 {neg_rate:.1%} / 无命中 {(sub['lex_hits']==0).mean():.1%}")

    df[["review_id", "platform", "film", "label", "lex_score", "lex_hits", "lex_pred", "text"]].to_csv(
        os.path.join(ROOT, "results", "lexicon_predictions.csv"), index=False, encoding="utf-8-sig")
    p = save_json(out, "metrics_lexicon.json")
    print("\n已写", p)


if __name__ == "__main__":
    main()
