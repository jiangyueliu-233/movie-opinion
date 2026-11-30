# -*- coding: utf-8 -*-
"""WP-05 标注结果分析：评分—文本一致性 + 人工真值下的平台差。

要点
- 抽样是「平台 × 评分桶(neg/neu/pos)」各 50 的分层抽样，**边际分布被人为拉平**，
  所以任何平台层面的比例估计都必须做后分层加权 w_b = N_b / n_b，否则算出来的
  「正面占比」是抽样设计的产物，不是平台的真实分布。
- kappa 用 3 类（neg/neu/pos）无权重 Cohen's kappa，另给二分类（pos vs 非pos）。
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT  # noqa: E402

LABELS = ["neg", "neu", "pos"]
SEED = 42


def kappa(a, b, cats):
    a = np.asarray(a)
    b = np.asarray(b)
    n = len(a)
    po = np.mean(a == b)
    pe = 0.0
    for c in cats:
        pe += np.mean(a == c) * np.mean(b == c)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan"), po, pe


def main():
    smp = pd.read_csv(os.path.join(ROOT, "annotation", "annotation_samples.csv"), encoding="utf-8-sig")
    lab = json.load(open(os.path.join(ROOT, "annotation", "labels.json"), encoding="utf-8"))
    smp["label"] = smp["anno_id"].map(lab)
    miss = smp["label"].isna().sum()
    print(f"样本 {len(smp)} 条，标注完成 {smp['label'].notna().sum()} 条，缺失 {miss} 条")
    smp = smp[smp["label"].notna()].copy()

    # ---------- 1. 一致性 ----------
    print("\n== 1. 评分桶 vs 人工文本标签 ==")
    ct = pd.crosstab(smp["bucket"], smp["label"]).reindex(index=LABELS, columns=LABELS, fill_value=0)
    print(ct.to_string())
    k3, po3, _ = kappa(smp["bucket"], smp["label"], LABELS)
    print(f"\n3 类 Cohen's kappa = {k3:.4f}   一致率 = {po3:.4f}  (n={len(smp)})")

    b2 = smp["bucket"].map(lambda x: "pos" if x == "pos" else "other")
    h2 = smp["label"].map(lambda x: "pos" if x == "pos" else "other")
    k2, po2, _ = kappa(b2, h2, ["other", "pos"])
    print(f"2 类(pos vs 非pos) kappa = {k2:.4f}   一致率 = {po2:.4f}")

    rows = []
    for plat in ["douban", "maoyan"]:
        s = smp[smp["platform"] == plat]
        kk, pp, _ = kappa(s["bucket"], s["label"], LABELS)
        kk2, pp2, _ = kappa(
            s["bucket"].map(lambda x: "pos" if x == "pos" else "other"),
            s["label"].map(lambda x: "pos" if x == "pos" else "other"),
            ["other", "pos"])
        rows.append({"platform": plat, "n": len(s), "kappa3": round(kk, 4), "agree3": round(pp, 4),
                     "kappa2": round(kk2, 4), "agree2": round(pp2, 4)})
    per_plat = pd.DataFrame(rows)
    print(per_plat.to_string(index=False))

    # ---------- 2. 后分层加权，还原平台真实边际 ----------
    print("\n== 2. 后分层加权还原平台情绪分布 ==")
    corpus = pd.read_csv(os.path.join(ROOT, "data_processed", "corpus.csv"), encoding="utf-8-sig")
    corpus["text"] = corpus["text"].fillna("").astype(str).str.strip()
    corpus = corpus[corpus["text"].str.len() >= 6].drop_duplicates(subset=["platform", "text"]).copy()
    corpus["bucket"] = corpus["star_norm10"].map(
        lambda x: None if pd.isna(x) else ("pos" if x >= 8 else ("neg" if x <= 4 else "neu")))
    corpus = corpus[corpus["bucket"].notna()]

    out = []
    for plat in ["douban", "maoyan"]:
        pop = corpus[corpus["platform"] == plat]
        s = smp[smp["platform"] == plat]
        w = {}
        for b in LABELS:
            Nb = int((pop["bucket"] == b).sum())
            nb = int((s["bucket"] == b).sum())
            w[b] = Nb / nb if nb else 0.0
        tot = sum(w[b] * (s["bucket"] == b).sum() for b in LABELS)
        dist = {}
        for L in LABELS:
            num = sum(w[b] * int(((s["bucket"] == b) & (s["label"] == L)).sum()) for b in LABELS)
            dist[L] = num / tot
        # 文本情绪得分 -1/0/+1 的加权均值
        sc = s["label"].map({"neg": -1.0, "neu": 0.0, "pos": 1.0})
        ww = s["bucket"].map(w).values
        tmean = float(np.sum(sc.values * ww) / ww.sum())
        rmean = float(pop["star_norm10"].mean())
        out.append({"platform": plat, "pop_n": len(pop),
                    "pop_pos": round((pop["bucket"] == "pos").mean(), 4),
                    "pop_neg": round((pop["bucket"] == "neg").mean(), 4),
                    "pop_rating_mean": round(rmean, 4),
                    "text_pos": round(dist["pos"], 4),
                    "text_neu": round(dist["neu"], 4),
                    "text_neg": round(dist["neg"], 4),
                    "text_score": round(tmean, 4)})
    tab = pd.DataFrame(out)
    tab["rating_pos_minus_text_pos_pp"] = ((tab["pop_pos"] - tab["text_pos"]) * 100).round(2)
    tab["rating_scaled01"] = (tab["pop_rating_mean"] / 10).round(4)
    tab["text_scaled01"] = ((tab["text_score"] + 1) / 2).round(4)
    print(tab.to_string(index=False))

    d, m = tab.iloc[0], tab.iloc[1]
    gap_rating = m["pop_rating_mean"] - d["pop_rating_mean"]
    gap_pos = m["text_pos"] - d["text_pos"]
    gap_neg = m["text_neg"] - d["text_neg"]
    gap_score = m["text_score"] - d["text_score"]
    gap_rating01 = m["rating_scaled01"] - d["rating_scaled01"]
    gap_text01 = m["text_scaled01"] - d["text_scaled01"]
    print(f"\n评分差（猫眼−豆瓣，10 分制）= {gap_rating:+.3f}")
    print(f"文本正面占比差 = {gap_pos*100:+.1f} pp；负面占比差 = {gap_neg*100:+.1f} pp")
    print(f"文本情绪得分差（−1..+1）= {gap_score:+.3f}")
    print(f"\n同一 [0,1] 刻度上的平台差：评分侧 {gap_rating01*100:+.1f} pp  vs  文本侧 {gap_text01*100:+.1f} pp")
    for _, r in tab.iterrows():
        print(f"  {r['platform']}: 评分正面占比 {r['pop_pos']*100:.1f}% / 文本正面占比 {r['text_pos']*100:.1f}% "
              f"→ 评分比文本宽容 {r['rating_pos_minus_text_pos_pp']:+.1f} pp")

    # ---------- 3. 自助法置信区间 ----------
    print("\n== 3. bootstrap 95% CI（按平台×桶分层重采样，2000 次）==")
    rng = np.random.default_rng(SEED)
    B = 2000
    g_pos, g_neg, g_sc = [], [], []
    strata = smp.groupby(["platform", "bucket"])
    for _ in range(B):
        parts = []
        for (plat, b), g in strata:
            parts.append(g.sample(n=len(g), replace=True, random_state=int(rng.integers(1 << 31))))
        bs = pd.concat(parts, ignore_index=True)
        vals = {}
        for plat in ["douban", "maoyan"]:
            s = bs[bs["platform"] == plat]
            pop = corpus[corpus["platform"] == plat]
            w = {bb: (pop["bucket"] == bb).sum() / max((s["bucket"] == bb).sum(), 1) for bb in LABELS}
            tot = sum(w[bb] * (s["bucket"] == bb).sum() for bb in LABELS)
            vals[plat] = {}
            for L in LABELS:
                vals[plat][L] = sum(
                    w[bb] * int(((s["bucket"] == bb) & (s["label"] == L)).sum()) for bb in LABELS) / tot
            sc = s["label"].map({"neg": -1.0, "neu": 0.0, "pos": 1.0}).values
            ww = s["bucket"].map(w).values
            vals[plat]["sc"] = float(np.sum(sc * ww) / ww.sum())
        g_pos.append(vals["maoyan"]["pos"] - vals["douban"]["pos"])
        g_neg.append(vals["maoyan"]["neg"] - vals["douban"]["neg"])
        g_sc.append(vals["maoyan"]["sc"] - vals["douban"]["sc"])

    def ci(x):
        x = np.array(x)
        return float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))

    ci_pos, ci_neg, ci_sc = ci(g_pos), ci(g_neg), ci(g_sc)
    print(f"正面占比差  {gap_pos*100:+.1f} pp   95%CI [{ci_pos[0]*100:+.1f}, {ci_pos[1]*100:+.1f}]")
    print(f"负面占比差  {gap_neg*100:+.1f} pp   95%CI [{ci_neg[0]*100:+.1f}, {ci_neg[1]*100:+.1f}]")
    print(f"情绪得分差  {gap_score:+.3f}     95%CI [{ci_sc[0]:+.3f}, {ci_sc[1]:+.3f}]")

    # kappa 的 bootstrap CI
    ks = []
    for _ in range(B):
        bs = smp.sample(n=len(smp), replace=True, random_state=int(rng.integers(1 << 31)))
        ks.append(kappa(bs["bucket"], bs["label"], LABELS)[0])
    ks = np.array(ks)
    print(f"\n3 类 kappa 95%CI [{np.percentile(ks,2.5):.4f}, {np.percentile(ks,97.5):.4f}]")

    res = {
        "n_labeled": int(len(smp)),
        "kappa3": round(k3, 4), "agree3": round(po3, 4),
        "kappa3_ci": [round(float(np.percentile(ks, 2.5)), 4), round(float(np.percentile(ks, 97.5)), 4)],
        "kappa2": round(k2, 4), "agree2": round(po2, 4),
        "per_platform": per_plat.round(4).to_dict("records"),
        "reweighted": tab.round(4).to_dict("records"),
        "gap_rating": round(float(gap_rating), 4),
        "gap_text_pos_pp": round(float(gap_pos * 100), 2),
        "gap_text_pos_pp_ci": [round(ci_pos[0] * 100, 2), round(ci_pos[1] * 100, 2)],
        "gap_text_neg_pp": round(float(gap_neg * 100), 2),
        "gap_text_neg_pp_ci": [round(ci_neg[0] * 100, 2), round(ci_neg[1] * 100, 2)],
        "gap_text_score": round(float(gap_score), 4),
        "gap_text_score_ci": [round(ci_sc[0], 4), round(ci_sc[1], 4)],
    }
    with open(os.path.join(ROOT, "results", "wp05_agreement.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    ct.to_csv(os.path.join(ROOT, "results", "wp05_confusion.csv"), encoding="utf-8-sig")
    tab.to_csv(os.path.join(ROOT, "results", "wp05_reweighted.csv"), index=False, encoding="utf-8-sig")
    print("\n→ results/wp05_agreement.json / wp05_confusion.csv / wp05_reweighted.csv")


if __name__ == "__main__":
    main()
