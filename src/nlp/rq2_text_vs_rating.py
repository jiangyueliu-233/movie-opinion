# -*- coding: utf-8 -*-
"""RQ2 核心分析：把「评分的平台差」和「文本情感的平台差」放到同一把尺子上。

三件事
1. 分布对照：两平台「评分三档占比」与「模型判定的文本三档占比」并排，看两个差是否同量级。
2. 一致性：模型判定 vs 评分弱标签，分平台算一致率 —— 一致率越低说明该平台「写的」和「打的」
   越不是一回事（这叫评分—文本解耦强度）。
3. 影片级：每部片每平台的文本正面率与评分均值，做相关；并给出「打分溢价」= 评分 - 文本折算分。

说明：文本折算分按固定锚点 负面2.0 / 中性6.0 / 正面9.5（10 分制桶心）计算，
      不依赖评分，因此与评分之差可以解释为「打分偏离文字的程度」。
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.common import LABELS, ROOT, save_json  # noqa: E402

ANCHOR = {"neg": 2.0, "neu": 6.0, "pos": 9.5}
BOOT = 2000


def boot_ci(x, stat=np.mean, n=BOOT, seed=0):
    rng = np.random.default_rng(seed)
    x = np.asarray(x, dtype=float)
    bs = [stat(rng.choice(x, len(x), replace=True)) for _ in range(n)]
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", default="results/textcnn_predictions.csv")
    ap.add_argument("--tag", default="textcnn")
    args = ap.parse_args()

    p = os.path.join(ROOT, args.pred)
    df = pd.read_csv(p, encoding="utf-8-sig")
    df = df[df["pred"].notna() & df["label"].notna()].copy()
    print(f"载入 {p}：{len(df)} 条（豆瓣 {(df.platform=='douban').sum()} / 猫眼 {(df.platform=='maoyan').sum()}）")

    out = {"model": args.tag, "anchors": ANCHOR}
    print("\n=== 1. 分布对照（%） ===")
    print(f"{'':10}{'评分neg':>9}{'评分neu':>9}{'评分pos':>9} | {'文本neg':>9}{'文本neu':>9}{'文本pos':>9}")
    dist = {}
    for plat in ["douban", "maoyan"]:
        s = df[df.platform == plat]
        r = {k: float((s["label"] == k).mean()) for k in LABELS}
        t = {k: float((s["pred"] == k).mean()) for k in LABELS}
        dist[plat] = {"rating": r, "text": t}
        print(f"{plat:10}{r['neg']*100:9.1f}{r['neu']*100:9.1f}{r['pos']*100:9.1f} | "
              f"{t['neg']*100:9.1f}{t['neu']*100:9.1f}{t['pos']*100:9.1f}")
    out["dist"] = dist
    gap_r = dist["maoyan"]["rating"]["pos"] - dist["douban"]["rating"]["pos"]
    gap_t = dist["maoyan"]["text"]["pos"] - dist["douban"]["text"]["pos"]
    out["pos_rate_gap"] = {"rating": round(gap_r, 4), "text": round(gap_t, 4),
                           "ratio": round(gap_t / gap_r, 3) if gap_r else None}
    print(f"\n正面率平台差：评分 {gap_r*100:+.1f}pp ／ 文本 {gap_t*100:+.1f}pp  "
          f"→ 文本差是评分差的 {gap_t/gap_r*100:.0f}%")

    print("\n=== 2. 评分—文本一致率 ===")
    agree = {}
    for plat in ["douban", "maoyan"]:
        s = df[df.platform == plat]
        a = (s["label"] == s["pred"]).mean()
        agree[plat] = round(float(a), 4)
        print(f"  {plat:8} 一致率 {a:.1%}（n={len(s)}）")
    out["agreement"] = agree
    print(f"  → 猫眼比豆瓣高 {(agree['maoyan']-agree['douban'])*100:+.1f}pp")

    print("\n=== 3. 影片级：文本 vs 评分 ===")
    df["text_score"] = df["pred"].map(ANCHOR)
    rows = []
    for (plat, film), s in df.groupby(["platform", "film"]):
        rows.append({
            "platform": plat, "film": film, "n": len(s),
            "rating_mean": float(s["star_norm10"].mean()),
            "text_pos_rate": float((s["pred"] == "pos").mean()),
            "text_neg_rate": float((s["pred"] == "neg").mean()),
            "text_score": float(s["text_score"].mean()),
        })
    film = pd.DataFrame(rows)
    film["premium"] = film["rating_mean"] - film["text_score"]

    piv = film.pivot(index="film", columns="platform", values=["rating_mean", "text_score", "premium"])
    piv.columns = [f"{a}_{b}" for a, b in piv.columns]
    piv = piv.dropna()
    piv["gap_rating"] = piv["rating_mean_maoyan"] - piv["rating_mean_douban"]
    piv["gap_text"] = piv["text_score_maoyan"] - piv["text_score_douban"]
    piv = piv.round(3)
    piv.to_csv(os.path.join(ROOT, "results", f"rq2_film_{args.tag}.csv"), encoding="utf-8-sig")

    print(f"  影片数 {len(piv)}")
    print(f"  评分均差(猫眼-豆瓣) {piv['gap_rating'].mean():+.3f}，95%CI {tuple(round(v,3) for v in boot_ci(piv['gap_rating']))}")
    print(f"  文本均差(猫眼-豆瓣) {piv['gap_text'].mean():+.3f}，95%CI {tuple(round(v,3) for v in boot_ci(piv['gap_text']))}")
    print(f"  打分溢价：豆瓣 {piv['premium_douban'].mean():+.3f} ／ 猫眼 {piv['premium_maoyan'].mean():+.3f}")
    out["film_gap_rating"] = {"mean": round(float(piv["gap_rating"].mean()), 3),
                              "ci": [round(v, 3) for v in boot_ci(piv["gap_rating"])]}
    out["film_gap_text"] = {"mean": round(float(piv["gap_text"].mean()), 3),
                            "ci": [round(v, 3) for v in boot_ci(piv["gap_text"])]}
    out["premium"] = {"douban": round(float(piv["premium_douban"].mean()), 3),
                      "maoyan": round(float(piv["premium_maoyan"].mean()), 3)}

    for plat in ["douban", "maoyan"]:
        r = np.corrcoef(piv[f"rating_mean_{plat}"], piv[f"text_score_{plat}"])[0, 1]
        out[f"corr_rating_text_{plat}"] = round(float(r), 4)
        print(f"  {plat}: 评分 vs 文本分 相关 r = {r:+.3f}")

    print("\n  逐片（前 8 行）：")
    print(piv[["rating_mean_douban", "rating_mean_maoyan", "gap_rating",
               "text_score_douban", "text_score_maoyan", "gap_text"]].head(8).to_string())

    print("已写", save_json(out, f"rq2_text_vs_rating_{args.tag}.json"))


if __name__ == "__main__":
    main()
