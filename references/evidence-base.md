# Evidence base

What this skill asserts, where the assertion comes from, and how much to trust it.
Every rule in `SKILL.md` and `references/` should be traceable to a row here.

Confidence vocabulary used throughout the skill:

| Level | Meaning | How to treat it |
|---|---|---|
| **A — measured** | Effect size or experiment reported in a peer-reviewed source | Follow unless the scenario genuinely differs |
| **B — replicated guidance** | Consistent recommendation across several teaching/industry sources without a single controlling experiment | Follow; override only with a stated reason |
| **C — heuristic** | Distilled from a small sample (n ≤ 12 decks) or from practice | Use as a starting point, tune per deck |
| **D — provisional** | Threshold guessed from a tiny sample, pending more data | Treat as a suggestion, never as a gate |

## 1. Multimedia learning (Mayer's principles)

| Principle | What it says | Reported evidence | Confidence | Skill rule it backs |
|---|---|---|---|---|
| Coherence | Remove interesting-but-irrelevant material | 18 of 19 experiments favoured coherent lessons; median ES ≈ 0.86 | A | No decorative stock imagery, no icon salad, `banned` list in the spec |
| Signaling | Add cues that show organisation and highlight essential material | 24 of 28 experiments; ES ≈ 0.41 (some summaries 15/16, ES 0.69) | A | One annotation per chart, section dividers, numbering, `takeaway` line |
| Redundancy | Do not add on-screen text that duplicates narration | 16 of 16 experiments; ES ≈ 0.86 | A | Speaker notes carry detail, slides carry phrases |
| Spatial contiguity | Put labels next to what they label | 9 of 9 experiments; ES ≈ 1.10 | A | Direct labels instead of legends, leader lines, `label-place` collision avoidance |

Sources:
- Mayer, *Research-Based Principles for Designing Multimedia Instruction* (UNH teaching & learning resource hub, PDF): <https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf>
- *Principles for Reducing Extraneous Processing in Multimedia Learning* (Cambridge Handbook chapter): <https://www.cambridge.org/core/books/abs/cambridge-handbook-of-multimedia-learning/principles-for-reducing-extraneous-processing-in-multimedia-learning-coherence-signaling-redundancy-spatial-contiguity-and-temporal-contiguity-principles/CD5B7AE1279A9AB81F8EEBB53DBEC86E>
- Mayer & Moreno, *Nine Ways to Reduce Cognitive Load in Multimedia Learning* (University of Washington): <https://faculty.washington.edu/farkas/HCDE510-Fall2012/MayerMoreno9WaysToReduceCognitiveLoad.pdf>

## 2. Graphical perception and chart form

| Claim | Evidence | Confidence | Skill rule it backs |
|---|---|---|---|
| Position on a common scale is decoded most accurately; then length; then angle/slope; then area; then volume; then colour hue | Cleveland & McGill (1984) experiments, summarised in multiple sources | A | Bar/dot over pie for comparison; never 3D; colour is for category, not quantity |
| Bars must start at zero because length encodes magnitude | Standard practice derived from the length-encoding result | A | `BAR_NON_ZERO_BASELINE` (high) |
| Line charts do not need a zero baseline; position encodes change | Same body of work, widely stated | B | Line axes may start above zero; the skill still requires the axis to be labelled |
| Remove non-data ink (frames, heavy grids, chart borders) | Tufte (1983, 2001) | B | `grid: "none"` default, no chart border, no legend when one series |
| …but ink that *carries meaning* can improve accuracy | Gillan (1994) found added ink helped when it illustrated meaning; Kelly (1989) found no accuracy effect of data-ink ratio | B | Annotations and reference lines are allowed — they are not chartjunk |
| Pie slices are hard to compare; limit to few categories and avoid near-equal slices | Follows from angle/area ranking | B | `PIE_SIMILAR_SLICES`, schema caps pie at 5 categories |
| Histogram bars must touch | Definition of a histogram | A | `HISTOGRAM_GAP` (high), `barGapWidthPct: 0` |

Sources:
- Cleveland, W. S. & McGill, R. (1984), *Graphical Perception: Theory, Experimentation, and Application to the Development of Graphical Methods*, JASA — summarised at <https://business-analytics-with-visualisation.yuvijen.com/2-visualization-design-for-business-audiences/11-principles-of-effective-data-visualization.html>
- Tufte, E. R., *The Visual Display of Quantitative Information* — summarised at <https://datafield.dev/intro-to-data-science/part-03/chapter-14/>
- *Graphs via Ink* (UNC SILS masters paper) for the Kelly/Gillan nuance: <https://ils.unc.edu/MSpapers/3271.pdf>

## 3. Text load and slide structure

