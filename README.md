# PPT Aesthetic Skill v2.6.1

一个面向“审美可控”的 PPT 创作 skill：不是让模型直接写 HTML，而是把**内容结构、设计方向、构图张力、原生渲染、视觉审计**拆成五层，用规则和脚本把“好看”变成可执行、可检查、可复盘的动作。

当前版本 **v2.6.1**。完整变更历史见 [CHANGELOG.md](CHANGELOG.md)，这里只讲这一版在做什么。

- **变化层（`composition` / `detail` / `ground`）**：页型内部几何不再硬编码，拆成三条独立轴，优先级为「页面显式 > deck 默认 > seed 确定性循环」——同一 spec 永远同结果，相邻页不重复。13 份 deck 实测，刚性页面组从 16% 降到 0%。
- **叙事弧规划器**（`plan_sequence.py`）：六条弧（problem-solution / chronicle / thesis-evidence / contrast / zoom-in / catalogue），各带 beats / prefer / must / forbid；能校验「声明的弧在页序里读得出来」，批量出稿时拦住「过半 deck 同弧」。
- **素材与授权审计**（`audit_assets.py`）：查素材单调、配方撞车、缺授权、AI 图未披露、占位图出厂、缺 alt。
- **渲染溢出归属**（`audit_render.py`）：新增装饰线遮罩、连通域归属、邻居框归属三条规则，修掉「把相邻块墨迹算成本块溢出」的误报。
- **Windows 构建修复**：`build_deck.js` 不再写死 `python3`，改用按平台解析的 `PY`，避免主题补丁静默失败——配色退回默认、界面却仍显示「成功」。
- 回归 **135/135**，`bin doctor` 10/10。

> 默认商用友好：原创代码 MIT、原创文档 CC BY 4.0。**安装包内只有两类二进制资产**：一套 OFL 授权的 Archivo Black 字体（`fonts/`，许可文本随包）与两张程序生成的纹理（`assets/paper-tooth.jpg`、`assets/demo-texture.jpg`，无第三方权利）。**不包含** demo 成片、预览图、AI 图、NASA 图、肖像或任何图库素材——demo 只作为独立参考链接交付（见 `demo/README.md`）。
>
> 每个数字都必须能查回来：图表强制 `source` + `sourceUrl` + `retrieved` + `sourceType`，"虚构/示例/示意"会被审计判 high。规则见 `references/data-integrity.md`。逐项边界见 `LICENSES.md`，自检命令 `bin/pptx-aesthetic.js ip`。

---

## 它解决什么问题

大多数 AI PPT 有两个阶段的问题：

1. **一眼假**：渐变、玻璃拟态、三栏图标卡、幽灵数字、全大写小标签、每页同一骨架。
2. **干净但平庸**：去掉了模板 tell，却每页都“正确、平均、没有重点”；缩略图看不出节奏，合上 deck 记不住任何一页。

这个 skill 的做法：

1. **先写叙事骨架**：每页一个观点，标题是结论。
2. **再写设计方向**：concept / material / signature / type voice / palette logic / rhythm / banned。
3. **选构图配方**：Monolith、Editorial split、Index、Ledger、Timeline、Specimen、Case triptych、Dialectic、Data portrait、Pause。
4. **用原生 PPTX 渲染**：文本、形状、图表都可编辑。
5. **渲染成图后三重审计**：几何 + AI 味 + 构图；图片型 deck 再加图片预检，动效 deck 再加 storyboard 审计；最后仍由人看渲染图和实机播放。

---

## 目录

