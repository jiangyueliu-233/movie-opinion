# -*- coding: utf-8 -*-
"""RQ2 的严格版本：交叉平台迁移。

问题：如果用来读文字的模型本身也是在两平台评分上训练的，它必然把评分分布学进去，
      「文本正面率」就会贴着「评分正面率」走 —— 这样得到的结论是循环论证。

做法：模型只在一个平台的评分上训练，然后**原样**去读另一个平台的文字。
- 在源平台内部做按影片 5 折，得到「同平台」表现；
- 在目标平台上直接推理，得到「跨平台零样本」表现与预测分布。
若「猫眼评分 86.7% 正面」而「豆瓣训练的模型只读出 X% 正面」，X 才是文字本身的态度，
两数之差就是打分行为带来的溢价。

用法：python rq2_cross_platform.py [--npz 输出的文件名]
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.baseline_tfidf_lr import Tfidf, predict, softmax, train_lr, csr_dense_mul  # noqa: E402
from nlp.common import LABELS, ROOT, group_folds, labelled, load_corpus, metrics, save_json  # noqa: E402

PRETTY = {"douban": "豆瓣", "maoyan": "猫眼"}


def fit_predict(src_df, tgt_df, seed=0):
    """在 src 上训练（不切分，用全部 src），在 tgt 上推理并给出概率。"""
    vec = Tfidf().fit(src_df["text"].tolist())
    si, sp, sd = vec.transform(src_df["text"].tolist())
    y = np.array([LABELS.index(l) for l in src_df["label"]])
    W, b = train_lr(si, sp, sd, y, len(src_df), seed=seed)
    ti, tp, td = vec.transform(tgt_df["text"].tolist())
    prob = softmax(csr_dense_mul(ti, tp, td, W, len(tgt_df)) + b)
    return prob


def cv_score(df, k=5):
    """源平台内部按影片 5 折，返回折内 macro-F1/acc 与全量 OOF 预测。"""
    y = np.array([LABELS.index(l) for l in df["label"]])
    ystr = df["label"].tolist()
    folds = group_folds(df["film"].tolist(), k=k, seed=42)
    oof = np.full(len(df), -1, dtype=np.int64)
    rep = []
    for f in range(k):
        tr = np.where(folds != f)[0]
        te = np.where(folds == f)[0]
        vec = Tfidf().fit(df["text"].iloc[tr].tolist())
        si, sp, sd = vec.transform(df["text"].iloc[tr].tolist())
        ti, tp, td = vec.transform(df["text"].iloc[te].tolist())
        W, b = train_lr(si, sp, sd, y[tr], len(tr))
        oof[te] = predict(ti, tp, td, W, b, len(te))
        rep.append(metrics([ystr[i] for i in te], [LABELS[p] for p in oof[te]]))
    return rep, [LABELS[p] for p in oof]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="tfidf")
    args = ap.parse_args()

    df = labelled(load_corpus())
    db = df[df.platform == "douban"].reset_index(drop=True)
    my = df[df.platform == "maoyan"].reset_index(drop=True)
    out = {"model": f"cross_platform_{args.tag}"}

    print("=== 源平台内部 5 折（同一平台训练+测试）===")
    for name, sub in [("douban", db), ("maoyan", my)]:
        rep, _ = cv_score(sub)
        f1 = np.mean([r["macro_f1"] for r in rep])
        ac = np.mean([r["accuracy"] for r in rep])
        out[f"{name}_internal"] = {"macro_f1": round(float(f1), 4), "acc": round(float(ac), 4)}
        print(f"  {PRETTY[name]}：acc {ac:.4f}  macroF1 {f1:.4f}")

    print("\n=== 交叉平台迁移 ===")
    for src, tgt in [("douban", "maoyan"), ("maoyan", "douban")]:
        s_df, t_df = (db, my) if src == "douban" else (my, db)
        prob = fit_predict(s_df, t_df)
        pred = [LABELS[i] for i in prob.argmax(1)]
        m = metrics(t_df["label"].tolist(), pred)
        dist = {k: float(np.mean([p == k for p in pred])) for k in LABELS}
        true_dist = {k: float((t_df["label"] == k).mean()) for k in LABELS}
        key = f"{src}2{tgt}"
        out[key] = {"acc": m["accuracy"], "macro_f1": m["macro_f1"],
                    "pred_dist": {k: round(v, 4) for k, v in dist.items()},
                    "true_dist": {k: round(v, 4) for k, v in true_dist.items()}}
        print(f"  {PRETTY[src]}训练 → {PRETTY[tgt]}测试：acc {m['accuracy']:.4f}  macroF1 {m['macro_f1']:.4f}")
        print(f"     预测分布 {({k: round(v*100,1) for k,v in dist.items()})}  "
              f"真实评分分布 {({k: round(v*100,1) for k,v in true_dist.items()})}")
        np.save(os.path.join(ROOT, "results", f"probe_{key}.npy"), prob)

        if tgt == "maoyan" and src == "douban":
            gap_pred = dist["pos"] - true_dist["pos"]
            print(f"     → 豆瓣模型读猫眼文字，正面率比猫眼实际评分低 {abs(gap_pred)*100:.1f}pp"
                  f"（文字 {dist['pos']*100:.1f}% vs 评分 {true_dist['pos']*100:.1f}%）")

    print("已写", save_json(out, f"rq2_cross_platform_{args.tag}.json"))


if __name__ == "__main__":
    main()
