# -*- coding: utf-8 -*-
"""去掉图内标题的「图N」前缀——编号由文档正文的图题负责。"""
import io
import os

P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 "src", "nlp", "make_figures.py")

REP = [
    ('fig.suptitle("图1 三路情感模型的分平台表现', 'fig.suptitle("三路情感模型的分平台表现'),
    ('ax.set_title(f"图2 同片跨平台评分', 'ax.set_title(f"同片跨平台评分'),
    ('fig.suptitle("图3 评分分布与文本情感分布', 'fig.suptitle("评分分布与文本情感分布'),
    ('fig.suptitle("图4 TextCNN 的混淆矩阵', 'fig.suptitle("TextCNN 的混淆矩阵'),
    ('fig.suptitle("图5 评分只是态度的粗代理', 'fig.suptitle("评分只是态度的粗代理'),
    ('fig.suptitle("图：好评与差评的维度结构', 'fig.suptitle("好评与差评的维度结构'),
]

s = io.open(P, encoding="utf-8").read()
for a, b in REP:
    assert a in s, a
    s = s.replace(a, b)
io.open(P, "w", encoding="utf-8").write(s)
print("patched", P)
