# facts.md — 本项目唯一事实源

> 规则（三条，不可协商）
> 1. 报告中出现的**每一个数字**都必须能在这里按 `key` 找到，并能顺着 `source` 指到 `results/` 下的具体文件与行。
> 2. 本文件**只由执行方（DSH）更新**。其他角色（Kimi / 豆包 / 本人写作时）只读、只引用，不得改写数值。
> 3. **追加不覆盖**。数值变了就新增一条并注明 supersedes，保留旧值，便于 backtrace。
>
> 引用写法：正文写 `平均平台差 +1.98 分[facts:gap_mean]`，定稿前 `grep -o '\[facts:[a-z_]*\]'` 逐一比对。

生成时间：2026-11-30 17:50 · 状态：G0 通过，WP-02 完成

---

## A. 数据可得性（同 `docs/platform_matrix.md`）

| key | 值 | source |
|---|---|---|
| `n_films` | 9 | `results/g0_matrix.csv` 的 film 去重 |
| `n_comments_douban` | 1350 | 同上，platform==douban 行数 |
| `n_comments_maoyan` | 1350 | 同上，platform==maoyan 行数 |
| `n_comments_total` | 2700 | 合计 |
| `douban_cap_per_film` | 150 | 实测：`start=150` 起返回空 |
| `maoyan_offset_cap` | 1200 | 实测：`review/v2` offset=1200 起空 |
| `douban_rating_coverage` | 96%–100% | `results/g0_matrix.csv` 中 score 非空比例 |
| `maoyan_rating_coverage` | 96%–100% | 同上 |

## B. 文本形态

| key | 值 | source |
|---|---|---|
| `douban_len_mean` | 97.1 字 | `results/g0_matrix.csv` platform==douban 的 len 均值 |
| `douban_len_median` | 59 字 | 同上中位数 |
| `douban_len_range` | 2–361 字 | 同上 min–max |
| `maoyan_len_mean` | 26.4 字 | platform==maoyan |
| `maoyan_len_median` | 10 字 | 同上 |
| `maoyan_len_range` | 3–479 字 | 同上 |

## C. 评论级评分分布（两平台不可直接比较，仅各自描述）

| key | 值 | source |
|---|---|---|
| `douban_star_counts` | 1★213 / 2★267 / 3★332 / 4★266 / 5★259 | platform==douban 的 score 计数 |
| `douban_star_mean` | 3.068 / 5 | 同上均值 |
| `maoyan_5star_share` | 66.1%（893/1350） | platform==maoyan 且 score==5.0 的占比 |
| `maoyan_score_mean` | 4.461 / 10 | 同上均值 |

> 注意：猫眼 `score` 是 10 分制，豆瓣 `rating.value` 是 1–5 星。**换算成同一尺度只用于并列展示，不作为统计检验输入**。

## D. 作品级评分（与采样窗无关，最干净的一组数）

| key | 值 | source |
|---|---|---|
| `gap_mean` | **+1.98 分**（猫眼 − 豆瓣） | `results/g0_scores.csv` diff 均值 |
| `gap_ci95` | [1.39, 2.56] | 同上，t 近似 |
| `gap_min` / `gap_max` | +0.3（好东西）/ +3.3（默杀） | 同上 |
| `douban_score_std` | 0.845 | 同上 douban 列 |
| `douban_score_range` | 3.0（5.9–8.9） | 同上 |
| `maoyan_score_std` | **0.181** | 同上 maoyan 列 |
| `maoyan_score_range` | **0.5**（9.2–9.7） | 同上 |
| `maoyan_score_levels` | 9.2 / 9.3 / 9.4 / 9.5 / 9.7（5 个取值） | 同上 |
| `pearson_level` | **−0.179** | 两列 Pearson |
| `spearman_rank` | **−0.084** | 两列秩相关（n=9） |
| `pearson_douban_vs_gap` | **−0.980** | 豆瓣分 vs 平台差 |

## E. 逐片数据（报告表 2 直接引用）