```text
ppt-aesthetic/
├── SKILL.md                     # skill 入口：何时用、流程、硬规则、质量门
├── README.md                    # 本文件
├── CHANGELOG.md                 # 完整版本历史
├── LICENSES.md                  # 商用许可与素材边界
├── references/
│   ├── design-principles.md     # 带数值阈值的设计原则
│   ├── anti-patterns.md         # 50 条通用反模式
│   ├── anti-ai-flavor.md        # 45 条 AI 默认值 + 7 步去 AI 味流程
│   ├── aesthetic-elevation.md   # 10 个构图配方 + 5 种张力 + 3 遍法 + 12 个自检
│   ├── agency-deck-patterns.md  # 广告/创意 deck 的 10 个语法 + 获奖案例结构
│   ├── award-visual-distillation.md # 获奖 deck 配色/排版量化蒸馏
│   ├── line-and-chart-craft.md  # 线条功能、图表语法、标注、PptxGenJS 映射
│   ├── award-visual-data.json   # hex、面积、bbox、比例原始测量
│   ├── research-notes.md        # 2026-12-03/04 调研：反 AI 味 + 广告 deck + 图片/动效
│   ├── deck-schemas.md          # 24 种页面类型（含 cover-type / memo / matrix / ledger / stage / panel / zine）、linework/chart 字段、图片变体与 JSON schema
│   ├── skill-audit-v2.2.md      # 全面审计：P0/P1 修复、剩余边界、复现命令
│   ├── skill-audit-v2.2.1.md    # 真实 deck 回归：6 个修复与验收
│   ├── font-portability.md      # 字体嵌入/回退矩阵：预览机与客户机不一致时怎么验
│   ├── image-led-decks.md       # 图片型：brief、6 种封面、版权、文字压图、12 失败模式
│   ├── motion-design.md         # 动效：动词、时长、Morph、storyboard、原生边界
│   ├── typography.md            # 字体栈、字阶、中文排版
│   ├── evaluation-rubric.md     # 10 主维 + 4 附加（图片/动效/色彩/版式）+ 缺陷分类法
│   ├── asset-sources.md         # 可商用字体/图标/图片/模板
│   ├── playbooks.md             # 五套场景结构（汇报/提案/答辩/路演/简历）
│   ├── evidence-base.md         # 每条规则的证据、效应量与置信分级
│   ├── house-style.md           # 检测并打破自己的默认风格
│   ├── style-atlas.md           # 10 个风格家族 + 58 条样本 + 蒸馏矩阵 + 模式阈值
│   ├── subject-style-routing.md # 7 种气候 + 20 条题材路由 + 40 个跨行业样本
│   ├── advertising-aesthetics.md # 24 行业 / 20 风格 / 14 版式 / 12 线条 / 7 媒介
│   ├── aesthetic-atlas.json      # 机器可读图谱与 12 套配色配方
│   ├── aesthetic-sources-2026.json # 83 条 A/B/C 来源
│   ├── slide-layout-research.md  # 网格/字号下限/溢出/三线表/图表标签/density
│   ├── palette-atlas-v2.jpg      # 5 套行业起点色板的视觉索引
│   └── food-deck-patterns.md    # 美食 deck 的 16 个样本 + 8 页配方
├── reports/advertising-aesthetics/ # 25 页调研报告 HTML/PDF + CSS
│   └── validation/              # 7 行业 × 6 页验收报告 + 7 份 spec + 7 份 deck + 7×6 总览
├── palettes/                    # 20 套原创 palette（含 acid-lime / y2k-chrome / swiss-red /
│                                #   riso-pink-blue / electric-brights / hyper-collage /
│                                #   ultraviolet-ember / quiet-luxe，全部经 WCAG 逐对校验）
├── scripts/
│   ├── build_deck.js            # deck spec → 原生 PPTX（24 种页型）
│   ├── patch_theme.py           # 把色板/字体写进 PPTX 主题
│   ├── analyze_reference.py     # 解析现有 PPTX 的主题/版式
│   ├── audit.py                 # 几何/对比/字号审计
│   ├── audit_style.py           # AI 味审计
│   ├── audit_composition.py     # 构图/字号层级/密度/多样性审计
│   ├── audit_color.py           # 面积基配色审计
│   ├── audit_layout.py          # 边距/标题区/栏宽/图片/网格审计
│   ├── audit_chart.py           # 图表类型/系列/零基线/分箱间隙/claim 与数据一致性
│   ├── audit_render.py          # 渲染级文字溢出/贴边/超宽审计
│   ├── audit_house_style.py     # 跨 deck 检测 ground/字体趋同
│   ├── audit_image.py           # 图片 brief/授权/分辨率/压字对比/复用预检
│   ├── audit_motion.py          # 动效 storyboard 时长/效果/hold/Morph 审计
│   ├── audit_portfolio.py       # 跨 deck 页序/框架重复检查
│   ├── aesthetic_router.py      # 行业+媒介+语气 → family/palette/layout/line
│   ├── page_signature.py        # 结构签名（标题区位/栏数/阅读方向/装置），不看颜色与文案
│   ├── audit_diversity.py       # 跨 deck 骨架份额 / 逐位主导率 / 两两重合 / voice 重复
│   ├── audit_fit.py             # 溢出、字号下限、表格/图表上限、标题换行、来源重复
│   ├── plan_sequence.py         # 页序节目单 plan / check / batch
│   ├── add_transitions.py       # 可选：用 power-pptx 写原生转场
│   ├── render_preview.py        # PPTX → PDF → PNG + 缩略图
│   ├── histogram_bins.py        # 自动分箱（FD/Sturges/square-root/固定宽）
│   ├── validate_spec.py         # 用 JSON Schema 校验 spec
│   ├── make_palette.py          # Lab 插值 12 级 + 角色派生 + WCAG 校验与自动微调
│   ├── duotone.py               # 双色映射 / 半调 / posterize / 颗粒 / 纸上墨量
│   ├── color_grade.py           # 食物/鲜艳题材保色暖调、预裁、Lanczos 放大
│   └── lib/label-place.js       # 标签碰撞避让
│   └── generate_palette.py      # 品牌 hex → 12 级色阶
├── bin/pptx-aesthetic.js        # validate / build / render / audit / all / direction / plan / diversity
├── schemas/deck-spec.schema.json # spec 的机器可读契约
├── tests/run_tests.py            # 135/135（含 5 页型构建、矩阵轴契约、同骨架拦截、跨 deck 同质化、规划器约束、overflow/voice、stage 边距、CRASH→退出 4、doctor）
├── tests/fixtures/examples/      # 自包含 schema fixtures（不依赖 demo/）
├── examples/
│   ├── all-pages.example.json   # 5 页通用管线示例
│   ├── agency-deck.example.json # 9 页广告提案示例
│   ├── framework-cover-memo.example.json # 3 页框架配方示例
│   ├── acid-editorial.example.json # 6 页表现型示例（Acid / 大字 / 双色图）
│   ├── swiss-red.example.json   # 5 页克制示例（纸白 / 瑞士红 / 12 栏）
│   ├── award-visual.example.json # 6 页配色/版式研究示例
│   └── brand-spec.example.json  # 品牌输入示例
│   # deck-spec / award-case / image-led / real-photo-cover 在 tests/fixtures/examples/
├── assets/templates/            # 原创模板说明（不放第三方模板）
├── requirements-motion.txt      # 可选：power-pptx（仅原生转场）
└── demo/
    ├── acid-editorial.pptx      # 6 页表现型校准示例（七项审计全 PASS）
    ├── acid-preview/            # 6 页 PNG + contact sheet
    ├── swiss-red.pptx           # 5 页克制校准示例（七项审计全 PASS）
    ├── swiss-preview/           # 5 页 PNG + contact sheet
    ├── line-chart-craft.pptx    # 5 页线条/图表研究示例
    ├── line-chart-craft-preview/ # 5 页 PNG + contact sheet
    ├── line-chart-craft-*.md/.json # 五重审计 + 原生图表审计
    ├── chart-types-proof.pptx   # 2 页饼图/直方图验证
    ├── chart-types-proof-preview/ # 2 页 PNG + contact sheet
    ├── chart-types-proof-*.md/.json # 五重审计 + 原生图表审计
    ├── compare-v14-v15.jpg      # 缩略图对照
    ├── award-visual.pptx        # 6 页配色/版式研究示例
    ├── award-visual-preview/    # 6 页 PNG + contact sheet
    ├── award-visual-audit.md    # 几何审计（100/100）
    ├── award-visual-style-audit.md # AI 味审计（0/100）
    ├── award-visual-composition.md # 构图审计（99/100，0 警告）
    ├── award-visual-color-audit.md # 配色架构审计（100/100）
    ├── award-visual-layout-audit.md # 版式几何审计（100/100）
    ├── image-led.pptx           # 8 页图片型示例
    ├── image-led-preview/       # 8 页 PNG + contact sheet
    ├── image-led-image-audit.md # 图片 brief/授权/对比度审计
    ├── image-led-motion-audit.md# 动效 storyboard 审计
    ├── image-led-audit.md       # 几何审计（100/100）
    ├── image-led-style-audit.md # AI 味审计（0/100）
    ├── image-led-composition.md # 构图审计（100/100）
    ├── image-led-motion.pptx    # 可选：已写原生 fade 转场
    ├── real-photo-cover.pptx    # 1 页 NASA 真实卫星图封面（public-domain）
    ├── real-photo-cover-preview/ # 真实照片封面预览
    ├── assets/                  # 4 张 AI 概念图 + 1 张 NASA 真实图；provenance 见内
    ├── award-case.pptx          # 12 页案例示例
    ├── award-preview/           # 逐页 PNG + contact sheet
    ├── award-audit.md           # 几何审计（100/100）
    ├── award-style-audit.md     # AI 味审计（0/100）
    ├── award-composition.md     # 构图审计（100/100）
    ├── agency-deck.pptx         # 9 页广告提案（对照）
    ├── agency-preview/          # 预览
    ├── compare-ai-flavor.jpg    # 对照
    ├── compare-v12.jpg          # 对照
    ├── compare-v13.jpg          # 对照
    ├── compare-v13-v14.jpg      # 色彩架构对照
    ├── v1.4-validation.md       # 五重审计 + 旧示例回归记录
    └── audit-selftest.pptx      # 故意做坏的反例（阳性对照）
```