| Claim | Evidence | Confidence | Skill rule it backs |
|---|---|---|---|
| Audience should get a few words per slide, not sentences | Mayer redundancy principle; medical-school audit found 84.4 % of lecture time on text-heavy slides (mean 38.3 words/slide) — descriptive, not causal | B | Title ≤ 2 lines, body ≤ 6 lines, notes carry the script |
| Four or fewer bullets, four or fewer units each | UCSD "rule of four", citing working-memory chunking | B | Composition audit's item-count checks |
| Assertion–evidence slides (full-sentence claim + visual) beat topic-title + bullets | Garner & Alley (2013), 110 engineering students; better comprehension and one-week recall (reported second-hand) | B | `takeaway` field, sentence-style chart titles |
| Minimum 24 pt body text when projected; avoid all-caps runs | Multiple teaching guides; all-caps increases extraneous load | B | Type scale floors in `references/typography.md` |
| One idea per slide | Cognitive load theory; repeated across guides | B | One chart or one diagram per page |

Sources:
- *Educator's blueprint: a how-to guide for creating high-quality slides*: <https://pmc.ncbi.nlm.nih.gov/articles/PMC11366683/pdf/AET2-8-e11022.pdf>
- *Investigating Death by PowerPoint*: <https://pmc.ncbi.nlm.nih.gov/articles/PMC12691884/pdf/TCT-23-e70315.pdf>
- UCSD *Evidence-Based Presentation Design Recommendations*: <https://multimedia.ucsd.edu/best-practices/presentation-design.html>
- McGill Teaching & Learning Knowledge Base, *Design slides to support learning*: <https://teachingkb.mcgill.ca/tlk/design-slides-to-support-learning>
- Garner & Alley summary: <https://twistly.ai/the-rule-of-seven-optimal-slide-content-for-maximum-retention/>

## 4. Sample-derived thresholds (the honest part)

These numbers come from decks we could open and measure, not from controlled studies.
They are **C** or **D** until the sample grows.

| Threshold | Sample it came from | Confidence | Where used |
|---|---|---|---|
| Accent occupies ≤ 10 % of a page | 12 award/agency decks (v1.4 research) | C | `audit_color` accent-share check |
| ≤ 3 hue families per page | same 12 decks | C | `CHART_HUE_SPRAWL`, palette audit |
| 8/16/24/40/64 type scale | 5 editorial decks + our own builds | C | `references/typography.md` |
| Margins 0.7 in / 0.55 in top | our builds, readable at 1600 px render | C | `audit_layout`, `audit_render` |
| Warm paper + serif + hairline as a "house style" | 3 of our own demos | D | `house-style` detection — a warning, not a rule |
| Award-deck layout thresholds in `award-visual-distillation.md` | 5 images | **D — provisional** | marked as provisional in that file |

## 5. What this skill does *not* claim

- It does not claim the audits measure beauty. They measure observable properties
  (overlap, contrast, hue count, text overflow) that correlate with problems.
- It does not claim 100/100 means the deck is good. It means none of the known
  failure modes were detected; narrative and taste are still the author's job.
- It does not claim the sample-derived thresholds transfer to every culture or
  industry. A deck for a children's brand may legitimately break the accent cap.

## 6. Expanding this file

When you add research:

1. Record the source URL, the exact claim, and the evidence type (experiment,
   survey, guideline, sample).
2. Assign a confidence level and say why.
3. If the claim changes a rule, change the rule *and* the audit together, then add
   a regression test in `tests/run_tests.py`.
4. Never raise a D-level threshold into a hard gate without a larger sample.

## 7. v2.0 题材路由的 evidence status

- **40 个跨行业样本**（`subject-style-routing.md` §7）是 A/B 级设计系统、品牌页、获奖案例与包装/海报，不是 40 份完整 PPT 的逐页实验；它们用于提取色彩角色/图像语言/版式装置，不用于声称“某色一定提升转化”。
- **七种气候**是从样本里归纳的决策分类，不是心理学定律；它的价值是防止“行业=颜色”的刻板映射。
- **`picture_chroma`** 是观测指标：照片的平均 RGB 色度，用来区分“版面中性但照片全彩”和“整份 deck 真的单色”。它不判断照片好不好，只防止审计把全彩食物 deck 误判成 MONOCHROME。
- **`COLOUR_CARRY_NEUTRAL` / `GROUND_MONOTONY` / `PALETTE_TIMID`** 只在 `colorPolicy=carry` 时触发；阈值是设计审查线，不是统计显著性门槛。出现 high 时应先看照片/材料是否承担颜色，再决定改版。

## v2.1 — 构图框架与封面尺度

