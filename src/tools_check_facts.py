# -*- coding: utf-8 -*-
"""校验报告正文里的 [facts:key] 是否都在 facts.md 中存在。"""
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
md = io.open(os.path.join(ROOT, "docs", "报告正文v1.md"), encoding="utf-8").read()
facts = io.open(os.path.join(ROOT, "facts.md"), encoding="utf-8").read()

keys = sorted(set(re.findall(r"\[facts:([a-z0-9_]+)\]", md)))
miss = [k for k in keys if ("`" + k + "`") not in facts]

print("引用键数:", len(keys))
print("键:", ", ".join(keys))
print("未在 facts.md 中作为 key 出现:", miss if miss else "无")
body = md.split("## 摘要")[1].split("## 参考资料")[0]
print("正文汉字数:", len(re.findall(r"[\u4e00-\u9fff]", body)))
print("全文汉字数:", len(re.findall(r"[\u4e00-\u9fff]", md)))
