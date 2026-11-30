# -*- coding: utf-8 -*-
"""路 3：字符级 TextCNN（torch，从零训练，无预训练权重可用）。

结构：Embedding(词表, 128) → 并行 Conv1d(k=2/3/4/5, 各 96 通道) → ReLU → 全局最大池化
      → Dropout(0.5) → Linear → 3 类。类别加权交叉熵应对猫眼标签极端右偏。
切分与 TF-IDF 路完全一致（seed=42、按影片 5 折），保证三路可比。
用法：python textcnn.py --epochs 8        # 全 5 折
      python textcnn.py --fold 0          # 单折调试
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import torch
import torch.nn as nn

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.common import (LABELS, ROOT, build_char_vocab, encode, group_folds,  # noqa: E402
                        labelled, load_corpus, metrics, save_json)

MAX_LEN = 128


class TextCNN(nn.Module):
    def __init__(self, vocab_size, emb=128, n_filters=96, ks=(2, 3, 4, 5), n_class=3, drop=0.5):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, emb, padding_idx=0)
        self.convs = nn.ModuleList([nn.Conv1d(emb, n_filters, k, padding=k // 2) for k in ks])
        self.drop = nn.Dropout(drop)
        self.fc = nn.Linear(n_filters * len(ks), n_class)

    def forward(self, x):
        e = self.emb(x).transpose(1, 2)          # B×E×L
        feats = [torch.relu(c(e)).max(dim=2).values for c in self.convs]
        return self.fc(self.drop(torch.cat(feats, dim=1)))


def run_fold(df, y, folds, k, epochs, seed=0, quiet=False):
    torch.manual_seed(seed)
    np.random.seed(seed)
    tr_idx = np.where(folds != k)[0]
    te_idx = np.where(folds == k)[0]

    vocab = build_char_vocab(df["text"].iloc[tr_idx].tolist(), min_count=1, max_size=12000)
    Xtr = encode(df["text"].iloc[tr_idx].tolist(), vocab, MAX_LEN)
    Xte = encode(df["text"].iloc[te_idx].tolist(), vocab, MAX_LEN)

    xt = torch.from_numpy(Xtr)
    yt = torch.from_numpy(y[tr_idx].astype(np.int64))
    xv = torch.from_numpy(Xte)

    model = TextCNN(len(vocab))
    cnt = np.bincount(y[tr_idx], minlength=3).astype(np.float32)
    w = np.where(cnt > 0, len(tr_idx) / (3 * np.maximum(cnt, 1)), 0.0)
    crit = nn.CrossEntropyLoss(weight=torch.tensor(w))
    opt = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)

    n = len(tr_idx)
    bs = 64
    for ep in range(1, epochs + 1):
        model.train()
        perm = torch.randperm(n)
        tot = 0.0
        for i in range(0, n, bs):
            b = perm[i:i + bs]
            opt.zero_grad()
            loss = crit(model(xt[b]), yt[b])
            loss.backward()
            opt.step()
            tot += loss.item() * len(b)
        if not quiet:
            print(f"    ep{ep} loss={tot/n:.4f}", flush=True)

    model.eval()
    with torch.no_grad():
        pred = torch.cat([model(xv[i:i + 256]).argmax(dim=1) for i in range(0, len(xv), 256)]).numpy()
    return te_idx, pred, len(vocab)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--fold", type=int, default=-1)
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()
    torch.set_num_threads(args.threads)

    t0 = time.time()
    df = labelled(load_corpus())
    y = np.array([LABELS.index(l) for l in df["label"]])
    ystr = df["label"].tolist()
    folds = group_folds(df["film"].tolist(), k=5, seed=42)
    print(f"样本 {len(df)}，影片 {df['film'].nunique()} 部，epochs={args.epochs}")

    ks = range(5) if args.fold < 0 else [args.fold]
    all_pred = np.full(len(df), -1, dtype=np.int64)
    fold_report = []
    for k in ks:
        te_idx, pred, vs = run_fold(df, y, folds, k, args.epochs)
        all_pred[te_idx] = pred
        m = metrics([ystr[i] for i in te_idx], [LABELS[p] for p in pred])
        m["vocab"] = vs
        fold_report.append(m)
        print(f"  fold{k}: n_te={len(te_idx)} vocab={vs} acc={m['accuracy']:.4f} "
              f"macroF1={m['macro_f1']:.4f}  ({time.time()-t0:.0f}s)", flush=True)

    done = all_pred >= 0
    out = {"model": "textcnn_char", "epochs": args.epochs, "folds": fold_report}
    for name in ["all", "douban", "maoyan"]:
        mask = done & (np.ones(len(df), bool) if name == "all" else (df["platform"] == name).to_numpy())
        if not mask.any():
            continue
        m = metrics([ystr[i] for i in np.where(mask)[0]], [LABELS[p] for p in all_pred[mask]])
        out[name] = m
        print(f"\n[{name}] n={m['n']} acc={m['accuracy']:.4f} macroF1={m['macro_f1']:.4f}")
        print("   per-class F1:", m["per_class_f1"])
        print("   混淆矩阵(行=真值 neg/neu/pos):\n", np.array(m["confusion"]))

    accs = [f["accuracy"] for f in fold_report]
    f1s = [f["macro_f1"] for f in fold_report]
    out["cv"] = {"acc_mean": round(float(np.mean(accs)), 4), "acc_std": round(float(np.std(accs)), 4),
                 "f1_mean": round(float(np.mean(f1s)), 4), "f1_std": round(float(np.std(f1s)), 4)}
    print(f"\n5 折：acc {out['cv']['acc_mean']:.4f}±{out['cv']['acc_std']:.4f}  "
          f"macroF1 {out['cv']['f1_mean']:.4f}±{out['cv']['f1_std']:.4f}")

    df["pred"] = [LABELS[p] if p >= 0 else None for p in all_pred]
    df.to_csv(os.path.join(ROOT, "results", "textcnn_predictions.csv"), index=False, encoding="utf-8-sig")
    print("已写", save_json(out, "metrics_textcnn.json"), f"耗时 {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