---

## 快速开始

### 1. 安装依赖

```bash
npm install
pip install python-pptx pillow
# 可选：原生转场
pip install -r requirements-motion.txt
# 渲染需要 LibreOffice + poppler-utils
```

### 2. 一条命令跑完

```bash
# 校验 spec → 构建 → 渲染 → 全部审计 + 汇总表
# 先查行业方向（可选，但推荐）
node bin/pptx-aesthetic.js direction --industry finance-insurance --medium deck --tone restrained

node bin/pptx-aesthetic.js all examples/all-pages.example.json out/deck.pptx out/preview

# 只跑其中一步
node bin/pptx-aesthetic.js validate examples/all-pages.example.json
node bin/pptx-aesthetic.js build    examples/all-pages.example.json out/deck.pptx
node bin/pptx-aesthetic.js audit    out/deck.pptx examples/all-pages.example.json out/preview

# 一次交付多份 deck 时：先出版式节目单，再验跨 deck 同质化
node bin/pptx-aesthetic.js plan --pages 6 --subject finance
node bin/pptx-aesthetic.js plan --pages 6 --subject culture --json
python3 scripts/plan_sequence.py check specs/*.json
python3 scripts/plan_sequence.py batch specs/*.json
node bin/pptx-aesthetic.js diversity decks/*.pptx

# 135/135 回归检查
python3 tests/run_tests.py
```

