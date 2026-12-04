# -*- coding: utf-8 -*-
"""WP-06b：以 300 条人工标注为测试集，做**无泄漏**评估。

为什么需要这一步：
J 节的三路模型是在全量弱标签（评分折算而来）上做 5 折交叉验证，评估时用的"真值"
本身就是评分。而 WP-05 抽出的 300 条文本**已被包含在那批训练数据里**，直接在 300 条上
评估会泄漏。所以这里把这 300 条从训练集中整条剔除，再在它们身上评估。

于是得到两个不同的量，报告里必须分开写：
- J 节：模型 vs 评分（弱标签） → 回答"模型像不像评分"
- 本节：模型 vs 人工真值 → 回答"模型像不像人"
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.common import (LABELS, ROOT, build_char_vocab, encode, labelled,  # noqa: E402
                        load_corpus, metrics, save_json)
from nlp.baseline_tfidf_lr import Tfidf, predict as lr_predict, train_lr  # noqa: E402
from nlp.baseline_lexicon import score_text, to_label  # noqa: E402

SEED = 42
MAX_LEN = 128


def load_human():
    smp = pd.read_csv(os.path.join(ROOT, "annotation", "annotation_samples.csv"), encoding="utf-8-sig")
    lab = json.load(open(os.path.join(ROOT, "annotation", "labels.json"), encoding="utf-8"))
    smp["label"] = smp["anno_id"].map(lab)
    smp = smp[smp["label"].notna()].reset_index(drop=True)
    smp["text"] = smp["text"].astype(str).str.strip()
    return smp


def main():
    t0 = time.time()
    hum = load_human()
    print(f"人工真值 {len(hum)} 条：豆瓣 {(hum.platform=='douban').sum()} / 猫眼 {(hum.platform=='maoyan').sum()}")

    df = labelled(load_corpus())
    key = set(zip(hum["platform"], hum["text"]))
    is_hum = [(p, t) in key for p, t in zip(df["platform"], df["text"])]
    tr = df[[not x for x in is_hum]].reset_index(drop=True)
    print(f"训练池 {len(tr)} 条（已剔除与人工样本同文的所有行）；"
          f"被剔除 {sum(is_hum)} 条")

    ytr = np.array([LABELS.index(l) for l in tr["label"]])
    yhum = hum["label"].tolist()
    res = {"n_human": len(hum), "n_train": len(tr), "excluded": int(sum(is_hum))}

    # ---- 路1 词典（无训练过程，不受剔除影响）----
    preds = []
    for t in hum["text"]:
        s, h = score_text(t)
        preds.append(to_label(s, h))
    res["lexicon"] = {}
    for name in ["all", "douban", "maoyan"]:
        m = (hum["platform"] == name) if name != "all" else np.ones(len(hum), bool)
        mask = np.asarray(m)
        mm = metrics([yhum[i] for i in np.where(mask)[0]], [preds[i] for i in np.where(mask)[0]])
        res["lexicon"][name] = mm
        print(f"[词典 vs 人工/{name}] n={mm['n']} acc={mm['accuracy']:.4f} F1={mm['macro_f1']:.4f}")

    # ---- 路2 TF-IDF + LR ----
    vec = Tfidf().fit(tr["text"].tolist())
    ti, tp, td = vec.transform(tr["text"].tolist())
    W, b = train_lr(ti, tp, td, ytr, len(tr))
    vi, vp, vd = vec.transform(hum["text"].tolist())
    p_tfidf = [LABELS[i] for i in lr_predict(vi, vp, vd, W, b, len(hum))]
    res["tfidf_lr"] = {}
    for name in ["all", "douban", "maoyan"]:
        mask = np.ones(len(hum), bool) if name == "all" else (hum["platform"] == name).to_numpy()
        idx = np.where(mask)[0]
        mm = metrics([yhum[i] for i in idx], [p_tfidf[i] for i in idx])
        res["tfidf_lr"][name] = mm
        print(f"[TFIDF+LR vs 人工/{name}] n={mm['n']} acc={mm['accuracy']:.4f} F1={mm['macro_f1']:.4f}  "
              f"({time.time()-t0:.0f}s)")

    # ---- 路3 TextCNN ----
    import torch
    import torch.nn as nn
    from nlp.textcnn import TextCNN
    torch.set_num_threads(4)

    epochs = 15
    torch.manual_seed(SEED)
    vocab = build_char_vocab(tr["text"].tolist(), min_count=1, max_size=12000)
    Xtr = encode(tr["text"].tolist(), vocab, MAX_LEN)
    Xhum = encode(hum["text"].tolist(), vocab, MAX_LEN)
    xt, yt = torch.from_numpy(Xtr), torch.from_numpy(ytr.astype(np.int64))
    xh = torch.from_numpy(Xhum)

    model = TextCNN(len(vocab))
    cnt = np.bincount(ytr, minlength=3).astype(np.float32)
    w = np.where(cnt > 0, len(ytr) / (3 * np.maximum(cnt, 1)), 0.0)
    crit = nn.CrossEntropyLoss(weight=torch.tensor(w))
    opt = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)
    bs, n = 64, len(tr)
    for ep in range(1, epochs + 1):
        model.train()
        perm = torch.randperm(n)
        tot = 0.0
        for i in range(0, n, bs):
            bidx = perm[i:i + bs]
            opt.zero_grad()
            loss = crit(model(xt[bidx]), yt[bidx])
            loss.backward()
            opt.step()
            tot += loss.item() * len(bidx)
        if ep % 5 == 0 or ep == epochs:
            print(f"  textcnn ep{ep} loss={tot/n:.4f} ({time.time()-t0:.0f}s)", flush=True)

    model.eval()
    with torch.no_grad():
        p_cnn = [LABELS[i] for i in torch.cat(
            [model(xh[i:i + 256]).argmax(dim=1) for i in range(0, len(xh), 256)]).numpy()]
    res["textcnn"] = {"epochs": epochs}
    for name in ["all", "douban", "maoyan"]:
        mask = np.ones(len(hum), bool) if name == "all" else (hum["platform"] == name).to_numpy()
        idx = np.where(mask)[0]
        mm = metrics([yhum[i] for i in idx], [p_cnn[i] for i in idx])
        res["textcnn"][name] = mm
        print(f"[TextCNN vs 人工/{name}] n={mm['n']} acc={mm['accuracy']:.4f} F1={mm['macro_f1']:.4f}")

    # ---- 汇总表 ----
    rows = []
    for name, key_ in [("词典法", "lexicon"), ("TF-IDF+LR", "tfidf_lr"), ("TextCNN", "textcnn")]:
        r = {"model": name}
        for sp in ["all", "douban", "maoyan"]:
            r[f"{sp}_acc"] = res[key_][sp]["accuracy"]
            r[f"{sp}_f1"] = res[key_][sp]["macro_f1"]
        rows.append(r)
    tab = pd.DataFrame(rows)
    print("\n" + tab.to_string(index=False))
    tab.to_csv(os.path.join(ROOT, "results", "holdout_vs_human.csv"), index=False, encoding="utf-8-sig")

    # 预测分布（看模型是否把猫眼文字全判正）
    for key_, nm in [("lexicon", "词典"), ("tfidf_lr", "TFIDF"), ("textcnn", "TextCNN")]:
        ps = preds if key_ == "lexicon" else (p_tfidf if key_ == "tfidf_lr" else p_cnn)
        tab2 = pd.crosstab(hum["platform"], ps, normalize="index").round(4)
        res[f"{key_}_pred_dist"] = tab2.to_dict()
        print(f"\n{nm} 在 300 条上的判正率：")
        print(tab2.to_string())

    print(f"\n耗时 {time.time()-t0:.0f}s")
    print("已写", save_json(res, "wp06_holdout.json"))

    # 逐条预测落盘：供配对显著性检验（McNemar）与复核
    per = pd.DataFrame({"anno_id": hum["anno_id"], "platform": hum["platform"], "bucket": hum["bucket"],
                        "true": yhum, "lexicon": preds, "tfidf_lr": p_tfidf, "textcnn": p_cnn})
    per.to_csv(os.path.join(ROOT, "results", "holdout_per_item.csv"), index=False, encoding="utf-8-sig")
    print("已写 results/holdout_per_item.csv", len(per), "行")


if __name__ == "__main__":
    main()
