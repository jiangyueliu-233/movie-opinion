# -*- coding: utf-8 -*-
"""路 2：字符 n-gram TF-IDF + 多项逻辑回归（纯 numpy 实现，环境无 sklearn）。

稀疏矩阵用 CSR（indices/indptr/data）自持；前向 np.add.reduceat、反向 np.bincount，
避免 Python 层逐样本循环。
严格性：**词典与 IDF 只在训练折上拟合**，测试折只用 transform，避免词汇泄漏。
切分：按影片分组 5 折，报跨折均值 ± 标准差，并分平台报告。
"""
import os
import sys
import time
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.common import LABELS, ROOT, group_folds, labelled, load_corpus, metrics, save_json  # noqa: E402


def char_ngrams(text, nmin=1, nmax=2):
    out = []
    L = len(text)
    for n in range(nmin, nmax + 1):
        for i in range(L - n + 1):
            out.append(text[i:i + n])
    return out


class Tfidf:
    """字符 1-2gram TF-IDF，fit / transform 分离。"""

    def __init__(self, min_df=3, max_features=20000):
        self.min_df = min_df
        self.max_features = max_features

    def fit(self, texts):
        docs = [char_ngrams(t) for t in texts]
        dfc = Counter()
        for d in docs:
            dfc.update(set(d))
        kept = [w for w, c in dfc.most_common() if c >= self.min_df][: self.max_features]
        self.vocab = {w: i for i, w in enumerate(kept)}
        n = len(docs)
        self.idf = np.zeros(len(self.vocab), dtype=np.float32)
        for w, i in self.vocab.items():
            self.idf[i] = np.log((1 + n) / (1 + dfc[w])) + 1.0
        return self

    def transform(self, texts):
        n = len(texts)
        indptr = np.zeros(n + 1, dtype=np.int64)
        idx, val = [], []
        for r, t in enumerate(texts):
            tf = Counter(self.vocab[g] for g in char_ngrams(t) if g in self.vocab)
            for j, c in tf.items():
                idx.append(j)
                val.append((1.0 + np.log(c)) * self.idf[j])
            indptr[r + 1] = len(idx)
        indices = np.array(idx, dtype=np.int32)
        data = np.array(val, dtype=np.float32)
        row = np.repeat(np.arange(n), np.diff(indptr))
        norm = np.sqrt(np.bincount(row, weights=data ** 2, minlength=n)).astype(np.float32)
        norm[norm == 0] = 1.0
        return indices, indptr, data / norm[row]


def csr_dense_mul(indices, indptr, data, W, n):
    contrib = data[:, None] * W[indices]
    out = np.add.reduceat(contrib, indptr[:-1], axis=0)
    empty = np.diff(indptr) == 0
    if empty.any():
        out[empty] = 0.0
    return out


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def train_lr(indices, indptr, data, y, n, C=3, l2=1e-3, lr=0.05, iters=200, class_weight=True, seed=0):
    F = int(indices.max()) + 1 if len(indices) else 1
    rng = np.random.default_rng(seed)
    W = rng.normal(0, 0.01, (F, C)).astype(np.float32)
    b = np.zeros(C, dtype=np.float32)
    Y = np.zeros((n, C), dtype=np.float32)
    Y[np.arange(n), y] = 1.0
    if class_weight:
        cnt = np.bincount(y, minlength=C).astype(np.float32)
        w = np.where(cnt > 0, n / (C * np.maximum(cnt, 1)), 0.0)
        Y = Y * w[y][:, None]
        Y /= Y.sum(axis=1, keepdims=True)
    row = np.repeat(np.arange(n), np.diff(indptr))
    mW = np.zeros_like(W); vW = np.zeros_like(W)
    mb = np.zeros_like(b); vb = np.zeros_like(b)
    for it in range(1, iters + 1):
        P = softmax(csr_dense_mul(indices, indptr, data, W, n) + b)
        G = (P - Y).astype(np.float32) / n
        gW = np.empty_like(W)
        for c in range(C):
            gW[:, c] = np.bincount(indices, weights=G[row, c], minlength=F)
        gW += l2 * W
        gb = G.sum(axis=0)
        mW = 0.9 * mW + 0.1 * gW; vW = 0.999 * vW + 0.001 * gW ** 2
        mb = 0.9 * mb + 0.1 * gb; vb = 0.999 * vb + 0.001 * gb ** 2
        W -= lr * (mW / (1 - 0.9 ** it)) / (np.sqrt(vW / (1 - 0.999 ** it)) + 1e-8)
        b -= lr * (mb / (1 - 0.9 ** it)) / (np.sqrt(vb / (1 - 0.999 ** it)) + 1e-8)
    return W, b


def predict(indices, indptr, data, W, b, n):
    return softmax(csr_dense_mul(indices, indptr, data, W, n) + b).argmax(axis=1)


def main():
    t0 = time.time()
    df = labelled(load_corpus())
    y = np.array([LABELS.index(l) for l in df["label"]])
    ystr = df["label"].tolist()
    folds = group_folds(df["film"].tolist(), k=5, seed=42)
    print(f"样本 {len(df)}，影片 {df['film'].nunique()} 部")

    all_pred = np.zeros(len(df), dtype=np.int64)
    fold_report = []
    for k in range(5):
        tr_idx = np.where(folds != k)[0]
        te_idx = np.where(folds == k)[0]
        vec = Tfidf().fit(df["text"].iloc[tr_idx].tolist())      # 只在训练折拟合
        ti, tp, td = vec.transform(df["text"].iloc[tr_idx].tolist())
        vi, vp, vd = vec.transform(df["text"].iloc[te_idx].tolist())
        W, b = train_lr(ti, tp, td, y[tr_idx], len(tr_idx))
        pred = predict(vi, vp, vd, W, b, len(te_idx))
        all_pred[te_idx] = pred
        m = metrics([ystr[i] for i in te_idx], [LABELS[p] for p in pred])
        fold_report.append(m)
        print(f"  fold{k}: n_tr={len(tr_idx)} n_te={len(te_idx)} acc={m['accuracy']:.4f} "
              f"macroF1={m['macro_f1']:.4f}  ({time.time()-t0:.0f}s)")

    out = {"model": "tfidf_char12_lr", "folds": fold_report}
    for name in ["all", "douban", "maoyan"]:
        mask = np.ones(len(df), dtype=bool) if name == "all" else (df["platform"] == name).to_numpy()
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

    df["pred"] = [LABELS[i] for i in all_pred]
    df.to_csv(os.path.join(ROOT, "results", "tfidf_lr_predictions.csv"), index=False, encoding="utf-8-sig")
    print("已写", save_json(out, "metrics_tfidf_lr.json"), f"耗时 {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
