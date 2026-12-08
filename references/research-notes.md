# 调研笔记：广告 deck 语法 × 反 AI 味方法

> 调研日期：2026-12-03 / 2026-12-04。
> 目的：为 `ppt-aesthetic` v1.1 / v1.2 找“可迁移的版式语法”“可执行的去 AI 味规则”和“可操作的审美提升方法”，不是找模板。
> 原则：只读公开页面/仓库的结构与方法；不下载、不复制、不再分发任何模板、图片、文案或代码。

---

## 1. 方法

1. **样本选择**
   - GitHub：2025–2026 年出现的 anti-AI-slop / design-direction / slide-agent 项目，优先有 README、规则文件、可运行脚本或明确 license 的仓库。
   - 广告 deck：公开的 agency capabilities deck、creative pitch deck、design studio 案例页的版式拆解，优先有结构分析而非只展示成品图的页面。
2. **筛选标准**
   - 是否给出**可执行规则**（不是“要高级/要大气”）。
   - 是否能说明**为什么**（设计默认值、认知负荷、阅读路径）。
   - 是否有**明确许可**；没有 license 的仓库只做概念参考，不复制。
3. **落地标准**
   - 能写成 `direction` 字段、页面类型、审计规则或生成器参数。
   - 不能用“感觉”落地的不收。

---

## 2. GitHub 反 AI 味项目

| 项目 | 许可 | 核心方法 | 本 skill 借鉴了什么 | 没有复制什么 |
|---|---|---|---|---|
| `pbakaus/impeccable` | Apache-2.0 | 把 anti-slop 做成设计 skill：先定方向，再禁止默认值 | “direction first”、禁止无理由装饰 | 代码、规则文本、示例 |
| `Nutlope/hallmark` | MIT | 反 AI-slop 设计 skill + deterministic slop lint | “可检测的默认值”思路、lint 与人工评审分工 | 代码、规则文本 |
| `miqdadbadjuber/anti-slop` | MIT | UI 模板化模式分类（卡片、渐变、居中 hero 等） | 三栏等宽、卡片墙、渐变等检测项 | 代码、规则文本 |
| `Gesso-Build/skills` | MIT | 73 条 deterministic anti-slop guards | “guard 分类 + 严重度”结构 | 代码、规则文本 |
| `mocasus/unprompted` | MIT | 25 条 design-gate 规则 | Gate 0–7 的质量门结构 | 代码、规则文本 |
| `funboy322/avoid-ai-design` | MIT | AI-tells catalog：颜色、字体、布局、文案 | 二阶默认（奶油+陶土、近黑+荧光绿） | 文本、示例 |
| `huzjie/deckforge` | MIT | slide-deck agent：内容→版式→渲染→评审 | “生成后必须渲染再看”的闭环 | 代码、模板 |
| `superdesigndev/superdesign-skill` | MIT | design direction / anti-default 工作流 | 方向先于视觉、变体探索 | 代码、文本 |

**结论：** 这些项目没有一个是“PPT 专用”的，但它们的共同点非常适合 PPT：

- 先定方向，再选组件；
- 默认值是敌人；
- 规则要可检测，不能只写“要好看”；
- 生成后必须看渲染结果，不能只看 JSON/HTML。

---

## 3. 广告/创意 deck 的公开版式分析

| 样本 | 观察到的语法 | 映射到本 skill |
|---|---|---|
| Zapion（advertising agency deck examples） | 大主张 + 小元信息；案例页先给结果再讲过程 | `poster` + `editorial`；案例语法写进 `agency-deck-patterns.md` |
| Mindset（creative agency deck design） | 明暗节奏；每个案例一个强调色；版式语法固定 | `poster` 的 `tone`；`metrics` 的 `asymmetric`；案例色规则 |
| PIXELS（ad agency pitch deck teardown） | 少字、大图、一个观点；用页码/索引做 wayfinding | 大标题 + 小页码；`timeline` 的真实时间 |
| X8 Media（capabilities deck） | 能力不是列表，是“问题→方法→证据” | `editorial` 的左主张右证据 |
| PaneFlow（creative agency presentation） | 不对称网格、出血图、留白 | `poster` 的全幅色块；`editorial` 的不对称分栏 |
| OKAD（agency deck case study） | 封面/章节/案例/收尾的节奏；一个 signature | `direction.signature`；3–5 次重复 |

**结论：** 广告 deck 的核心不是“酷”，是**用极少的字建立主张，再用证据和节奏让人相信**。大字号、留白、明暗对比只是手段；没有主张和证据，手段会变成另一种模板。