| 影片 | 豆瓣 | 猫眼 | 差 | 豆瓣 id | 猫眼 id | 上映 |
|---|---|---|---|---|---|---|
| 好东西 | 8.9 | 9.2 | +0.3 | 36154853 | 1491059 | 2024-11-22 |
| 周处除三害 | 8.1 | 9.3 | +1.2 | 36151692 | 1488960 | 2024-03-01 |
| 飞驰人生2 | 7.6 | 9.5 | +1.9 | 36369452 | 1495728 | 2024-02-10 |
| 第二十条 | 7.5 | 9.5 | +2.0 | 36208094 | 1489349 | 2024-02-10 |
| 热辣滚烫 | 7.5 | 9.2 | +1.7 | 36081094 | 1478901 | 2024-02-10 |
| 抓娃娃 | 7.1 | 9.4 | +2.3 | 36653918 | 1516983 | 2024-07-16 |
| 小小的我 | 7.1 | 9.2 | +2.1 | 36498717 | 1502244 | 2024-12-27 |
| 志愿军：存亡之战 | 6.7 | **9.7** | +3.0 | 36296618 | 1491310 | 2024-09-30 |
| 默杀 | 5.9 | 9.2 | +3.3 | 36877322 | 1528124 | 2024-07-03 |

## F. 采样窗口（局限，必须写进报告）

| key | 值 | source |
|---|---|---|
| `douban_window` | 上映前 10 天 ~ 上映后约 2 周（2024 年） | `results/g0_matrix.csv` 的 date 列，按 film 分组 min/max |
| `maoyan_window` | 2026-07 ~ 2026-11 | 同上 |
| `window_gap_months` | 约 24 个月 | 两窗口中点之差 |

## H. 全量语料（26 部，取代 A–E 的 9 部样本；A–E 保留作 G0 记录）

生成时间：2026-11-30 18:40 · 状态：WP-03 完成，WP-06 完成

| key | 值 | source |
|---|---|---|
| `corpus_n` | **7800**（豆瓣 3900 / 猫眼 3900） | `data_processed/corpus.csv` 行数 |
| `corpus_films` | **26** | 同上 `film` 去重 |
| `corpus_labelled` | 7709 | 丢弃 91 条评分缺失或过短 |
| `rating_coverage` | 豆瓣 98.97% / 猫眼 98.79% | `star_norm10` 非空比例 |
| `maoyan_comment_scale` | **0–5 星（0.5 步长）**，×2 折成 10 分制 | 猫眼 `score` 字段取值域实测 |
| `douban_len_mean_full` | 91 字 | `corpus.csv` text_len，platform==douban |
| `maoyan_len_mean_full` | 24 字 | 同上 platform==maoyan |

### H-1 评论级评分分布（口径：10 分制折算后分三档，pos≥8 / neg≤4 / neu 其余）

| key | 值 | source |
|---|---|---|
| `cmt_douban_mean` | **6.055** / 10 | `results/rq2_text_vs_rating_textcnn.json` → dist.douban.rating |
| `cmt_douban_pos` / `neu` / `neg` | 37.2% / 27.0% / 35.8% | 同上 |
| `cmt_maoyan_mean` | **9.074** / 10 | 同上 dist.maoyan.rating |
| `cmt_maoyan_pos` / `neu` / `neg` | **86.7% / 10.0% / 3.3%** | 同上 |
| `cmt_gap_mean` | **+3.019** 分（猫眼 − 豆瓣） | 两平台 `star_norm10` 均值之差 |
| `cmt_pos_gap` | **+49.5pp** | 86.7 − 37.2 |

## I. 作品级评分（26 部，取代 D 的 9 部）

| key | 值 | source |
|---|---|---|
| `film_gap_mean` | **+3.016** 分，95%CI [2.63, 3.37] | `results/rq2_film_textcnn.csv` 的 gap_rating，bootstrap 2000 次 |
| `film_douban_mean` / `std` | 6.981 / 0.93 | `results/rq1_scores_stats.json` |
| `film_maoyan_mean` / `std` | 9.204 / **0.257** | 同上 |
| `film_douban_cv` / `maoyan_cv` | 0.1332 / **0.0279** | 同上（猫眼离散度＝豆瓣的 21%） |
| `film_spearman` | **0.483** | 同上，26 部同名次相关 |
| `film_pearson` | 0.473 | 同上 |
| `film_pearson_douban_vs_gap` | **−0.963** | 同上（片越差，平台差越大）；差值含豆瓣项，带机械成分，仅作方向性提示 |

### I-2. 口径更正（2026-12-01）