输出形如：

```
audit        score  verdict
-----------  -----  -------
geometry       100  PASS
ai-flavor       20  PASS
composition     98  PASS
colour          95  PASS
layout         100  PASS
images          94  PASS
render         100  PASS
ip             100  PASS
```

> `charts` 行只在 spec 含 `chart` 页时出现；`images` 行只在含图片页时出现。上面的数字是 `examples/all-pages.example.json` 的实测值。
> `bin all` 在汇总表出现 `FAIL` 时退出码为 **4**，可直接接 CI；只跑 `audit` 不会改退出码。

### 2b. 分步执行（等价于上面）

```bash
node scripts/build_deck.js examples/all-pages.example.json out/deck.pptx
python3 scripts/render_preview.py out/deck.pptx out/preview --cols 3
python3 scripts/audit.py out/deck.pptx --json out/audit.json --md out/audit.md
python3 scripts/audit_style.py out/deck.pptx --json out/style.json --md out/style.md
python3 scripts/audit_composition.py out/deck.pptx --json out/composition.json --md out/composition.md
```

### 3. 生成并验证图片型示例

```bash
node scripts/build_deck.js demo/archive/examples/image-led.example.json demo/image-led.pptx
python3 scripts/audit_image.py demo/archive/examples/image-led.example.json --root . \
  --json demo/image-led-image-audit.json --md demo/image-led-image-audit.md --strict
python3 scripts/audit_motion.py demo/archive/examples/image-led.example.json \
  --json demo/image-led-motion-audit.json --md demo/image-led-motion-audit.md
python3 scripts/render_preview.py demo/image-led.pptx demo/image-led-preview
python3 scripts/audit.py demo/image-led.pptx --json demo/image-led-audit.json --md demo/image-led-audit.md
python3 scripts/audit_style.py demo/image-led.pptx --json demo/image-led-style-audit.json --md demo/image-led-style-audit.md
python3 scripts/audit_composition.py demo/image-led.pptx --json demo/image-led-composition.json --md demo/image-led-composition.md
# 可选：写原生 fade 转场
python3 scripts/add_transitions.py demo/image-led.pptx demo/archive/examples/image-led.example.json --out demo/image-led-motion.pptx
```

### 4. 生成并验证配色/版式示例

> 以下 `demo/...` 命令用于源码仓库；**安装包不包含 `demo/`**。安装包内请从 `examples/all-pages.example.json` 开始，不要把 demo 路径当成交付依赖。