---

## 4. 最值得优先参考的 5 个方向

1. **Direction before layout**（impeccable / superdesign）
   - 先写 concept / material / signature / type voice / palette logic / rhythm / banned。
   - 这是本 skill v1.1 的 Gate 0。

2. **Deterministic anti-slop guards**（hallmark / Gesso）
   - 把“AI 味”拆成可检测项：渐变、三栏等宽、幽灵数字、全大写标签、重复骨架。
   - 这是 `audit_style.py` 的来源；但规则文本与代码全部重写。

3. **Second-order defaults**（avoid-ai-design）
   - 不只禁紫蓝渐变，还要禁“奶油+陶土”“近黑+荧光绿”“衬线+米色”“全大写小标签”。
   - 这些是“看起来像设计师做的”但仍然是默认值的组合。

4. **Agency deck rhythm**（Zapion / Mindset / PIXELS / X8 / PaneFlow / OKAD）
   - 大主张 + 小元信息；深/浅/强调页节奏；案例语法；一个 signature。
   - 这是 `poster` / `editorial` / `timeline` 与 `agency-deck.example.json` 的来源。

5. **Render → inspect → fix**（deckforge / PPTAgent）
   - 生成后必须渲染成图，逐页看；脚本只做地雷探测。
   - 这是 Mode A 的第 6–8 步与 Gate 7/8 的人工评审。

6. **Aesthetic elevation**（编辑设计 / 瑞士网格 / 广告版式 / 获奖案例结构）
   - 反 AI 味只是下限；上限来自层级、张力、工艺，以及“这个 deck 为什么只能长这样”。
   - 这是 `aesthetic-elevation.md` 的来源；只提炼关系与数值，不复制版式、图片、文案。

---

## 5. 明确不做的事

- 不把“广告 deck 风格”做成唯一默认。`night-pace` 只是一个示例；下一份 deck 应该从新的材料表长出来。
- 不复制任何 agency deck 的版式、图片、文案、模板文件。
- 不把 anti-slop 仓库的规则文本/代码打包进本 skill。
- 不承诺“AI 味 0 分 = 好看”。它只代表没有命中当前规则集。
- 不承诺“构图 100 分 = 好看”。构图审计只测量几何/字号代理，不判断叙事、品牌真实性和图片内容。
- 不用“高级/大气/简约”作为设计方向；这些词不能指导任何具体动作。
- 不把“不对称/大留白/宋体”当成新的万能公式；没有主题理由，它们只是二阶默认。

---

## 6. 参考链接

- https://github.com/pbakaus/impeccable
- https://github.com/Nutlope/hallmark
- https://github.com/miqdadbadjuber/anti-slop
- https://github.com/Gesso-Build/skills
- https://github.com/mocasus/unprompted
- https://github.com/funboy322/avoid-ai-design
- https://github.com/huzjie/deckforge
- https://github.com/superdesigndev/superdesign-skill
- https://www.zapion.com/blogs/advertising-agency-deck-examples
- https://mindsetagency.com/creative-agency-deck-design/
- https://www.pixelswithin.com/post/ad-agency-pitch-deck-design-that-wins-clients
- https://x8media.com/advertising-agency-capabilities-deck/
- https://paneflow.com/creative-agency-presentation-examples/
- https://www.okad.fr/en/portfolio/advertising-agency-deck-design/

---

## 7. v1.3：图片型 deck 与动效（2026-12-04）

### 7.1 GitHub 上的四条可迁移路线

| 路线 | 代表 | 许可证 | 可迁移 | 不复制 |
|---|---|---|---|---|
| 全页图片生成（image-first） | `ningzimu/codex-ppt-skill` | MIT | 大纲→统一风格→生图后端→1 张样张→全量→逐页 QA→组装；gated workflow | 提示词、脚本、样式、生成图 |
| 参考图→Design DNA | `dakjdakd/PPT-Design-DNA` | Apache-2.0 | 参考图只提供风格证据；先确认 Mood/Composition/Visual/Content Strategy/Presentation，再做 deck | HTML/CSS/模板/示例图/Profile 文本 |
| 原生 PPTX 动画/转场 | `CodeHalwell/power-pptx` | MIT | 原生转场 API；`DesignTokens`/QA/lint 思路 | 不直接用 entrance API 做交付（上游标注 experimental，播放会先低透明度再突现） |
| slides-as-code + QA | `sebyx07/power-point-factory` | MIT | 机器可验证的 deck + 第二模型评审的质量门 | 示例 deck/代码 |