原 `film_gap_mean` 命名有误导：它的 source 是 `rq2_film_textcnn.csv` 的 `gap_rating`，那是**每部片内评论级星级均值之差**（评论级口径），不是平台公布的影片分数之差。两种口径必须分开引用：

| key | 值 | source | 口径 |
|---|---|---|---|
| `film_level_gap` | **+2.222** 分，95%CI [1.896, 2.535]，std 0.840，范围 0.3–3.9 | `results/film_scores.csv` 的 `douban_rate − maoyan_rate`（n=26），bootstrap 2000 次 | **作品级**（平台公布分） |
| `film_gap_mean`（原名沿用） | **+3.016** 分，95%CI [2.63, 3.37] | `results/rq2_film_textcnn.csv` `gap_rating` | **评论级**（本文抽样逐条星级） |
| `cmt_gap_same_batch` | **+2.960** 分（6.066 vs 9.026） | `results/wp05_reweighted.csv` 的 `pop_rating_mean` | 评论级，且与人工标注同一批（去重 + 长度≥6） |

写作口径约定：称"平台评分"用 `film_level_gap`；与文本情感对比时用 `cmt_gap_same_batch`（折 29.6pp），二者不可混写。

## J. 三路模型（按影片 5 折；`metrics_*.json`）

| 模型 | 全体 acc | 全体 Macro-F1 | 豆瓣 acc / F1 | 猫眼 acc / F1 |
|---|---|---|---|---|
| ① 词典法（`lexicon_zh.json` + 否定/程度修饰） | 0.5311 | 0.4719 | 0.4243 / 0.4234 | 0.6379 / 0.4934 |
| ② 字符 1–2gram TF-IDF + 逻辑回归（numpy 自实现） | **0.7091±0.0134** | 0.5609±0.0157 | 0.5368 / 0.4930 | **0.8798** / 0.5835 |
| ③ TextCNN（torch 2.15 CPU，从零训练，15 epoch） | 0.6724±0.0233 | **0.5814±0.0202** | / 0.5020 | 0.8305 / 0.5780 |

> 结论：**深度模型在 Macro-F1 上最好（0.581 vs 0.561），但准确率反而低 3.7pp**——类别加权把它推向了少数类。小样本 + 类别极不均衡时，线性模型仍是强基线。这条要写进"分析与思考"。

## K. RQ2 打分—文字校准（核心结果）

**表A：词典法作为与评分完全无关的第三方读数**

| 平台 | 文字正面率 | 评分正面率 | 打分溢价(正) | 文字负面率 | 评分负面率 | 打分溢价(负) |
|---|---|---|---|---|---|---|
| 豆瓣 | 30.8% | 37.2% | **+6.4pp** | 17.3% | 35.8% | **+18.5pp** |
| 猫眼 | 59.1% | 86.7% | **+27.6pp** | 3.9% | 3.3% | −0.6pp |

source：`results/rq2_calibration.json`、`results/tableA_calibration.md`、`results/metrics_lexicon.json`

**表B：豆瓣训练的模型零样本读猫眼文字**（`results/rq2_cross_platform_tfidf.json`）

| key | 值 |
|---|---|
| `transfer_acc` | 0.7327（豆瓣上训练、猫眼上测试） |
| `transfer_text_pos` | **72.7%**（模型读猫眼文字判正的比例） |
| `transfer_premium` | **+14.0pp**（猫眼评分正 86.7% − 文字正 72.7%） |
| `reverse_transfer` | 猫眼→豆瓣 acc 仅 0.3779，预测 98.5% 全正（猫眼模型在豆瓣上退化，说明文风差异极大） |

**两种独立测度都指向同一结论**：猫眼的"打分溢价"（+14.0 ~ +27.6pp）显著大于豆瓣的正向溢价（+6.4pp）；豆瓣的溢价出现在**负面**一侧（+18.5pp），即打分比写字更苛刻。→ **打分是对文字的放大，放大的方向由平台社区规范决定。**

## L. RQ3 主题维度（`results/rq3_dimensions.json`，覆盖率 53.0%）

| 平台 | 好评−差评 提及率差 |
|---|---|
| 豆瓣 | 情绪 **+11.0pp**、表演 +4.2pp；剧情 **−8.6pp**（差评更爱谈剧情） |
| 猫眼 | 视听 +11.6、表演 +9.8、喜剧 +5.6、剧情 +4.8；整体 **−12.4pp** |

