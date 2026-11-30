# -*- coding: utf-8 -*-
"""提交前自检：把会扣分或会导致附件不被收录的问题一次性列出来。

检查项
  1 文件名与交付件是否就位
  2 图 / 表编号是否连续、正文引用是否一一对应
  3 [facts:key] 是否都能在 facts.md 找到
  4 是否还有未替换的占位符（[USERNAME] / 学号-姓名）
  5 结果段落里是否出现估算性措辞（预计 / 估计 / 大约 / 大概）
  6 摘要与正文的数字是否一致
用法：python src/tools_precheck.py
"""
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "docs", "报告正文v1.md")
FACTS = os.path.join(ROOT, "facts.md")

ok_all = True


def rep(level, msg):
    global ok_all
    if level == "FAIL":
        ok_all = False
    print("[%s] %s" % (level, msg))


def main():
    md = io.open(MD, encoding="utf-8").read()
    facts = io.open(FACTS, encoding="utf-8").read()
    body = md.split("## 摘要", 1)[1] if "## 摘要" in md else md

    # 1 交付件
    for f in ["docs/学号-姓名.docx", "docs/学号-姓名.pdf"]:
        p = os.path.join(ROOT, f)
        rep("OK" if os.path.exists(p) else "FAIL",
            "交付件 %s %s" % (f, "存在" if os.path.exists(p) else "缺失"))

    # 2 图表编号
    fig_def = sorted(set(re.findall(r"^\*图\s*(\d+)", md, re.M)), key=int)
    tab_def = sorted(set(re.findall(r"^\*表\s*(\d+)", md, re.M)), key=int)
    fig_ref = sorted(set(re.findall(r"图\s*(\d+)(?!\s*[　])", body)))
    tab_ref = sorted(set(re.findall(r"表\s*(\d+)(?!\s*[　])", body)))
    rep("OK" if fig_def == [str(i) for i in range(1, len(fig_def) + 1)] else "FAIL",
        "图编号连续：%s" % ",".join(fig_def))
    rep("OK" if tab_def == [str(i) for i in range(1, len(tab_def) + 1)] else "FAIL",
        "表编号连续：%s" % ",".join(tab_def))
    miss_f = [k for k in fig_ref if k not in fig_def]
    miss_t = [k for k in tab_ref if k not in tab_def]
    rep("OK" if not miss_f else "FAIL", "正文引用的图都存在%s" % ("" if not miss_f else "：缺 " + str(miss_f)))
    rep("OK" if not miss_t else "FAIL", "正文引用的表都存在%s" % ("" if not miss_t else "：缺 " + str(miss_t)))

    # 3 facts
    keys = sorted(set(re.findall(r"\[facts:([a-z0-9_]+)\]", md)))
    miss = [k for k in keys if ("`" + k + "`") not in facts]
    rep("OK" if not miss else "FAIL",
        "facts 引用 %d 个键，%s" % (len(keys), "全部可溯" if not miss else "缺失 " + str(miss)))

    # 4 占位符
    holes = []
    if "[USERNAME]" in md:
        holes.append("[USERNAME]（GitHub 用户名）")
    if "学号-姓名" in md:
        holes.append("学号-姓名")
    rep("WARN" if holes else "OK",
        "占位符：" + ("；".join(holes) + " —— 提交前必须替换" if holes else "无"))

    # 5 估算措辞（排除统计术语：比例估计 / 区间估计 / 估计量 / 无偏估计）
    hedges = re.findall(r"(预计|估计|预估|大约|大概|左右|差不多)", body)
    stat_ok = re.findall(r"(?:比例|区间|点|参数|无偏)估计|估计量", body)
    hedges = [h for h in hedges if not (h == "估计" and stat_ok)]
    rep("OK" if not hedges else "WARN",
        "估算性措辞：%s" % ("无" if not hedges else "出现 %d 处 %s" % (len(hedges), sorted(set(hedges)))))

    # 6 摘要数字
    head = md.split("## 摘要", 1)[1].split("## 一、", 1)[0] if "## 一、" in md else ""
    abstract_nums = set(re.findall(r"\d+\.?\d*", head))
    missing = [n for n in abstract_nums if n not in body]
    rep("OK" if not missing else "WARN",
        "摘要中的数字都能在正文找到%s" % ("" if not missing else "：缺 " + str(missing)))

    print("\n" + ("全部通过，可以提交。" if ok_all else "存在 FAIL 项，先处理再提交。"))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