其他：
- `pipipi-pikachu/PPTist`（AGPL-3.0）：元素动画、转场、PPTX 导出；**只读思路，不复制代码**。
- `@ejsink/pptxgenjs`（MIT）：只加 slide transitions；`@jsamuel1/pptxgenjs`（MIT）声称 transitions + entrance；`@bapunhansdah/pptxgenjs` 声称 full animation；均未在本项目实测，不替换主依赖。

### 7.2 获奖/参赛 deck 的图片与动效语法

- Presented / Magnolia：从品牌资产开始；logo 文字与图形分离；花瓣母题在封面动；深色黑板底+浅色字；大量留白；产品图轻阴影/半透明形状；divider fly-in + fade。**动画少，但母题连贯。**
- Liégeois / The Special Event Company：fully animated capabilities deck；两段式 `What We Do / How We Do It`；photo-led layouts；服务支柱 grid；process visuals；动画服务“能量与专业感”。
- Jennifer Anderson / Genie IPA：视觉叙事跟演讲节奏；bold typography + contrast；数据密集页留呼吸；strategic transitions 不抢内容。
- The Unspoken Pitch / Stork：一个主张、大量呼吸；从 text-heavy 改成“one idea + visual”；self-running story；明确“100% Made in PowerPoint”。
- Presentation Guild / Orlagh Finegan：3D 模型 + 复制/缩放/旋转 + 三页 Morph；Morph 可做物体变形/循环，但会轻微 glitch，必须实机预览。

### 7.3 动效规则（公开方法蒸馏）

- 一个 deck 1–2 种 animation style；转场统一；优先 fade/appear/wipe。
- builds 0.3–0.5s；graphic 0.4–0.6s；transitions 0.5–0.8s；stagger 0.2–0.5s；大 reveal 后 hold 1.5–2.5s。
- travel 约画布 4–8%；一次只让一个东西动；先设计 still，再加 motion。
- Morph：复制 slide、相同对象身份、`!!Name` 强制 1:1 映射；Effect Options 可选 Objects/Words/Characters；不适合装饰。
- 最终在真实投影/设备上预览；LibreOffice ≠ PowerPoint。

### 7.4 本 skill 的取舍

- 默认做 **原生图片封面 + 可编辑文字**，不做整页图片 deck；客户要改字时，整页图片是返工陷阱。
- 图片页必须有 `imageBrief`；AI 图必须是 `ai-concept` + `disclosure` + `notEvidence`。
- 动效只交付 **storyboard + 审计**；原生转场可选写入；原生 entrance 不承诺。
- 不复制任何第三方代码/模板/图片/文案；demo 图是本次 AI 生成的概念图，明确标注非真实。

### 7.5 真实照片验证

- 用 NASA Earth Observatory / Suomi NPP VIIRS 的公共领域卫星图做 1 页封面：`demo/archive/examples/real-photo-cover.example.json`。
- `sourceType: public-domain` + license + credit + sourceUrl；图片审计 100/100，几何 100/100。
- 这张图不是 AI 生成，证明管线能接真实照片；NASA 不背书，不得使用 NASA 标识。
- 图片：https://images.nasa.gov/details/GSFC_20171208_Archive_e001637

### 7.6 链接

- https://github.com/ningzimu/codex-ppt-skill
- https://github.com/dakjdakd/PPT-Design-DNA
- https://github.com/sebyx07/power-point-factory
- https://github.com/CodeHalwell/power-pptx
- https://pypi.org/project/power-pptx/2.14.0/
- https://github.com/pipipi-pikachu/PPTist
- https://presented.co.uk/award-winning-presentation-design/
- https://www.liegeoisdesigns.com/portfolio/the-special-event-company-20-b7a3c
- https://www.jenniferandersondesign.com/portfolio/genie-ipa-presentation-deck
- https://www.theunspokenpitch.com/stork
- https://presentationguild.org/playing-powerpoint-st-paddy039s-day-orlagh-finegan/
- https://support.microsoft.com/zh-CN/PowerPoint/morph-transition-tips-and-tricks
- https://www.brightcarbon.com/wp/wp-content/uploads/2025/05/BrightCarbon-Visual-Storytelling-With-Animation-Summary-ATD-2025.pdf


---

## 8. v1.4：获奖 deck 配色/排版量化（2026-12-04）

### 8.1 方法