| 结论 | 证据 | 等级 |
|---|---|---|
| 封面标题应显著大于副标题：60–100pt，标题/副标题 ≥ 4:1 | Deckary cover guide; Ink Narrates title slide; Slidor cover page | A/B |
| type-only 封面可以把主题句设到 96pt，不加第二句解释 | Acton Circle annual report cover | B |
| 极端尺度对比可以成为封面图像，但必须有明确层级 | StyleKit Swiss Poster; Lazi cover anatomy | B |
| 12 个原生文件框架的页序（咨询、投资备忘录、临床路径、学术海报、案例片、编辑专题、摄影随笔、产品发布、数据故事、政策简报、设计评审、工作坊） | 公开实践综合；不是单一规范 | B |
| 跨 deck 页序重复不能靠单份 composition audit 发现 | 本项目 v2.0 医疗/金融 3/3 同序；v2.1 `audit_portfolio.py` 复现 | C |

v2.1 只把“可复核的尺度区间”和“页序检查”写成硬规则；12 个框架的具体页序仍是 B 级，允许按内容调整。

## v2.3 — 广告审美层的证据状态

| 结论 | 证据 | 等级 | 边界 |
|---|---|---|---|
| 强主张可以压缩成一个视觉装置，甚至不需要文字/logo | Cannes 2025 Outdoor GP KitKat `Phone Break` 评审词；Cannes 2026 Print GP Heinz `Look Familiar?` 评审词 | A | 依赖长期品牌资产；新品牌不能直接模仿 |
| 媒介的物理属性可以成为创意结构 | Mercado Livre `Field Barcode`（104 米球场条形码）；PENNY `Price Packs`（价格包装） | A | 需要真实制作/媒介，不是平面 mockup |
| “人做的工艺”是 2026 评审的显性标准 | Apple TV Rebrand Design GP 评审词“gloriously human-made”；D&AD 2025 `Unmistakably Human` | A/B | craft 不等于手作纹理；可以是光/声/材质/印刷 |
| 颜色应按角色分配，不按行业刻板印象 | IBM Carbon role tokens；Material 3 color roles；GOV.UK 语义色；WCAG 2.2 | A | 角色系统不保证“好看”，只保证可读与一致 |
| 正文 4.5:1、大字 3:1 是硬下限 | WCAG 2.2 SC 1.4.3 | A | 对比度不是审美判断的全部 |
| 极繁回潮是“有意图的反从众”，不是无理由堆叠 | D&AD 2026 `Maximalism is back...` 评审室观察 | B | 仍需主次/阅读路径/安静区 |
| 20 个风格原型可以映射到 10 个可执行 family | 本项目对 20 个样本的参数化蒸馏；`aesthetic-atlas.json` + `aesthetic_router.py` | C/D | 映射是设计决策，不是自然定律；需跨行业 deck 验收 |
| 24 个行业簇的默认气候/色板是起点，不是制服 | 51 条 A/B 来源 + 本项目综合 | C | 行业内部差异大；必须按证据/场合覆盖 |

## v2.3.1 — 跨行业验收后的证据状态

| 结论 | 证据 | 等级 | 边界 |
|---|---|---|---|
| 小号 accent 文本必须按实测对比度回退 | `atelier-rose` #B76E79 纸底 3.57:1；`market-pop` #CC8200 纸底 3.05:1；琥珀场 #734D1C 3.70:1；修复后 geometry 100 | A/D | 24/38/44/64/118/132pt 仍可保留原 accent；大字 3:1 是另一条线 |
| `colorPolicy=carry` 需要真色场或照片 | 纸面-only 92.1% 中性 → colour 65 FAIL；食品加深绿封面 → 100；文化加牛血红封面 → 88（77.5% 中性，仍余 medium） | D | 4 页样本；84%/76% 是 `audit_color` 的阈值设定，不是自然定律 |
| 14 种版式的实际执行状态是 6/3/2/3 | `aesthetic-atlas.json` 的 `execution` + `builder_pages`；7 份 deck 实测 | D | builder 能力盘点，不是设计价值判断；缺页型的版式仍可作为设计方向 |
| 中英文字体应按族折叠计数 | 双语 deck 被 `FONT_SPRAWL` 误报 5 分；折叠后 0 | D | 只影响字体族计数，不影响字形/字重 |
| 4 页 deck 不能替代 8 页以上验收 | 7 份 deck 全过 7 项审计，但未触发 value-break / portfolio | D | 需扩到 12 行业 × 8 页再谈长 deck |

## v2.4.0 — 版式节目单与跨 deck 同质化