- 猫眼差评 **95.5%** 只给笼统的「整体」态度，仅 4.5% 提到剧情 → 差评高度无理由。
- 正负情感词共现率：豆瓣 **17.8%** vs 猫眼 **3.8%** → 豆瓣评论更长更辩证。

| key | 值 | source |
|---|---|---|
| `rq3_coverage` | 0.530（词典规则匹配到至少一个维度的评论占比） | `results/rq3_dimensions.json` 的 `coverage` |
| `rq3_maoyan_neg_n` | 66（猫眼差评样本，比例仅作方向性参考） | 同上 `dims.maoyan_neg.n` |
| `rq3_douban_neg_plot` | 35.5%（差评提到剧情） vs 26.9%（好评） | 同上 `dims.douban_neg.剧情` / `dims.douban_pos.剧情` |
| `rq3_maoyan_neg_overall` | 95.5%（猫眼差评只表达整体态度） | 同上 `dims.maoyan_neg.整体` |
| `mixed_rate_douban` / `mixed_rate_maoyan` | 0.1782 / 0.0382 | 同上 `mixed_rate` |

## M. WP-05 人工标注（300 条真值，**取代 K 节基于模型推算的溢价**）

生成时间：2026-11-30 21:10 · 状态：G1 通过（kappa ≥ 0.30）· source：`results/wp05_agreement.json`

抽样：平台 × 评分桶（neg≤4 / neu / pos≥8）各 50 条，共 300 条；**盲标**（界面不显示星级）。
因为分桶抽样把边际分布人为拉平，**所有平台层面的比例估计都做了后分层加权 `w_b = N_b/n_b`**（N_b 为该平台该桶在语料中的条数），否则算出的正面占比是抽样设计的产物。

### M-1 评分桶 vs 人工文本标签的一致性

| key | 值 |
|---|---|
| `anno_n` | 300（豆瓣 150 / 猫眼 150），无缺失 |
| `kappa3` | **0.4150**，95%CI [0.3344, 0.4965] |
| `agree3` | 0.6100 |
| `kappa2`（pos vs 非pos） | **0.5463**，一致率 0.7933 |
| `kappa3_douban` / `kappa3_maoyan` | **0.34 / 0.49** |

混淆矩阵（行＝评分桶，列＝人工标签）：

| 评分桶 | neg | neu | pos |
|---|---|---|---|
| neg | **76** | 21 | 3 |
| neu | 34 | **33** | 33 |
| pos | 5 | 21 | **74** |

> 关键：**中间档（neu）的评论文本三分天下（34/33/33）**——评分落在 4–8 分的人，文字态度几乎均匀分布。评分只在两端有判别力。这是"评分≠态度"的直接证据。

### M-2 后分层加权后的平台情绪分布

| 平台 | 语料 N（去重后） | 评分正面占比 | 评分均值 | 文本正面 | 文本中性 | 文本负面 | 文本得分(−1..+1) |
|---|---|---|---|---|---|---|---|
| 豆瓣 | 3822 | 37.3% | 6.066 | **30.5%** | 27.1% | **42.4%** | **−0.118** |
| 猫眼 | 3535 | 85.9% | 9.026 | **77.0%** | 16.5% | **6.6%** | **+0.704** |

> 口径提醒：本表 `pop_rating_mean`（6.066 / 9.026）用的是"去重 + 长度≥6 字"的子集，与 H-1 的 6.055 / 9.074 差 0.01–0.05，属口径差异，**同一张表内不要混用**。

### M-3 平台差：评分侧 vs 文本侧

| key | 值 |
|---|---|
| `wp05_gap_rating` | **+2.960** / 10（猫眼 − 豆瓣，本口径） |
| `wp05_gap_text_pos` | **+46.4pp**，95%CI [+35.2, +57.1] |
| `wp05_gap_text_neg` | **−35.8pp**，95%CI [−42.8, −28.7] |
| `rating_gap_pos_ci` | 评分侧正面率差 **+48.6pp**，95%CI **[+44.6, +52.6]**（按影片整片 cluster bootstrap，5000 次，`rng=default_rng(42)`；26 部片，`labelled()`＋去重＋长度≥6） |
| `rating_gap_neg_ci` | 评分侧负面率差 **−32.2pp**，95%CI **[−36.9, −27.3]**（同上口径） |
| `wp05_gap_text_score` | **+0.822**（−1..+1 刻度），95%CI [+0.674, +0.964] |
| `gap_same_scale_rating` | 评分侧 +29.6pp（折算到 [0,1]） |
| `gap_same_scale_text` | **文本侧 +41.1pp**（折算到 [0,1]） |
| `rating_more_lenient_douban` | +6.8pp（评分正面 37.3% − 文本正面 30.5%） |
| `rating_more_lenient_maoyan` | +8.9pp（评分正面 85.9% − 文本正面 77.0%） |