- 读取 5 个公开作品页/案例页：Magnolia（Presentation Guild 比赛）、Liégeois / The Special Event Company、Stork（The Unspoken Pitch）、Genie IPA（Jennifer Anderson）、Orlagh Finegan（Presentation Guild）。
- 下载作品渲染图到 `demo/tmp-ref/`，用 Pillow median-cut 取主色/面积，用像素 bbox 量文字块与视觉块；参考图只在本地分析，不打包、不上传。
- 关键限制：作品页是**渲染图**，不是原始 deck 文件；比例是证据，不是模板。颜色面积是像素级近似，不是品牌规范。

### 8.2 证据摘要

| 案例 | 颜色证据 | 版式证据 | 可迁移结论 |
|---|---|---|---|
| Magnolia | 深板岩约 70%，粉笔白 22%，旧金 3.3%，产品珊瑚/青柠各 <2% | 左产品岛 37% / 中 ampersand 7% / 右产品岛 36%；标题右上，左上留空 | 第二个彩色家族可以由产品/材料提供；双岛要有铰链 |
| Liégeois | 近黑绿 ground，白字，红色 section 约 2%；照片蓝/紫约 38% | 5×2 共 10 格；每格约 20% 宽 × 34.2% 高；上下照片带 | 照片色不是品牌色；模块网格不是卡片墙 |
| Stork | 精确 hex：`#F7F1EB` / `#FFD9C2` / `#1C1108` / `#3A2212` / `#F36325` / `#E0641F` | 文字 41.1% / 视觉 48.0% / 间隙 5.7%（约 5:6）；标题一个短语变橙 | 暖纸 + 近黑 + 一个橙 + 一个桃色 tint 就够；不要 50/50 |
| Genie IPA | 无可靠 hex；bold type + contrast | 问题 → AI divide → 角色；数据页 breathing room；layout shifts | 节奏是版面属性，不是动画属性 |
| Orlagh | 无 palette 证据 | 3 页 Morph → MP4；3D glitch | Morph 必须目标机实播；不能凭预览承诺 |

### 8.3 由证据得到的规则

- 颜色四层：ground 55–70%、ink 15–25%、material 8–15%、signal 2–5%；照片独立。
- 两个彩色家族稳定；第三个只能是 tint 或材料色；第四个是 drift。
- 浅色/深色节奏 30–50%；整页彩色 ground 1–2 个 moment。
- 分栏 5:7 / 4:8 / 7:5 / 5:6；50/50 只用于真对比。
- 8–10 条证据用 5×2 网格，文字格与图像格交替。
- 双岛对比用 37/7/36 + 铰链；标题避开产品。
- 标题只给一个关键词上色；不是整句换色。
- 一张图 <12% 页面时，要么放大成证据，要么删掉。

### 8.4 本 skill 的取舍

- 新增 `palettes/archive-warm.json`，是**原创**暖纸/牛血/鼠尾草/旧金体系；不是从 Stork 复制 hex，也不声称是任何品牌的官方色。
- 新增 `audit_color.py` 与 `audit_layout.py`：一个量面积/家族/colour-field，一个量边距/title zone/栏宽/图片/网格；两者都是启发式，不替代人看渲染图。
- 不做“获奖模板复刻”；不打包参考图；不复制文案、版式文件、字体、品牌资产。
- v1.4 demo 曾用虚构品牌“Atelier North”作版式实验（6 页，颜色架构 100/100、版式 100/100、构图 99/100）。v1.9 起所有随包示例改用可核验数据，避免把虚构数字带进交付物。

### 8.5 链接

- https://presentationguild.org/contest-2-magnolia-makeover/
- https://www.liegeoisdesigns.com/portfolio/the-special-event-company-20-b7a3c
- https://www.theunspokenpitch.com/stork
- https://www.jenniferandersondesign.com/portfolio/genie-ipa-presentation-deck
- https://presentationguild.org/playing-powerpoint-st-paddy039s-day-orlagh-finegan/

---

## 9. v1.5：线条与原生图表（2026-12-04）

### 9.1 调研问题

1. PPT 里能不能用原生形状画线、曲线、箭头，而不是贴一张线条图？
2. 饼图、环图、柱状/直方图、折线图能不能是原生可编辑图表，并带来源、单位、直接标签、参考线和标注？
3. GitHub / 官方文档 / 设计文章里，哪些方法能落地，哪些只是视觉参考？

### 9.2 技术事实

