# -*- coding: utf-8 -*-
"""三路情感模型的公共部件：数据装载、弱标签、字符表、指标、切分。

约定
- 标签三档：pos / neu / neg，由评论级评分折算到 10 分制后切：
  pos: norm10 >= 8 ；neg: norm10 <= 4 ；neu: 其余
- 弱标签来自评分本身，只用于训练；**真值以人工标注为准**（WP-05）。
- 切分一律按「影片」分组（GroupKFold），避免同片评论跨训练/测试造成泄漏。
"""
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORPUS = os.path.join(ROOT, "data_processed", "corpus.csv")
RES = os.path.join(ROOT, "results")
LABELS = ["neg", "neu", "pos"]


def load_corpus(min_len=3):
    df = pd.read_csv(CORPUS, encoding="utf-8-sig")
    df["text"] = df["text"].fillna("").astype(str).str.strip()
    df = df[df["text"].str.len() >= min_len].copy()
    df["label"] = weak_label(df["star_norm10"])
    return df


def weak_label(norm10):
    out = []
    for v in norm10:
        if pd.isna(v):
            out.append(None)
        elif v >= 8:
            out.append("pos")
        elif v <= 4:
            out.append("neg")
        else:
            out.append("neu")
    return out


def labelled(df):
    return df[df["label"].notna()].reset_index(drop=True)


def group_folds(groups, k=5, seed=42):
    """按影片分组切 k 折，返回每行的折号。"""
    uniq = sorted(set(groups))
    rng = np.random.default_rng(seed)
    rng.shuffle(uniq)
    assign = {g: i % k for i, g in enumerate(uniq)}
    return np.array([assign[g] for g in groups])


def build_char_vocab(texts, min_count=2, max_size=6000):
    from collections import Counter
    c = Counter()
    for t in texts:
        c.update(t)
    items = [w for w, n in c.most_common() if n >= min_count][:max_size]
    vocab = {"<pad>": 0, "<unk>": 1}
    for w in items:
        vocab[w] = len(vocab)
    return vocab


def encode(texts, vocab, max_len=120):
    X = np.zeros((len(texts), max_len), dtype=np.int64)
    for i, t in enumerate(texts):
        ids = [vocab.get(ch, 1) for ch in t[:max_len]]
        X[i, :len(ids)] = ids
    return X


def metrics(y_true, y_pred, labels=None):
    labels = labels or LABELS
    idx = {l: i for i, l in enumerate(labels)}
    cm = np.zeros((len(labels), len(labels)), dtype=int)
    for t, p in zip(y_true, y_pred):
        if t in idx and p in idx:
            cm[idx[t], idx[p]] += 1
    acc = float(np.trace(cm) / max(cm.sum(), 1))
    f1s, precs, recs = [], [], []
    for i in range(len(labels)):
        tp = cm[i, i]
        fp = cm[:, i].sum() - tp
        fn = cm[i, :].sum() - tp
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        precs.append(p)
        recs.append(r)
        f1s.append(f1)
    return {
        "accuracy": round(acc, 4),
        "macro_f1": round(float(np.mean(f1s)), 4),
        "per_class_f1": {l: round(f, 4) for l, f in zip(labels, f1s)},
        "per_class_precision": {l: round(f, 4) for l, f in zip(labels, precs)},
        "per_class_recall": {l: round(f, 4) for l, f in zip(labels, recs)},
        "confusion": cm.tolist(),
        "n": int(cm.sum()),
    }


def save_json(obj, name):
    os.makedirs(RES, exist_ok=True)
    p = os.path.join(RES, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    return p