| 结论 | 证据 | 等级 | 边界 |
|---|---|---|---|
| 单页审计全绿不能证明一系列 deck 不同 | 7 份 × 4 页全部 `bin all` 通过，唯一骨架仅 8/28；三对 deck 重合 100% | D | 28 页样本；骨架签名是几何代理，不是完整视觉判断 |
| 标题一致性必须按骨架分组 | v2.3 的 `TITLE_DRIFT` 要求全部内容页同 y，直接惩罚 54pt editorial 与 28pt ledger 的刻意对比 | D | 只解决“同骨架内应一致、跨骨架可不同”，不判断对比是否好看 |
| 网格是节目，不是模板 | Gerstner：网格是比例调节器，“最大服从规则、最大可变”；Capital 的 mobile grid 一页分 1–6 栏 [S52] | A | 原书 1964；这里只借用“一系统多状态”的原则 |
| 节奏来自模块尺寸 | 复合网格 2+3 / 3+4 / 4+6 用模块大小控制阅读速度 [S54] | B | 杂志语境；deck 上只保留“大小模块交替” |
| 每种网格都有失效模式 | 栏网格→单调栏；模块网格→等分盒子 [S55] | B | 编辑设计评论，不是实验数据 |
| 每页同骨架是节奏失败的标准案例 | Baumann 以“每张 slide 同一 layout”作为 poor rhythm 的示例 [S56] | C |  practitioner 文章，仅作三角验证 |
| 5 个新页型能把 42 页压到 17 个骨架 | v2.4.0 验收：29%→40% 唯一率，第 2 页主导率 43%→14% | D | 6 页 × 7 行业，仍非随机样本 |
| 两两骨架重合 50% 是这套语汇下的常态 | 19 对 deck 中 6 对为 50%，均为共享 3 个页型但顺序不同 | D | 阈值 50% 是工程设定，不是审美定律 |

## v2.5.0 — 排版语气、溢出与字号下限

| 结论 | 证据 | 等级 | 边界 |
|---|---|---|---|
| 本地渲染不溢出，不代表目标机不溢出 | deck 用 Noto 三族；用户 Windows 缺字体；PowerPoint 替换字体后换行与行高改变 [S63][S64] | A | 字体替换幅度因字体对而异；6% 宽度余量是工程值 |
| PowerPoint AutoFit 只对占位符生效 | Microsoft 支持文档：正文占位符可“split body text between two slides”；社区答复确认手绘文本框不参与 AutoFit [S61][S62] | A | 标题占位符可自动缩小约 4 pt，手绘文本框不会 |
| 5% 页宽是外边距硬下限 | 13.33 in × 5% = 0.667 in；多份版式指南重复该值 [S58][S59] | B | 本 skill 取 0.62 in 作为审计容差，视觉建议仍按 0.67 in |
| 8H 法则：最小字高 ≥ 屏高 1/50 | 7.5 in 屏高 → 0.15 in ≈ 10.8 pt [S71] | B | 现场观看距离越远，下限越高；投影场景按 14 pt 起 |
| 屏幕正文 18 pt 是无障碍建议值 | Microsoft accessibility guidance [S72] | B | 文档型 deck 可降到 12 pt，但需保证对比度与行距 |
| 表格投影上限 6–8 行 × 4–5 列 | WPS 排版技巧与演示文稿规范 [S65][S66] | C | 超过即拆页或移入附录；不是“绝对不能”，是“投影不可读” |
| 三线表：顶线 + 表头细线 + 底线，无竖线 | 国家新闻出版行业标准 PDF 与高校学报排版规范 [S67][S68] | A/B | 学术/公文语境；商业 deck 可再简化到两条线 |
| 数字列右对齐、小数位对齐 | 出版排版规范与 Tufte 表格原则 [S67][S69][S70] | B | 文本列仍左对齐；单位放表头或列尾 |
| 图表主刻度 5–7 个，空间不足降到 2–4 | Morningstar 数据可视化规范、标签避让实践 [S80][S81] | B | 类目轴同理；超过 9 类目应换图型或聚合 |
| 轴标签最多 8 个，且不旋转 | 欧盟数据可视化指南 [S82] | B | 旋转标签可读性下降；宁可隔位显示或换横向条形图 |
| 单位与格式必须统一 | Syncfusion 图表设计清单 [S83] | B | 混用 % / 小数 / 千分位会被读成不同量纲 |
| 版面率与跳跃率是语气的两个轴 | 版面率高=信息密集、低=安静高级；跳跃率=元素尺寸对比 [S77][S78][S79] | C | 来自平面设计教材与评论，不是眼动实验 |
| 一份 deck 只用一条字阶比例 | 1.125 / 1.25 / 1.333 / 1.414 / 1.5，模块化字阶实践 [S75][S76] | B | 中文还要叠加行高（字号 + 行距）[S73]；WCAG 长文本 1.5 倍行距 [S74] |
| 七套 voice 能把 42 页压到 25 个骨架 | v2.5.0 验收：40%→60%，最大份额 7%，7 种 voice 互异 | D | 6 页 × 7 行业；voice 是参数组合，不是七套模板 |
| 溢出防线必须进构建与审计两侧 | `fitFontSize` 字符宽度模型 + `.fit.json` + `audit_fit.py`；7 份 deck fit 100 | D | 字符宽度表是近似；真实字体 metrics 仍可能差 1–2% |