| 问题 | 事实 | 来源 |
|---|---|---|
| 原生图表 | PptxGenJS `slide.addChart(pres.ChartType.*, data, opts)` 支持 `bar / line / pie / doughnut` 等；图表内嵌 Excel 数据，可“编辑数据” | PptxGenJS charts 文档 |
| 图表选项 | `showLegend` / `legendPos` / `showValue` / `showPercent` / `dataLabelPosition` / `dataLabelFormatCode` / `barDir` / `holeSize` / `gridLine` 等 | 同上 |
| 原生线段 | `addShape(pres.ShapeType.line, { line: { color, width, dashType, beginArrowType, endArrowType, transparency } })` | PptxGenJS shapes 文档 |
| 原生曲线 | `ShapeType.custGeom` + `points`；点类型含直线、二次/三次贝塞尔、圆弧；可生成一个可编辑 freeform | DeepWiki shapes / custom geometry |
| python-pptx 备选 | `shapes.add_chart(XL_CHART_TYPE.PIE/BAR/LINE, ...)`；饼图只有一个系列 | python-pptx charts 文档 |
| 许可 | PptxGenJS MIT；python-pptx MIT | 仓库 LICENSE |

### 9.3 设计方法

- **线的功能分类**：规则线（分隔/秩序）、路径线（带路）、括线/括号（归组）、引线（把标注接到数据点）、基准线/阈值线（目标/参考）、网格线（只保留必要刻度）、包围线（把一组元素圈成语义单元）。不是“加更多线”，而是每条线回答一个问题。
- **直接标注优先于图例**：vocab.design 把 callout / highlighted span / rule 分成三种注释形式；Presenti 强调“标注要回答图表本来没回答的问题”；Poesius 把 callout 视为图表内的“headline within the headline”。
- **引线要短、直、不交叉**：arXiv 的访谈研究建议文字尽量贴近目标；必须拉开时用短引线；引线要视觉上区别于数据线；一组相关元素可以轻包围 + 一个内部标注，而不是画很多条线。
- **参考线标签放端部**：Graphtelling 的 annotation 指南明确“不要重复坐标轴已给的数”；参考线用于“跟什么比”，不是装饰。
- **图表选择**：饼/环 ≤5 类、单系列、正值；柱状从 0 开始、直接标值、突出一个柱；直方图等宽分箱、柱间无 gap；折线 ≤3 系列、标端点/拐点。
- **一图一个最强 callout**：超过 2–3 条标注，读者开始读线不读图；不要每个点都标。

### 9.4 本 skill 的落地

- `scripts/build_deck.js` 新增 `linework` 页面、`addCurve()`（custGeom + 三次贝塞尔）、`addDot()`、增强 `addLine()` 的虚线/箭头/透明度。
- `renderChart()` 重写：原生图表、单系列单色、直接标签、图例位置、参考线、数据点标注、环图中心标签、来源/单位可编辑。
- 新增 `scripts/audit_chart.py`：原生图表类型、系列/类别、饼图单系列≤5、3D、数据标签、图例、来源/单位、值长度一致、图表面积。
- `audit_color.py` 增加数据层：原生图表/线条颜色单独报告，避免“95% neutral + 四色环图”被误判为 monochrome；只有原生图表页 ≥30% 且 ≥2 个色相家族时才抑制警告。
- demo：`demo/line-chart-craft.pptx`（5 页：封面 / route / 环图 / 柱图 / 折线）、`demo/chart-types-proof.pptx`（2 页：饼图 / 直方图）。
- 不复制 PptxGenJS 示例代码、PPTist（AGPL）代码、第三方模板/字体/图片；只调用 MIT 依赖并重写业务代码。

### 9.5 明确不承诺

- 覆盖层参考线/标注是按 16:9 校准的近似坐标；改了图例位置、轴标签宽度、画布比例后，必须在 PowerPoint 里重新确认。
- `audit_chart.py` 不判断数据真假、图表是否误导、标注是否压线；它只做 XML 层规则检查。
- 直方图不做自动分箱；调用方必须先把原始数据分箱，再传入 categories/values。
- 不承诺 LibreOffice 与 PowerPoint 的渲染完全一致；交付前以 PowerPoint 实机为准。

### 9.6 链接

- https://gitbrent.github.io/PptxGenJS/docs/api-charts.html
- https://gitbrent.github.io/PptxGenJS/docs/api-shapes.html
- https://deepwiki.com/gitbrent/PptxGenJS/3.3-shapes
- https://github.com/gitbrent/PptxGenJS/blob/master/LICENSE
- https://python-pptx.readthedocs.io/en/stable/user/charts.html
- https://presenti.ai/blog/annotate-charts-in-presentations/
- https://poesius.com/blog/annotation-techniques-consulting-charts
- https://graphtelling.com/blog/how-to-annotate-a-chart/
- https://vocab.design/chart-annotation
- https://arxiv.org/html/2604.07691v1