```bash
node scripts/build_deck.js examples/award-visual.example.json demo/award-visual.pptx
python3 scripts/render_preview.py demo/award-visual.pptx demo/award-visual-preview --cols 3
python3 scripts/audit.py demo/award-visual.pptx --json demo/award-visual-audit.json --md demo/award-visual-audit.md
python3 scripts/audit_style.py demo/award-visual.pptx --json demo/award-visual-style-audit.json --md demo/award-visual-style-audit.md
python3 scripts/audit_composition.py demo/award-visual.pptx --json demo/award-visual-composition.json --md demo/award-visual-composition.md
python3 scripts/audit_color.py demo/award-visual.pptx --json demo/award-visual-color-audit.json --md demo/award-visual-color-audit.md
python3 scripts/audit_layout.py demo/award-visual.pptx --json demo/award-visual-layout-audit.json --md demo/award-visual-layout-audit.md
```

### 5. 生成并验证线条/图表示例

```bash
node scripts/build_deck.js demo/archive/examples/line-chart-craft.example.json demo/line-chart-craft.pptx
python3 scripts/render_preview.py demo/line-chart-craft.pptx demo/line-chart-craft-preview --cols 3
python3 scripts/audit.py demo/line-chart-craft.pptx --json demo/line-chart-craft-audit.json --md demo/line-chart-craft-audit.md
python3 scripts/audit_style.py demo/line-chart-craft.pptx --json demo/line-chart-craft-style-audit.json --md demo/line-chart-craft-style-audit.md
python3 scripts/audit_composition.py demo/line-chart-craft.pptx --json demo/line-chart-craft-composition.json --md demo/line-chart-craft-composition.md
python3 scripts/audit_color.py demo/line-chart-craft.pptx --json demo/line-chart-craft-color-audit.json --md demo/line-chart-craft-color-audit.md
python3 scripts/audit_layout.py demo/line-chart-craft.pptx --json demo/line-chart-craft-layout-audit.json --md demo/line-chart-craft-layout-audit.md
python3 scripts/audit_chart.py demo/line-chart-craft.pptx --json demo/line-chart-craft-chart-audit.json --md demo/line-chart-craft-chart-audit.md

# 饼图/直方图专项验证
node scripts/build_deck.js demo/archive/examples/chart-types-proof.example.json demo/chart-types-proof.pptx
python3 scripts/render_preview.py demo/chart-types-proof.pptx demo/chart-types-proof-preview --cols 2
python3 scripts/audit_chart.py demo/chart-types-proof.pptx --json demo/chart-types-proof-chart-audit.json --md demo/chart-types-proof-chart-audit.md
```

### 6. 用品牌色生成色板

```bash
python3 scripts/generate_palette.py --brand "#0F766E" --name deep-teal --out palettes/deep-teal.json
```

### 7. 解析现有 deck

```bash
python3 scripts/analyze_reference.py source.pptx --out analysis.json
```

---

## Deck spec 的最小例子

```json
{
  "meta": { "title": "把复杂的事，讲清楚", "language": "zh-CN", "canvas": "16:9" },
  "theme": {
    "palette": "palettes/editorial-ink.json",
    "headingFont": "Noto Sans CJK SC",
    "bodyFont": "Noto Sans CJK SC"
  },
  "direction": {
    "concept": "先决定讲什么，再决定怎么排",
    "material": "纸、墨、批注、校对线",
    "signature": "一条只在关键页出现的批注线",
    "typeVoice": "标题用宋，正文用黑，数据用等宽",
    "paletteLogic": "纸白 + 墨黑 + 一个校对红",
    "rhythm": "深色封面 → 浅色问题 → 浅色证据 → 深色收尾",
    "banned": ["紫蓝渐变", "三栏图标卡", "每页小标签"]
  },
  "slides": [
    { "type": "cover", "kicker": "2026 年度复盘", "title": "把复杂的事，讲清楚", "subtitle": "XX 团队" },
    { "type": "contents", "title": "先看结论，\n再看路径。", "sections": [
      { "no": "01", "title": "问题", "detail": "为什么增长停了", "page": "03" },
      { "no": "02", "title": "证据", "detail": "三个结构性变化", "page": "04" },
      { "no": "03", "title": "行动", "detail": "下一步做什么", "page": "05" }
    ] },
    { "type": "statement", "variant": "plain", "title": "问题不在模板，而在决策", "body": "先决定讲什么，再决定怎么排。" },
    { "type": "closing", "title": "下一步：先写 8 页大纲", "body": "再打开模板。" }
  ]
}
```

完整页面类型见 `references/deck-schemas.md`。

---

## 设计规则（摘录）

