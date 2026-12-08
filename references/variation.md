# 变化层：为什么 deck 会长得一样，以及怎么让它不一样

> 本文只做**功能与设计层面的归纳蒸馏**。没有复制、改写任何受版权保护的模板、主题文件、提示词或代码；引用的公开来源都标了 URL、许可与我判断的可信度。许可条款会变，落地前再看一眼源站。

---

## 1. 同质化从哪来（量化取证，不是印象）

v2.5.2 的 7 份跨行业 deck（42 页）用当前量具重测：

| 指标 | v2.5.2 | v2.6 | 门槛 |
|---|---|---|---|
| 唯一粗骨架 | 25（60%） | 28（67%） | — |
| 细粒度指纹 | 29（69%） | 36（86%） | — |
| 刚性页面组（同骨架且几何完全相同） | 3/19 = **16%** | 0/14 = **0%** | ≤10% |
| 跨 deck 结论 | **FAIL** | **PASS** | — |

成因有三条，都在代码里能指到具体位置：

1. **每个页型是一块刚性模板。** `build_deck.js` 里 bullets / detail / two-column / memo / metrics / chart / table / matrix / ledger / timeline / contents 的 x、w、colW、labelW、lineY 全是常量；`theme.voice` 只改页边距和字体，不改骨架。于是"换 voice"换不出第二张页面。
2. **`variant` 旋钮太稀疏。** SKILL 的 Tier 2 写了"别默认 50/50，用 5:7 / 4:8"，但 spec 里没有任何字段能表达比例——规则与实现脱节。
3. **量具自己有盲区。** `page_signature.py` 的粗 key 只有 `title_zone|columns|path|devices`，比例、字号层级、对齐、间距节奏、底色、纹理、装饰全不进指纹。所以"多样性审计全绿"和肉眼同质化可以同时成立。

> 这也是为什么本轮先改量具再改生成：`audit_diversity.py` 新增 `same_geometry()` / `rigidity()`，把"同骨架且几何完全相同"判成刚性页面组（high）。旧 deck 立刻被抓出来，新代码才谈得上通过。

---

## 2. 公开来源与分级

可信度：**A** = 同行评议或官方文档；**B** = 预印本 / 官方仓库元数据；**C** = 二手报道，只作线索。
可用性：**可用** = 可借鉴机制（不取代码）；**只读** = 记录存在，不参考实现；**不可用** = 许可不允许。

### 2.1 学术与方法（都用其结论，不复现其指标）

