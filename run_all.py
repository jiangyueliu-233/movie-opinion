# -*- coding: utf-8 -*-
"""一键跑完整条管线。

    python run_all.py                 # 全流程（含联网采集）
    python run_all.py --no-crawl      # 只用已有语料，重新建模与出图
    python run_all.py --figures-only  # 只重出图

设计：每一步独立成子进程，失败不中断后续（默认），最后打印一份成功/失败清单。
所有脚本都以本目录为工作目录，`from nlp.common import ROOT` 依赖 src/ 在 sys.path 上。
"""
import argparse
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")

CRAWL = [
    ("匹配两平台影片 id", "crawl/wp03_match.py"),
    ("采集评论", "crawl/wp03_collect.py"),
]

PIPELINE = [
    ("评分统计 RQ1", "nlp/rq1_scores.py"),
    ("词典法基线", "nlp/baseline_lexicon.py"),
    ("TF-IDF + LR", "nlp/baseline_tfidf_lr.py"),
    ("TextCNN", "nlp/textcnn.py"),
    ("打分—文字校准", "nlp/build_calibration.py"),
    ("跨平台零样本迁移", "nlp/rq2_cross_platform.py --tag tfidf"),
    ("评分 vs 文字（TF-IDF）", "nlp/rq2_text_vs_rating.py --pred results/tfidf_lr_predictions.csv --tag tfidf"),
    ("评分 vs 文字（TextCNN）", "nlp/rq2_text_vs_rating.py --pred results/textcnn_predictions.csv --tag textcnn"),
    ("主题维度 RQ3", "nlp/rq3_themes.py"),
    ("标注样本抽样", "tools_wp05_sample.py"),
    ("标注一致性", "nlp/wp05_agreement.py"),
    ("无泄漏评估", "nlp/wp06_holdout.py"),
]

FIGURES = [
    ("出图", "nlp/make_figures.py"),
    ("逐片表", "nlp/table2_films.py"),
]

TOOLS = [
    ("事实核对", "tools_check_facts.py"),
]


def run(name, rel, env):
    path = os.path.join(SRC, rel.split(" ")[0])
    extra = rel.split(" ")[1:]
    if not os.path.exists(path):
        print("  [跳过] %-22s 缺文件 %s" % (name, rel))
        return False
    t0 = time.time()
    p = subprocess.run([sys.executable, "-X", "utf8"] + [path] + extra,
                       cwd=ROOT, env=env)
    ok = p.returncode == 0
    print("  [%s] %-22s %.1fs" % ("成功" if ok else "失败", name, time.time() - t0))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-crawl", action="store_true")
    ap.add_argument("--figures-only", action="store_true")
    a = ap.parse_args()

    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([ROOT, SRC, os.path.join(ROOT, "vendor")])
    env["PYTHONIOENCODING"] = "utf-8"
    env["MPLCONFIGDIR"] = os.path.join(ROOT, ".mplcache")

    stages = []
    if a.figures_only:
        stages = [("出图", FIGURES)]
    else:
        if not a.no_crawl:
            stages.append(("采集", CRAWL))
        stages += [("建模", PIPELINE), ("出图", FIGURES), ("工具", TOOLS)]

    results = []
    for title, steps in stages:
        print("\n=== %s ===" % title)
        for name, rel in steps:
            results.append((title, name, run(name, rel, env)))

    bad = [(t, n) for t, n, ok in results if not ok]
    print("\n完成：%d/%d 步成功" % (len(results) - len(bad), len(results)))
    for t, n in bad:
        print("  失败：%s / %s" % (t, n))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