> **口径更正（2026-12-04，豆包审稿后）**：`gap_same_scale_rating/text` 的 29.6 / 41.1 是"均值差÷理论量程"（2.960/10、0.822/2），单位是"占满量程的比例"，**不是百分点**；两个分母（10 分制量程、−1..+1 量程）也不同质，不能与正面率差（pp）混用。报告 5.2 已改用同质口径并列出排序相反的事实，结论降级为"两侧都有差、量级相当、方向一致"。
> **原先的"推翻原假设"表述已作废**：原设计假设"文本差远小于评分差"，实际按正面率评分为 48.6pp、文本为 46.4pp（评分侧略大），按负面率为 32.2 / 35.8pp（文本侧略大），按÷量程为 29.6 / 41.1（文本侧大）——**三个口径两个方向**，故只能说"落差在两侧同时存在"，不能说"文本侧更大"。
> 真正稳健的是**平台内部**的一条规律：两个平台都"打分比写字更宽容"，且幅度接近（+6.8pp vs +8.9pp）。

## N. 无泄漏评估：模型 vs 人工参考标签（`results/wp06_holdout.json`）

把 300 条人工样本（及其同文重复行，共 303 行）从训练池整条剔除，训练池剩 **7406** 条，再用这 300 条做测试集。

| key | 值 |
|---|---|
| `holdout_train_n` | 7406（剔除 303） |
| `holdout_lexicon` | acc **0.5833** / Macro-F1 **0.5837**（豆瓣 0.5133 / 0.5140；猫眼 0.6533 / 0.6490） |
| `holdout_tfidf_lr` | acc **0.5900** / Macro-F1 **0.5334**（豆瓣 0.5267 / 0.4800；猫眼 0.6533 / 0.5896） |
| `holdout_textcnn` | acc **0.6633** / Macro-F1 **0.6308**（豆瓣 0.6000 / 0.5819；猫眼 0.7267 / 0.6810） |

> **J 节与本节是两个不同的量，报告里不能混为一谈**：
> - J 节（对评分做 5 折）＝"模型像不像评分" → 按 accuracy 线性模型最高（0.709），**但按 Macro-F1 仍是 TextCNN 最高（0.581 > 0.561）**
> - N 节（对人工参考标签做留出）＝"模型像不像人" → **TextCNN 最好（0.663 / 0.631）**
> - 因此"排名反转"只在 accuracy 口径成立；Macro-F1 口径下 TextCNN 两把尺子都第一（报告 5.4 已改）

## O. 补充条目（2026-12-04，回应审稿：26 部口径、派生量与显著性）

