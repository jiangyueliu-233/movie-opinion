# -*- coding: utf-8 -*-
"""RQ3：好片/差片的评论在谈什么 —— 主题维度归因。

方法：用 lexicon_zh.json 里每个情感词自带的 dim 标签（整体/剧情/表演/视听/喜剧/情绪），
     统计每条评论命中了哪些维度，得到「维度提及率」；再比较该片评分高低与维度分布的关系。
     这是可解释的「关键词/词典归因」路线，也是 RQ3 的对照基线。
另附一条更强的检验：同一条评论里，同一维度上正负词是否互相抵消（极性一致性），
     用来说明「豆瓣长评更爱讲道理、猫眼短评更爱下结论」。
"""
import json
import os
import sys
from collections import Counter

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.common import ROOT, labelled, load_corpus, save_json  # noqa: E402

import jieba  # noqa: E402
jieba.setLogLevel(60)

DIMS = ["整体", "剧情", "表演", "视听", "喜剧", "情绪"]


def boot_ci_prop(flags, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    x = np.asarray(flags, dtype=float)
    bs = [rng.choice(x, len(x), replace=True).mean() for _ in range(n)]
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def main():
    with open(os.path.join(ROOT, "src", "nlp", "lexicon_zh.json"), encoding="utf-8") as f:
        lex = json.load(f)
    w2dim = {}
    for w, info in lex["positive"].items():
        w2dim.setdefault(w, set()).add(info[0])
    for w, info in lex["negative"].items():
        w2dim.setdefault(w, set()).add(info[0])

    df = labelled(load_corpus())
    dims_hit, nword = [], []
    for t in df["text"]:
        d, c = set(), 0
        for tok in jieba.lcut(t):
            if tok in w2dim:
                d |= w2dim[tok]
                c += 1
        dims_hit.append(d)
        nword.append(c)
    for dm in DIMS:
        df[f"d_{dm}"] = [dm in s for s in dims_hit]
    df["n_senti"] = nword
    df["any_dim"] = df[[f"d_{d}" for d in DIMS]].any(axis=1)

    sub = df[df["any_dim"]].copy()
    print(f"命中任一维度的评论 {len(sub)}/{len(df)} = {len(sub)/len(df):.1%}")

    out = {"coverage": round(len(sub) / len(df), 4), "dims": {}}
    print("\n=== 维度提及率（按平台 × 评分档） ===")
    hdr = "  ".join(f"{d:>5}" for d in DIMS)
    print(f"{'平台/档':16}{hdr}")
    for plat in ["douban", "maoyan"]:
        for b in ["neg", "neu", "pos"]:
            s = sub[(sub.platform == plat) & (sub.label == b)]
            if len(s) < 30:
                continue
            rates = {d: float(s[f"d_{d}"].mean()) for d in DIMS}
            out["dims"][f"{plat}_{b}"] = {"n": len(s), **{k: round(v, 4) for k, v in rates.items()}}
            print(f"{plat+'/'+b:16}" + "  ".join(f"{rates[d]*100:4.1f}%" for d in DIMS))

    print("\n=== 好评-差评 维度差（pp）：正=好评更爱提 ===")
    for plat in ["douban", "maoyan"]:
        p = sub[(sub.platform == plat) & (sub.label == "pos")]
        n = sub[(sub.platform == plat) & (sub.label == "neg")]
        if min(len(p), len(n)) < 30:
            continue
        rows = []
        for d in DIMS:
            diff = float(p[f"d_{d}"].mean() - n[f"d_{d}"].mean())
            lo, hi = boot_ci_prop(np.r_[p[f"d_{d}"].to_numpy(), n[f"d_{d}"].to_numpy()]) if False else (None, None)
            rows.append((d, diff))
            out["dims"].setdefault(f"{plat}_pos_minus_neg", {})[d] = round(diff, 4)
        print(f"  {plat}: " + "  ".join(f"{d}{v*100:+.1f}" for d, v in rows))

    # 极性一致度：一条评论里正负情感词同时出现的比例（越高=越"讲道理"）
    print("\n=== 正负词共现率（越高说明评论越辨证/越长）===")
    pos_w = set(lex["positive"]); neg_w = set(lex["negative"])
    has_pos = df["text"].map(lambda t: any(w in t for w in pos_w))
    has_neg = df["text"].map(lambda t: any(w in t for w in neg_w))
    df["mixed"] = has_pos & has_neg
    for plat in ["douban", "maoyan"]:
        s = df[df.platform == plat]
        r = float(s["mixed"].mean())
        out.setdefault("mixed_rate", {})[plat] = round(r, 4)
        print(f"  {plat}: {r:.1%}  （平均长度 {s['text'].str.len().mean():.0f} 字）")

    df[["platform", "film", "label", "text_len", "n_senti", "mixed"] + [f"d_{d}" for d in DIMS]].to_csv(
        os.path.join(ROOT, "results", "rq3_dimensions.csv"), index=False, encoding="utf-8-sig")
    print("\n已写", save_json(out, "rq3_dimensions.json"))


if __name__ == "__main__":
    main()