| 来源 | 关键事实（原文口径） | 可信度 | 我怎么用 |
|---|---|---|---|
| [DeepPresenter, arXiv:2602.22839](https://arxiv.org/abs/2602.22839) | 多样性 = DINOv2 特征相似矩阵的 Vendi Score。实测：Gamma 0.52；PPTAgent 0.19–0.35；KCTV 0.21–0.27；DeepPresenter 0.53–0.79（最好 0.79）。作者结论：固定模板把视觉变化锁死 | A（arXiv + 中科院软件所开源，128 个保留任务 + 32 份人工评测） | 支撑"模板化 = 多样性天花板"。**不复现**该指标（需视觉特征模型），改用几何指纹 |
| [DeepSlides / Design First, Code Later, arXiv:2605.26451](https://arxiv.org/abs/2605.26451)（[ACL Findings 2026](https://aclanthology.org/2026.findings-acl.1524.pdf)） | 明确把 inter-page coherence 与 inter-page diversity 拆成两个目标；全局风格 + **逐页 layout 指令**（例："horizontal blocks"）；页面分 functional / content 两类；VLM 评分写明单块内容版式会被扣分 | A | 直接映射：deck 级 `meta.variation` + 页面级 `composition` / `detail` / `ground` |
| [SlideGen, arXiv:2512.04529](https://arxiv.org/abs/2512.04529) | 19 个版式模板；固定槽位是为了防重叠 + 保持可编辑；GAD = 面积占用对目标 τ 的偏离 + 有效区域数的凹二次偏好（峰值 M\*）+ 最小面积门限 a_min | A | 启发 `audit_composition.py` 的 `occupied_cells()` / `effective_regions()` / `ink_ratio`。我保留"页型 + 参数轴"而不是固定槽位 |
| [AeSlides, arXiv:2604.22840](https://arxiv.org/abs/2604.22840)（[项目页](https://ympan0508.github.io/aeslides/)） | 四个可验证指标（宽高比、过度留白、元素碰撞、视觉失衡）；宽高比合规 36%→85%，留白 −44%、碰撞 −43%、失衡 −28%，人工评分 3.31→3.56。**KL 消融：去掉 KL 约束后奖励更高，但策略熵骤降，只剩最保守的版式，"degenerates into a template-based generation process"** | A | 这是本轮最重要的一条约束：`regions` / `ink_ratio` **只报不罚**。只追求审计全绿会把版式推向保守 |
| [LayoutGPT, NeurIPS 2023](https://openreview.net/forum?id=Xu8aG5Q8M3)（[arXiv:2305.15393](https://arxiv.org/abs/2305.15393)） | 用 CSS 风格样式表（属性名 + 值）比裸坐标序列更能激发 LLM 的空间推理（消融 Table 3） | A | spec 用**具名比例**（`ratio: "5:7"`、`align`、`gutter`）而不是坐标 |

### 2.2 机制先例

| 来源 | 关键事实 | 可信度 | 我怎么用 |
|---|---|---|---|
| [Marpit / Marp directives](https://marpit.marp.app/directives) | 全局 front-matter 指令 + **局部指令**：带下划线的 `_class` / `_backgroundColor` / `_color` / `_paginate` 只作用于当前页，不带下划线的作用于本页及后续页 | A（官方文档） | variation 的解析优先级就是这套模型：页面显式 > deck 默认 > 种子循环 |
| [frontend-slides](https://github.com/zarazhangrui/frontend-slides) | MIT（[OpenDesign 2026-09-14 核验 LICENSE](https://open-design.ai/es/skills/frontend-slides/)）。做法：先渲染 3 套风格预览让用户选，并要求三套预览"必须真的不同" | B | 借鉴"先给差异预览再定稿"的流程；**不取**其模板、主题文件或代码 |

### 2.3 生态与许可（只记录，不参考实现）

| 项目 | 许可 | 状态 |
|---|---|---|
| [hugohe3/ppt-master](https://github.com/hugohe3/ppt-master) | MIT（GitHub API `license.spdx_id = MIT`，82,266★ / 6,380 fork，2026-12-05 查） | **可用**。本轮未读取其代码，仅记录定位：文档 → 原生 pptx 的 agent 工作流 |
| [presenton/presenton](https://github.com/presenton/presenton) | Apache-2.0（官网与第三方一致，约 12k★） | **可用**。仅作生态定位 |
| [op7418/guizang-ppt-skill](https://github.com/op7418/guizang-ppt-skill) | AGPL-3.0（约 22k★） | **不可用**。强 copyleft，改写会传染；只记录"存在 editorial / Swiss 两种版式取向" |
| [chuspeeism/dashiAI-ppt-skill](https://github.com/chuspeeism/dashiAI-ppt-skill)（npm `dashi-ppt-skill`） | AGPL-3.0-only；npm README 另称内置 `html-deck-to-pptx` 导出引擎为**专有许可** | **不可用** |
| [anthropics/skills](https://github.com/anthropics/skills) 的 `skills/pptx` | README 写明文档类 skill（docx / pdf / pptx / xlsx）"are also open source (Apache 2.0)"；但仓库级 GitHub API `license` 字段为 `null`，以各 skill 目录内许可文件为准 | **只读**。本轮未读取其 SKILL.md 与代码 |

> **更正一条旧笔记**：早期工作记录里写"Anthropic pptx skill 为专有许可、禁止衍生"，与当前仓库 README 不符（现为 Apache-2.0）。结论不受影响——本轮仍然没有读它，蒸馏保持独立。

### 2.4 本轮未复核 / 未采用

Beautiful.ai "300+ Smart Slides 版式"（未找到一手来源）、PPTAgent 仓库许可（PyPI 页未给 SPDX）、Excalidraw slides skill 许可、McKinsey PPT Design System、Gamma 内部技术细节。**这些都不进规则。**

素材许可（Unsplash / Pexels / Pixabay / Wikimedia / The Met / Smithsonian / NASA / Openverse）已在 `references/asset-sources.md` 逐条写明，本轮未改动；`audit_assets.py` 只检查 spec 里是否声明了来源、许可、署名与 AI 披露，不替代人工核对。

---

## 3. 五条轴与实现

命名冲突：`layout` 与 `surface` 在 spec 里已被占用，变化层用 **`composition` / `detail` / `ground`**。

| 轴 | 字段 | 取值 | 作用 |
|---|---|---|---|
| 叙事结构 | `meta.arc` | `problem-solution` / `chronicle` / `thesis-evidence` / `contrast` / `zoom-in` / `catalogue` | `plan_sequence.py` 按 beats 走页型；`arc_violations()` 校验声明的弧在页序里读得出来；batch 检查"过半 deck 同弧"即 FAIL |
| 版式布局 | `composition` | `ratio`（5:7 / 4:8 / 3:7 / 5:9）、`align`、`titleZone`、`gutter`（0.34 / 0.48 / 0.66）、`anchor` | 左右分栏比例、标题区、对齐与锚点 |
| 视觉风格 | `ground` + 既有 `theme` | neutral ramp 上的 `plain` / `tint-band` / `field-left` / `field-right` / `split-band` / `dot-field` | 底色与纹理 |
| 素材策略 | `imageBrief.sourceType` / `license` / `credit` / `disclosure` / `alt` | — | `audit_assets.py` 按页型映射素材类，跨 deck 查配方撞车 |
| 细节变化 | `detail` | `numbering`（num / dash / dot / none / roman）、`divider`（rule / gap / tint / none）、`ornament` | 编号、分隔、装饰 |

**解析优先级**（Marp 模型）：页面显式字段 > `meta.variation` deck 默认 > 由 deck seed 决定的确定性循环（`cyclePick` = 种子 Fisher–Yates 排列按 contentIndex 取模）。同一 spec 永远得到同一结果，相邻页不重复。

**自动集合刻意避开审计雷区**：自动 ratio 只有 5:7 / 4:8 / 3:7 / 5:9（避开 `audit_layout` 的 0.42–0.58 等宽带）；自动 numbering 去掉 `num`；自动 ornament 去掉 `edge-bar`，且装饰约每三页才出现一次；ground 一律取 neutral ramp。

**冻结**：`meta.variation: false | "off"` 关掉整层，行为退回 v2.5.2。旧 deck 就是靠它才被 `RIGID_TEMPLATE` 抓到（回归里有这条断言）。

---

## 4. 量具

| 脚本 | 新增 |
|---|---|
| `page_signature.py` | `fine()` / `fine_key()`（比例 2% 精度、字号桶、主导对齐、节奏行数、装饰桶）、`geometry_vector()`（归一化文本块几何，剔除 footer / folio / kicker） |
| `audit_diversity.py` | `same_geometry()`、`rigidity()`、`RIGID_PAIR_MAX=0.10`、`GEOMETRY_TOLERANCE=0.02`；findings `FINE_SKELETON_SHARE`（medium）、`RIGID_TEMPLATE`（high） |
| `audit_composition.py` | `occupied_cells()`（按墨迹框、跳过 <0.12in 细线、48×27 网格）、`effective_regions()`、slide 级 `regions` / `ink_ratio`；deck 级 `SINGLE_BLOCK_DECK` / `FRAGMENTED_DECK` **只报不罚** |
| `audit_assets.py` | 素材配方与授权：`ASSET_STARVED` / `ASSET_MONOTONY` / `ASSET_RECIPE_COLLISION` / `LICENCE_MISSING` / `AI_UNDISCLOSED` / `PLACEHOLDER_SHIPPED` / `ALT_MISSING` |

---

## 5. 验证数据

**既有 7 份跨行业 deck（42 页）**：见 §1 表格。v2.5.2 旧包归档在 `reports/advertising-aesthetics/validation/decks-v2.5.2/`，用同一把尺重测仍是 FAIL。八项审计全 PASS（03 有一处 `ASSET_MONOTONY` WARN，不阻断）。

**新 6 份主题 deck（36 页）**，`reports/variation-validation/`：

- 唯一粗骨架 25（69%）、细粒度 32（89%）、刚性 1/18 = 6% → **PASS**
- planner batch：第 2 页六种页型互不重复；六条叙事弧各用一次
- 素材配方无撞车；01 有一处 `ASSET_MONOTONY`（该 deck 全是文字 + 表格 + 线稿，如实报出）
- 八项审计：01 assets WARN，其余全 PASS
- 回归 **135/135**

验证过程中暴露并修掉的构建器缺陷（都补了回归）：cover-type 副标题与 meta 框重叠、statement 标题压正文列、metrics 次列越界与数值框压标签、页码与页脚重叠（新增 `folioBox()` 通用避让）、linework 标题压 kicker 与标签框溢出、`snapUp()` 吃掉 0.03in 间隙、**tint 分隔板画在文字之上把整列盖住**、**section 页角标被一个并不存在的页码预留位挤成 0.3in**。

---

## 6. 已知边界

- 变化层只在**已支持的页型**上生效；新增页型仍要手写 renderer。
- 自动 ratio 刻意避开了等宽带，所以"故意要 50/50"的页面必须显式写 `composition.ratio`（schema 允许 `1:1`），并接受 `audit_layout` 的等宽提示。
- `RIGID_TEMPLATE` 判的是"几何完全相同"，抓不到"几何不同但气质相同"。这一层仍然只能靠人眼看渲染图。
- `audit_assets.py` 读的是 pptx 里真实存在的 media / chart / table / 形状，matrix 用形状拼成，所以必须同时传 spec 才能正确归类。