| key | 值 | source |
|---|---|---|
| `films_gap_ge_1` | **25 / 26** 部作品级差值 ≥1.0 分；唯一 <1.0 的是《好东西》+0.3 | `results/film_scores.csv` |
| `maoyan_levels_26` | 26 部只有 **10 个**不同取值：8.7 / 8.8 / 8.9 / 9.0 / 9.1 / 9.2 / 9.3 / 9.4 / 9.5 / 9.7（区间 **8.7–9.7**） | 同上 |
| `film_fit_coef` | 最小二乘（猫眼 ~ 豆瓣）：斜率 **0.1305**、截距 **8.2927** | 同上，`np.polyfit` |
| `douban_len_median_full` | **53 字**（26 部全量 `labelled()` 口径，均值 90.6） | `data_processed/corpus.csv` |
| `maoyan_len_median_full` | **9 字**（同上，均值 23.8） | 同上 |
| `labelled_n` | **7709** 条带有效星级（7800 − 91） | `corpus.csv` 经 `labelled()` |
| `dedup_len6_n` | **7358** 条（去重 + 长度 ≥6 字）；豆瓣 3822 / 猫眼 3536 | 同上 |
| `pos_rate_rating_douban/maoyan` | 37.3% / **85.9%** → 差 **48.6pp** | `results/wp05_reweighted.csv`（pop_pos） |
| `pos_rate_text_douban/maoyan` | 30.5% / **77.0%** → 差 **46.4pp** | 同上（text_pos） |
| `neg_rate_rating_douban/maoyan` | 35.7% / 3.5% → 差 32.2pp | 同上（pop_neg） |
| `neg_rate_text_douban/maoyan` | 42.4% / 6.6% → 差 35.8pp | 同上（text_neg） |
| `mcnemar_textcnn_vs_lr` | 全体 n=300：b=39 / c=17，**p=0.0046**；豆瓣 p=0.0895（不显著）；猫眼 p=0.0266 | `results/holdout_per_item.csv`，精确二项检验 |
| `mcnemar_textcnn_vs_lexicon` | 全体：b=71 / c=47，**p=0.0338** | 同上 |
| `mcnemar_lr_vs_lexicon` | b=66 / c=64，p=0.9302（无差别） | 同上 |
| `majority_baseline` | 全体 **0.383**（多数类 neg）；豆瓣 0.433；猫眼 0.440 | 同上 |
| `len_robust_text_gap` | 按字数三分档（短 ≤12 字 / 中 13–36 / 长 >36）后，猫眼文本正面占比相对豆瓣的差：+29.2pp / +22.7pp / +5.0pp，方向稳定、幅度随文本变长收窄；豆瓣短评档仅 n=18 | `results/length_robustness.json` |
| `len_robust_cnn` | 分档 TextCNN 对人工标签的准确率：豆瓣 短 0.3333(n=18) / 中 0.5192(n=52) / 长 0.7125(n=80)；猫眼 0.7647(n=85) / 0.6444(n=45) / 0.7500(n=20) → 平台落差集中在短文段 | `results/length_robustness.json` |
| `lexicon_vs_human_dist` | 词典法判正率：豆瓣 27.3% / 猫眼 38.7%；判负率 14.0% / 20.7%（与人工 30.5% / 77.0% 差得远，负面尤甚） | 同上 |
| `lexicon_neg_underread` | 300 条上：词典判负 豆瓣 **14.0%** / 猫眼 20.7%；人工判负 豆瓣 **43.3%** / 猫眼 33.3%。判正率却接近（豆瓣 27.3% vs 29.3%；猫眼 38.7% vs 44.0%）→ 偏差集中在负面漏读 | `results/holdout_per_item.csv` |
| `table1_films` | 报告表 1 的 8 部（含《一闪一闪亮星星》5.0/8.9、《坚如磐石》6.0/8.7、《满江红》7.0/9.4、《保你平安》7.7/9.3）逐条见 `results/table2_films.csv`；E 节那张 9 部表是 G0 阶段样本，非报告用表 | `results/table2_films.csv` |
| `fig1_annotated_films` | 图 1 标注的两部极端案例：《一闪一闪亮星星》5.0 → 8.9（+3.9）、《人生路不熟》5.8 → 9.2（+3.4） | `results/film_scores.csv` |

>
> 解释：弱标签本身就是评分，线性模型学的是"分数怎么给的"；换成人的判断做标尺，深度模型对语言的刻画才显出优势。这一条是"分析与思考"里最值钱的一段。
>
> 另：三个模型都是**猫眼准、豆瓣差**（豆瓣 0.51–0.60，猫眼 0.65–0.73）。原因是豆瓣评论更长、褒贬共现更多（L 节：正负情感词共现率 17.8%），单条文本本身就不是单极性的。

## G. 待补（未来更新在这里追加，不覆盖上文）

- [x] WP-06 三路模型指标 → `results/metrics_lexicon.json` / `metrics_tfidf.json` / `metrics_textcnn.json`（见 J 节）
- [x] WP-05 人工标注一致性 kappa → `results/wp05_agreement.json`（见 M 节）
- [x] WP-06b 以 300 条人工真值为测试集、把 300 条从弱标签训练集中剔除后的**无泄漏评估** → `results/wp06_holdout.json`（见 N 节）
- [ ] WP-08 聚类结果与维度命名 → `results/clusters_*.csv`
- [x] 图 5：评分桶 × 人工标签的混淆热力图 → `figures/fig5_agreement.png`