- 16:9，边距 ≥0.55 in，12 栏网格，8 pt 基线。
- 内容标题 30–40 pt；海报/主张页 72–110 pt；封面 54–72 pt；正文 16–18 pt；脚注 9–10 pt。
- 内容页最大/正文尺度跳跃 2.2–4×；数据肖像 4–10×；封面/海报 5–12×。
- 每页一个视觉焦点、一个主要张力（尺度/位置/密度/方向/颜色）；不要两种以上同时上。
- 留白 25–55%；一页密集证据后，给一页呼吸（海报/引语/大数字）。
- 一页一个观点；每页 ≤5 条 bullet；数据页有单位/来源/结论。
- 颜色四层：ground 55–70% / ink 15–25% / material 8–15% / signal 2–5%；2 个彩色家族，最多 3 个（其中一个是 tint）；正文对比 ≥4.5:1。
- 分栏不默认 50/50：5:7 / 4:8 / 7:5 / 5:6；8–10 条证据用 5×2 网格；双岛对比用 37/7/36 + 铰链。
- 禁止标题下划线、标题色条、页眉色带、每页三栏图标卡、紫蓝渐变。
- 禁止 3 页以上全大写英文小标签、装饰性 01/02/03、幽灵数字、超大引号/箭头。
- 超过一半页面同一标题骨架 = 模板；至少准备 4 种构图。
- 生成后必须渲染成图，逐页检查；不要只看 JSON。

完整规则见 `references/design-principles.md`、`references/anti-patterns.md`、`references/anti-ai-flavor.md` 与 `references/aesthetic-elevation.md`。

---

## 示例与审计结果

以下成片均随包提供，用当前代码重跑审计。分数只说明没有命中当前规则集，不是「人类评审满分」；叙事、品牌真实性与图片内容仍要人工看。

### 线条与图表（`demo/line-chart-craft.pptx`、`demo/chart-types-proof.pptx`）

- 结构：深色封面 → route 路径页 → 环图 → 柱图（目标线 + 单柱标注）→ 折线（双系列 + 端点标注）。
- 几何：**100/100**，0 high / 0 medium / 0 low。
- AI 味：**0/100**，0 findings。
- 构图：**100/100**，5 种构图指纹 / 5 页。
- 配色架构：**100/100**；ground 保持安静，原生图表/线条颜色作为数据层单独报告（3 个图表页、3 个色相家族）。
- 版式几何：**100/100**。
- 原生图表审计：**100/100**；3 个原生图表；饼/环单系列 4 类；柱图 5 类、数据标签；折线 2 系列、图例；来源/单位齐全。

### 图表类型验证（`demo/chart-types-proof.pptx`）

- 饼图：4 类、单系列、百分比标签、底部图例。
- 直方图：5 个等宽分箱、柱间无 gap、直接计数标签、样本量口径在标题/来源中说明。
- 几何 100、AI 味 0、构图 100、配色 100、版式 100、原生图表审计 100。
- 这两页证明：饼图和直方图不是截图；在 PowerPoint 里可以选中图表并“编辑数据”。

### 配色与版式（`demo/award-visual.pptx`）

- 几何：**100/100**，0 high / 0 medium / 0 low。
- AI 味：**0/100**，0 findings。
- 构图：**99/100**，0 warnings，5 种构图指纹 / 6 页（diversity 83%）。
- 配色架构：**100/100**；平均 neutral **83.0%**，平均 chromatic **17.0%**，单页最多 **2 个彩色家族**，整页彩色 1 页。
- 版式几何：**100/100**；4 个 title zone，0 margin violation，0 小图页，0 松散网格页。
- 说明：构图 99 不是满分，原因是第 2 页文本密度/视觉覆盖偏低；保留它是为了编辑式留白，不为了刷分。

### 图片型提案（`demo/image-led.pptx`）

- 8 页，16:9；虚构客户“溯野 SUYE”；4 张图是 AI 生成概念图，已在 brief、画面 credit 和 demo README 中标注“非真实拍摄、不构成活动证据”。
- 结构：图片分栏封面 → 目录 → 问题 → 全幅夜景 → 橙色主张 → 非对称指标 → 双联图 → 收尾。
- 几何审计：100/100；AI 味：0/100；构图：100/100（8 种指纹 / 8 页）。
- 图片审计：100/100；4 张图；无复用；文字压图对比度通过；brief/来源/alt 完整。
- 动效审计：100/100；4/8 页有 build；总时长 ≤3.5s；每页有 hold；只用 fade；转场 fade 600ms。
- 原生转场：`image-led-motion.pptx` 已写入 7 页 fade，读回验证通过；LibreOffice 可转换 PDF；entrance 仍是 storyboard，不冒充原生动画。

### 真实照片封面（`demo/real-photo-cover.pptx`）

