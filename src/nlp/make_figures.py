# -*- coding: utf-8 -*-
"""生成报告用的 4 张图（正文配额 4 图 3 表）。

fig1 三路模型对比：分平台 macro-F1 与准确率
fig2 影片级散点：豆瓣 vs 猫眼评分，标出偏离最大的两部（案例）
fig3 分布对照：评分三档 vs 文本三档
fig4 混淆矩阵：TextCNN 在两平台上的错误结构
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.common import ROOT  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

FIG = os.path.join(ROOT, "figures")
os.makedirs(FIG, exist_ok=True)

for cand in ["msyh.ttc", "msyhbd.ttc", "simhei.ttf", "simsun.ttc"]:
    p = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", cand)
    if os.path.exists(p):
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.sans-serif"] = [font_manager.FontProperties(fname=p).get_name()]
        break
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 160

C_DB, C_MY = "#2f6db5", "#e08b2f"


def load(name):
    p = os.path.join(ROOT, "results", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def fig1():
    models = [("词典法", "metrics_lexicon.json"), ("TF-IDF+LR", "metrics_tfidf_lr.json"),
              ("TextCNN", "metrics_textcnn.json")]
    rows = []
    for label, fn in models:
        m = load(fn)
        if not m:
            continue
        for plat, nm in [("douban", "豆瓣"), ("maoyan", "猫眼")]:
            if plat in m:
                rows.append({"model": label, "platform": nm,
                             "macro_f1": m[plat]["macro_f1"], "acc": m[plat]["accuracy"]})
    if not rows:
        return
    d = pd.DataFrame(rows)
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    for ax, metric, title in [(axes[0], "macro_f1", "Macro-F1"), (axes[1], "acc", "准确率")]:
        piv = d.pivot(index="model", columns="platform", values=metric)
        piv = piv.reindex([x[0] for x in models if x[0] in piv.index])
        x = np.arange(len(piv))
        w = 0.36
        ax.bar(x - w / 2, piv["豆瓣"], w, label="豆瓣", color=C_DB)
        ax.bar(x + w / 2, piv["猫眼"], w, label="猫眼", color=C_MY)
        for i, (a, b) in enumerate(zip(piv["豆瓣"], piv["猫眼"])):
            ax.text(i - w / 2, a + .012, f"{a:.3f}", ha="center", fontsize=7.5)
            ax.text(i + w / 2, b + .012, f"{b:.3f}", ha="center", fontsize=7.5)
        ax.set_xticks(x); ax.set_xticklabels(piv.index, fontsize=9)
        ax.set_title(title, fontsize=10); ax.set_ylim(0, 1.02)
        ax.grid(axis="y", alpha=.25, ls=":")
    axes[0].legend(fontsize=8, frameon=False)
    fig.suptitle("三路情感模型的分平台表现（按影片 5 折交叉验证）", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig1_models.png"), bbox_inches="tight")
    plt.close(fig)
    print("fig1 ok")


def fig2():
    p = os.path.join(ROOT, "results", "film_scores.csv")
    d = pd.read_csv(p, encoding="utf-8-sig")
    ren = {"douban_rate": "douban", "maoyan_rate": "maoyan"}
    d = d.rename(columns={k: v for k, v in ren.items() if k in d.columns})
    if not {"film", "douban", "maoyan"}.issubset(d.columns):
        print("fig2 skipped: film_scores.csv 缺列", list(d.columns)); return
    d = d.dropna(subset=["douban", "maoyan"]).copy()
    d["gap"] = d["maoyan"] - d["douban"]
    fig, ax = plt.subplots(figsize=(6.3, 3.5))
    ax.scatter(d["douban"], d["maoyan"], s=46, c=d["gap"], cmap="YlOrRd",
               edgecolor="#444", linewidth=.6, zorder=3, vmin=0, vmax=d["gap"].max())
    lo, hi = 2, 10
    ax.plot([lo, hi], [lo, hi], ls="--", c="#999", lw=1, label="两平台评分相同 (y=x)")
    k, b = np.polyfit(d["douban"], d["maoyan"], 1)
    xs = np.linspace(d["douban"].min(), d["douban"].max(), 50)
    ax.plot(xs, k * xs + b, c=C_MY, lw=1.6, label=f"拟合 y={k:.2f}x+{b:.2f}")
    tops = d.nlargest(2, "gap").reset_index(drop=True)
    slots = [(0.44, 0.34), (0.44, 0.19)]
    for i, r in tops.iterrows():
        ax.annotate(f"{r['film']}：豆瓣 {r['douban']:.1f} → 猫眼 {r['maoyan']:.1f}（+{r['gap']:.1f}）",
                    xy=(r["douban"], r["maoyan"]), xytext=slots[i % 2],
                    textcoords="axes fraction", fontsize=8.5, ha="left", va="center",
                    bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#bbb", lw=.6, alpha=.95),
                    arrowprops=dict(arrowstyle="-|>", color="#999", lw=.8,
                                    shrinkA=2, shrinkB=5,
                                    connectionstyle="arc3,rad=0.15"))
    ax.text(0.03, 0.97, f"作品级评分平均差 +{d['gap'].mean():.2f} 分\nPearson r = {np.corrcoef(d['douban'], d['maoyan'])[0,1]:.3f}",
            transform=ax.transAxes, fontsize=9.5, va="top",
            bbox=dict(boxstyle="round,pad=0.35", fc="#fff8e6", ec="#e0c98a", lw=.6))
    ax.set_xlabel("豆瓣评分（10 分制）", fontsize=11)
    ax.set_ylabel("猫眼购票评分", fontsize=11)
    ax.set_title(f"同片跨平台评分（n={len(d)} 部）", fontsize=12)
    ax.grid(alpha=.25, ls=":"); ax.tick_params(labelsize=10); ax.legend(fontsize=8.5, frameon=True, framealpha=.9, edgecolor="#ddd", loc="lower left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig2_scatter.png"), bbox_inches="tight")
    plt.close(fig)
    print("fig2 ok")


def fig3():
    """图2：评分三档 vs 人工标注校准后的文本三档（后分层加权还原）。

    数据源 results/wp05_reweighted.csv —— 与图题、正文 5.2 节的数字必须同源，
    不能用模型预测的分布（那是未校准的，会与正文对不上）。
    """
    p = os.path.join(ROOT, "results", "wp05_reweighted.csv")
    if not os.path.exists(p):
        print("fig3 skipped: 缺 wp05_reweighted.csv"); return
    d = pd.read_csv(p).set_index("platform")
    labs = ["neg", "neu", "pos"]; names = ["负面", "中性", "正面"]
    cols = ["#c0504d", "#bfbfbf", "#4f81bd"]
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.3), sharey=True)
    for ax, plat, ttl in [(axes[0], "douban", "豆瓣"), (axes[1], "maoyan", "猫眼")]:
        r = d.loc[plat]
        series = [("评分", [r.pop_neg, 1 - r.pop_pos - r.pop_neg, r.pop_pos]),
                  ("人工文本", [r.text_neg, r.text_neu, r.text_pos])]
        for j, (nm, vals) in enumerate(series):
            vals = [v * 100 for v in vals]
            bottom = 0
            for v, c, lab in zip(vals, cols, names):
                ax.barh(j, v, left=bottom, color=c, edgecolor="white", height=.55,
                        label=lab if j == 0 else None)
                if v > 6:
                    ax.text(bottom + v / 2, j, f"{v:.0f}%", ha="center", va="center",
                            fontsize=8, color="white" if lab != "中性" else "#333")
                bottom += v
        ax.set_yticks([0, 1]); ax.set_yticklabels(["评分", "文本"], fontsize=9)
        ax.set_xlim(0, 100); ax.set_title(f"{ttl}（N={int(r.pop_n)}）", fontsize=9.5)
        ax.set_xlabel("占比 (%)", fontsize=9); ax.grid(axis="x", alpha=.25, ls=":")
    axes[0].legend(fontsize=7.5, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(1.05, 1.16))
    fig.suptitle("评分与人工标注文本的态度分布：两个平台分别对照", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig3_dist.png"), bbox_inches="tight")
    plt.close(fig)
    print("fig3 ok")


def fig4():
    m = load("metrics_textcnn.json")
    if not m:
        print("fig4 skipped"); return
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.4))
    for ax, plat, ttl in [(axes[0], "douban", "豆瓣"), (axes[1], "maoyan", "猫眼")]:
        cm = np.array(m[plat]["confusion"], dtype=float)
        cmn = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1)
        im = ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
        for i in range(3):
            for j in range(3):
                ax.text(j, i, f"{cm[i,j]:.0f}\n{cmn[i,j]*100:.0f}%", ha="center", va="center",
                        fontsize=7.5, color="white" if cmn[i, j] > .55 else "#222")
        ax.set_xticks(range(3)); ax.set_xticklabels(["负", "中", "正"], fontsize=9)
        ax.set_yticks(range(3)); ax.set_yticklabels(["负", "中", "正"], fontsize=9)
        ax.set_xlabel("模型判定", fontsize=9); ax.set_ylabel("评分给出的标签", fontsize=9)
        ax.set_title(f"{ttl}（Macro-F1 {m[plat]['macro_f1']:.3f}）", fontsize=9.5)
    fig.suptitle("TextCNN 的混淆矩阵：行归一化后标注百分比", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig4_confusion.png"), bbox_inches="tight")
    plt.close(fig)
    print("fig4 ok")


def fig5():
    """图5 (a) 评分桶 × 人工标签 混淆热力图；(b) 三模型在人工真值上的准确率。"""
    cm_p = os.path.join(ROOT, "results", "wp05_confusion.csv")
    hold = load("wp06_holdout.json")
    if not os.path.exists(cm_p) or not hold:
        print("fig5 skipped"); return
    ct = pd.read_csv(cm_p, index_col=0).reindex(index=["neg", "neu", "pos"],
                                                columns=["neg", "neu", "pos"], fill_value=0)
    cm = ct.to_numpy(dtype=float)
    cmn = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1)

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.7), gridspec_kw={"width_ratios": [1, 1.15]})
    ax = axes[0]
    ax.imshow(cmn, cmap="Oranges", vmin=0, vmax=1)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{cm[i,j]:.0f}\n{cmn[i,j]*100:.0f}%", ha="center", va="center",
                    fontsize=8, color="white" if cmn[i, j] > .55 else "#222")
    ax.set_xticks(range(3)); ax.set_xticklabels(["负面", "中性", "正面"], fontsize=9)
    ax.set_yticks(range(3)); ax.set_yticklabels(["负面\n(≤4分)", "中性\n(4–8分)", "正面\n(≥8分)"], fontsize=8.5)
    ax.set_xlabel("人工判定的文本态度", fontsize=9); ax.set_ylabel("用户自己打的星级", fontsize=9)
    ax.set_title("(a) 评分与文本的一致性（n=300，κ=0.415）", fontsize=9.5)

    ax = axes[1]
    models = [("词典法", "lexicon"), ("TF-IDF+LR", "tfidf_lr"), ("TextCNN", "textcnn")]
    x = np.arange(len(models)); w = 0.26
    for k, (sp, nm, col) in enumerate([("all", "全体", "#555555"), ("douban", "豆瓣", C_DB),
                                       ("maoyan", "猫眼", C_MY)]):
        vals = [hold[m][sp]["accuracy"] for _, m in models]
        bars = ax.bar(x + (k - 1) * w, vals, w, label=nm, color=col, alpha=.9)
        for bb, v in zip(bars, vals):
            ax.text(bb.get_x() + bb.get_width() / 2, v + .012, f"{v:.3f}", ha="center",
                    fontsize=6.8, color="#333")
    ax.set_xticks(x); ax.set_xticklabels([m[0] for m in models], fontsize=9)
    ax.set_ylim(0, 0.9); ax.set_ylabel("对人工真值的准确率", fontsize=9)
    ax.axhline(1 / 3, color="#bbb", ls=":", lw=1, label="随机猜测")
    ax.legend(fontsize=7.5, frameon=False, ncol=4, loc="upper left")
    ax.set_title("(b) 无泄漏条件下模型对上人的判断", fontsize=9.5)
    ax.grid(axis="y", alpha=.25, ls=":")
    fig.suptitle("评分只是态度的粗代理：同一批文本，人和模型看到的东西并不一样", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig5_agreement.png"), bbox_inches="tight")
    plt.close(fig)
    print("fig5 ok")


def fig_themes():
    """图4：好评与差评各自谈什么（RQ3）。数据来自 results/rq3_dimensions.json。"""
    j = load("rq3_dimensions.json")
    if not j:
        print("no rq3_dimensions.json")
        return
    d = j["dims"]
    dims = ["整体", "剧情", "表演", "视听", "喜剧", "情绪"]

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.5))
    y = np.arange(len(dims))[::-1]

    # (a) 差评中各维度的提及率
    ax = axes[0]
    db = [d["douban_neg"][k] * 100 for k in dims]
    my = [d["maoyan_neg"][k] * 100 for k in dims]
    ax.barh(y + 0.19, db, height=0.36, color=C_DB, label=f"豆瓣 (n={d['douban_neg']['n']})")
    ax.barh(y - 0.19, my, height=0.36, color=C_MY, label=f"猫眼 (n={d['maoyan_neg']['n']})")
    for yy, v in zip(y + 0.19, db):
        ax.text(v + 1.2, yy, f"{v:.1f}", va="center", fontsize=6.6, color=C_DB)
    for yy, v in zip(y - 0.19, my):
        ax.text(v + 1.2, yy, f"{v:.1f}", va="center", fontsize=6.6, color="#a86410")
    ax.set_yticks(y)
    ax.set_yticklabels(dims, fontsize=8)
    ax.set_xlabel("差评中提及该维度的比例（%）", fontsize=8)
    ax.set_title("(a) 差评在谈什么", fontsize=9.5)
    ax.set_xlim(0, 112)
    ax.legend(fontsize=7, frameon=False, loc="lower right")
    ax.grid(axis="x", ls=":", color="#ddd", lw=.6)
    ax.set_axisbelow(True)

    # (b) 好评提及率 − 差评提及率：各维度把好评和差评分开多少
    ax = axes[1]
    db2 = [d["douban_pos_minus_neg"][k] * 100 for k in dims]
    my2 = [d["maoyan_pos_minus_neg"][k] * 100 for k in dims]
    ax.barh(y + 0.19, db2, height=0.36, color=C_DB, label="豆瓣")
    ax.barh(y - 0.19, my2, height=0.36, color=C_MY, label="猫眼")
    ax.axvline(0, color="#666", lw=.9)
    ax.set_yticks(y)
    ax.set_yticklabels(dims, fontsize=8)
    ax.set_xlabel("好评提及率 − 差评提及率（百分点）", fontsize=8)
    ax.set_title("(b) 哪个维度能把好评与差评分开", fontsize=9.5)
    ax.set_xlim(-22, 22)
    ax.legend(fontsize=7, frameon=False, loc="lower right")
    ax.grid(axis="x", ls=":", color="#ddd", lw=.6)
    ax.set_axisbelow(True)
    for yy, v in zip(y + 0.19, db2):
        ax.text(v + (0.6 if v >= 0 else -0.6), yy, f"{v:+.1f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=6.6, color=C_DB)
    for yy, v in zip(y - 0.19, my2):
        ax.text(v + (0.6 if v >= 0 else -0.6), yy, f"{v:+.1f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=6.6, color="#a86410")

    fig.suptitle("好评与差评的维度结构——豆瓣指向剧情，猫眼的差评几乎只有整体判断",
                 fontsize=10, y=1.0)
    fig.text(0.5, -0.04,
             f"维度由人工词典规则匹配，覆盖率 {j['coverage']*100:.0f}%；"
             f"猫眼差评样本仅 {d['maoyan_neg']['n']} 条，比例波动大，仅作方向性参考。",
             ha="center", fontsize=6.8, color="#666")
    fig.tight_layout()
    p = os.path.join(FIG, "fig_themes.png")
    fig.savefig(p, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("fig_themes ok")


if __name__ == "__main__":
    fig1(); fig2(); fig3(); fig4(); fig5(); fig_themes()
    print("图已写入", FIG)