- 1 页；NASA Earth Observatory / Suomi NPP VIIRS 真实卫星图；`sourceType: public-domain`，license/credit/sourceUrl 完整。
- 几何 100/100；图片审计 100/100；文字压图对比度通过。
- 这条路径证明：真实照片不需要 AI 生成；来源、授权、credit、alt 齐全即可通过 `audit_image.py --strict`。
- NASA 不背书本 skill；不得使用 NASA logo/标识；商用前复核 NASA Media Usage Guidelines。

### 获奖案例（`demo/award-case.pptx`）

- 12 页，16:9；虚构客户“溯野 SUYE”；纯文字/几何，不使用第三方图片、图标、logo 或模板。
- 结构：封面 → 目录 → 问题 → 洞察 → 主张 → 时间轴 → 排期表 → 深色执行 → 非对称指标 → 图表证据 → 引语 → 收尾。
- 几何审计：0 高 / 0 中 / 0 低，**100/100**。
- AI 味审计：**0/100**，0 条 findings。
- 构图审计：**100/100**，10 种构图指纹 / 12 页，0 条 warning。
- 这些分数只说明没有命中当前规则集，不是“人类评审满分”；叙事、品牌真实性和图片内容仍要人工看。

#### 对照：广告提案（`demo/agency-deck.pptx`）

- 几何审计：0 高 / 0 中 / 0 低，100/100。
- AI 味审计：**0/100**。
- 构图审计：**100/100**，8 种指纹 / 9 页（用当前代码重跑）。
- 它的价值不在分数，而在叙事完整度、目录 wayfinding、深色编辑页、证据链和构图种类。

#### 对照：早期示例（`demo/ppt-aesthetic-demo.pptx`）

- 几何审计：100/100；
- AI 味审计：**50/100**，5 条 high：2 个幽灵数字、1 个三栏等宽指标、1 个超大装饰引号、1 个超大箭头。
- 这说明“几何干净”不等于“没有 AI 味”；两套审计要同时跑。

#### 阳性对照

`demo/audit-selftest.pptx` 是故意做坏的反例（溢出、重叠、低对比、无来源）。几何审计结果应为：

- 4 个高严重度问题；
- 3 个中严重度问题；
- 2 个低严重度问题；
- 健康分 46/100。

如果反例也跑出 100 分，说明几何审计脚本失效了。当前结果符合预期。

---

## 商用与许可

- 原创代码：MIT。
- 原创文档/模板：CC BY 4.0。
- 第三方依赖：各自保留许可证（pptxgenjs MIT、python-pptx MIT、Pillow HPND、LibreOffice MPL/LGPL）。
- 不打包第三方模板、字体、图标、图片。
- 使用外部素材前，先看 `LICENSES.md` 与 `references/asset-sources.md`。

**如果你要把这个 skill 本身作为付费产品出售**：把根目录 `LICENSE` 换成你的商业 EULA；MIT 允许客户再分发，不适合作为付费 skill 的唯一许可。

---

## 已知边界

- `build_deck.js` 覆盖 24 种常用页面类型（含 `cover-type` / `memo` / `contents` / `poster` / `editorial` / `timeline` / `linework`），以及图片封面的 `full` / `split`、图片页的 `full` / `diptych` 变体；复杂版式需要扩展 renderer。
- **只支持 16:9**。schema 会拒绝 `4:3`，不会把 16:9 的绝对坐标硬塞进 4:3 画布。
- 图片页缺少文件或 `imageBrief` 会在 build 前失败；不再用灰色占位块冒充交付图。
- `meta.framework` 是“这份 deck 模仿什么原生文件”的声明，不是版式自动生成器；`audit_portfolio.py` 只检查页序重复，不判断框架是否真的适合内容。
- PPTX 不嵌入 Noto CJK 字体；换机器/换软件会回退。交付前按 `references/font-portability.md` 在客户机器上实测，或以 PDF 作为视觉基准。
- 文本溢出检测是**估算**，不是像素级测量；最终以渲染图为准。
- `audit_style.py` 与 `audit_composition.py` 都是启发式检测，不判断叙事质量、品牌真实性、图片内容或数据真假；低分不代表好看，100 分也不代表好看。
- `audit_color.py` 是**面积启发式**：按形状/文字面积估算颜色占比，不是像素级色彩统计；图片填充按占位面积计，可能低估照片层复杂度；它不判断品牌色是否合法，也不判断“这个红是否好看”。
- `audit_layout.py` 是**文本框几何**：量的是 shape/text box 的 bbox，不是字形光学边距；CJK 换行、字体 fallback、PowerPoint/WPS 渲染差异都会让实际视觉边距略有偏移。100 分只说明几何约束成立，不是审美判决。
- 规则默认值是“避免模板”，不是“禁止一切装饰”。有明确理由时可以保留，但要写下来。
- PPTX 的字体嵌入在不同软件中表现不一致；优先使用 Noto/思源等跨平台字体。
- 图表样式受 PowerPoint/WPS 渲染差异影响；交付前在目标软件里再开一次。
- 图表参考线/标注是原生形状覆盖层，坐标按 16:9 近似校准；改了图例位置、轴标签宽度或画布比例后，必须在 PowerPoint 里重新确认落点。`audit_chart.py` 只检查图表 XML，不检查覆盖层是否压线。
- 直方图不做自动分箱；调用方必须先分箱，再传 categories/values；`barGapWidthPct: 0` 只负责柱间无 gap。
- 线条页的 route/contour 坐标是 0–1 归一化坐标；`linework` 只覆盖路径/轮廓，不覆盖任意复杂示意图。
- 审计不判断素材许可；商用前仍要读 `LICENSES.md` 并逐项核对素材来源。
- `audit_image.py` 是 spec 预检，不是像素级最终合成；`audit_motion.py` 是 storyboard 审计，不是 PowerPoint 播放测试。
- 原生 entrance 动画不写入交付；上游 power-pptx 的 entrance API 仍是 experimental。原生转场可写，但 Morph 必须在目标 PowerPoint 版本实机预览。
- `demo/image-led.pptx` 的 4 张图是 AI 概念图，只用于版式方法演示；客户项目必须换成客户自有、签约拍摄或明确授权的真实素材。`demo/real-photo-cover.pptx` 用 NASA 公共领域卫星图证明真实照片路径，NASA 不背书，不得使用其标识。

---

## 设计来源

本 skill 的方法论参考了公开的设计系统与开源项目（Material Design、IBM Carbon、USWDS、Radix Colors、Tufte CSS、PPTAgent、PPT-Master、Presenton、Anthropic pptx skill 等），以及 2026 年出现的一批 anti-AI-slop 设计 skill（`pbakaus/impeccable`、`Nutlope/hallmark`、`miqdadbadjuber/anti-slop`、`Gesso-Build/skills` 等）。

广告/创意 deck 的语法来自公开的 capabilities deck / pitch deck 版式拆解（Zapion、Mindset、PIXELS、X8 Media、PaneFlow、OKAD 等）；获奖案例结构参考 4As Jay Chiat Awards、San Diego Ad Club 等公开评审说明。

审美提升部分参考了 eCampusOntario 的编辑设计章节、International Typographic Style 的网格/不对称资料、Adobe 的 layout basics、Hypermatic 的 agency award entry workflow、GitHub Blog 的 illustration/color script 文章等公开页面；只提炼方法，不复制文本、图片或模板。

图片型与动效部分参考了 `ningzimu/codex-ppt-skill`（MIT）、`dakjdakd/PPT-Design-DNA`（Apache-2.0）、`sebyx07/power-point-factory`（MIT）、`CodeHalwell/power-pptx`（MIT）、`pipipi-pikachu/PPTist`（AGPL，仅读思路）以及 Presented、Liégeois、Jennifer Anderson、The Unspoken Pitch、Presentation Guild、Microsoft Morph 文档等公开页面；只提炼工作流、版式语法和动效原则，不复制代码、模板、图片或文案。

线条/图表部分参考 PptxGenJS charts/shapes 官方文档、PptxGenJS custom geometry 说明、python-pptx charts 文档、Presenti / Poesius / Graphtelling / vocab.design 的图表标注方法、arXiv 的 annotation/connector 研究；只提炼“直接标注优先、引线短而不交叉、一图一个 callout、参考线标签放端部、饼图单系列≤5类”等方法，不复制文案、图表或模板。

配色/版式量化部分额外读取了 Magnolia（Presentation Guild 比赛）、Liégeois / The Special Event Company、Stork（The Unspoken Pitch）、Genie IPA（Jennifer Anderson）、Orlagh Finegan（Presentation Guild）的公开作品页与 5 张渲染图；只在本机临时目录做颜色/bbox 测量（该目录不打包、不上传、不作为交付素材）。`palettes/archive-warm.json` 是原创关系蒸馏，不是从这些作品提取的品牌色。

**规则文本、脚本、色板与模板均为原创**；没有复制第三方代码、模板、图片或文案。具体许可与引用边界见 `LICENSES.md` 与 `THIRD_PARTY_NOTICES.md`。
