# Deck Schema：页面类型、字段与内容约束

> 这个文件定义 `scripts/build_deck.js` 读取的 JSON 结构。目标不是“万能”，而是让模型输出**可校验、可复用、可局部替换**的页面数据，而不是一次性 HTML。
>
> **v2.5 起**：`meta.density` 与 `theme.voice` 进入 schema；表格默认渲染为三线表（无竖线、无外框），行高按真实换行计算，数字列右对齐；`build_deck.js` 会写出同名 `.fit.json`，`audit_fit.py` 据此检查溢出与字号下限。
>
> **v2.2 起**：schema 关闭了未知字段（`additionalProperties:false`），每个页型有必填字段；`canvas` 只支持 `16:9`；列表超限会报错，不再静默截断。

---

## 1. 顶层结构

```json
{
  "meta": {
    "title": "把复杂的事，讲清楚",
    "subtitle": "2026 年度复盘",
    "author": "XX 团队",
    "date": "2026-12-03",
    "language": "zh-CN",
    "canvas": "16:9",
    "subject": "food",
    "colorPolicy": "carry",
    "framework": "photo-essay",
    "density": "dual"
  },
  "theme": {
    "palette": "palettes/editorial-ink.json",
    "headingFont": "Noto Sans CJK SC",
    "bodyFont": "Noto Sans CJK SC",
    "monoFont": "JetBrains Mono",
    "voice": "museum"
  },
  "direction": {
    "concept": "一句话：这份 deck 到底在说什么",
    "material": "从主题里长出来的材料",
    "signature": "一个只属于这份 deck 的动作，重复 3–5 次",
    "typeVoice": "标题/正文/数据各用什么字体，为什么",
    "paletteLogic": "颜色从哪来，各自负责什么",
    "rhythm": "深/浅/强调页的节奏",
    "banned": ["紫蓝渐变", "三栏图标卡", "每页小标签"]
  },
  "slides": []
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `meta.title` | 是 | deck 标题，用于封面和文件名 |
| `meta.subtitle` | 否 | 副标题 |
| `meta.author` | 否 | 作者/团队 |
| `meta.date` | 否 | `YYYY-MM-DD` |
| `meta.language` | 否 | `zh-CN` / `en`；影响字体回退与标点 |
| `meta.canvas` | 否 | 目前只支持 `16:9` |
| `meta.subject` | 否 | 题材路由：`food` / `beverage` / `agriculture` / `hospitality` / `travel` / `culture` / `technology` / `finance` / `healthcare` / `education` / `government` / `manufacturing` / `energy` / `retail` / `fashion` / `beauty` / `sports` / `gaming` / `automotive` / `transport` / `real-estate` / `nonprofit` / `media` / `consulting` / `personal`。决定颜色审计是否按“颜色承载型”检查；未知值会被 schema 拒绝 |
| `meta.colorPolicy` | 否 | `carry`（颜色是证据）/ `balanced`（颜色是调味）/ `neutral`（颜色是层级）。不填时按 subject 推断：食物/农业/酒店/文化/零售/时装/美妆/体育/游戏/汽车/地产/个人 → carry，其余 → balanced |
| `meta.density` | v2.5 起建议 | `live`（现场/演讲，正文 20 pt）/ `dual`（阅读与投屏兼顾，16 pt）/ `document`（文档型，12 pt）。决定字号下限、表格与图表标签字号；不填为 `dual` |
| `meta.framework` | v2.1 起建议 | 原生文件/框架：`consulting-issue` / `investment-memo` / `clinical-pathway` / `academic-poster` / `agency-case` / `editorial-feature` / `photo-essay` / `product-launch` / `data-story` / `policy-brief` / `architecture-review` / `workshop`。用于 portfolio 级页序检查 |
| `theme.palette` | 是 | `palettes/*.json` 的相对路径，或直接传 palette 对象 |
| `theme.headingFont` | 否 | 默认 `Noto Sans CJK SC` |
| `theme.bodyFont` | 否 | 默认同 heading |
| `theme.monoFont` | 否 | 默认 `JetBrains Mono` |
| `theme.voice` | v2.5 起建议 | 排版语气：`grocery` / `atelier` / `ledger` / `terminal` / `museum` / `workshop` / `poster` / `studio`。决定页边距、标题族、页码位置、页脚语法、标题缩放与正文行距；不填为 `studio`。同一系列的多份 deck 必须使用不同 voice，`audit_diversity.py` 会把重复 voice 判 high |
| `direction` | v1.1 起建议必填 | 7 个字段；写不出来说明还在挑模板。详见 `references/anti-ai-flavor.md` §1 |

---

## 2. 页面类型（24 种）

### `cover` — 封面

```json
{
  "type": "cover",
  "kicker": "2026 年度复盘",
  "title": "把复杂的事，讲清楚",
  "subtitle": "XX 团队 / 2026.12",
  "note": "内部使用"
}
```

- `title` ≤ 18 个中文字（建议）；最多 2 行。
- `kicker` 是小标签，放在标题上方，≤ 12 字。
- 封面默认深色底 + 大标题 + 底部小字；不使用装饰色条。
- 可选 `motif` / `motifY`：封面底部一条细路线；不要每页都放。

#### v1.4 通用字段：`highlight` / `bodyY`

```json
{
  "title": "我们先读光，再画墙。",
  "highlight": { "text": "先读光", "color": "#7A2E2A", "bold": true }
}
```

- `highlight.text` 必须出现在 `title` 里；只把这一个短语换成第二色，不是整句换色，也不是 markdown 解析。
- 支持 `cover` / `statement` / `editorial` / `poster` / `metrics` / `timeline` / `closing` 的标题。
- 一页最多一个 `highlight`；颜色必须来自 palette 的 material/support/signal，不要临时加一个新 hex。
- `bodyY` 仍只用于 `statement` 的 plain 与 `closing` 的 plain：正文起始 y（in）；默认 1.45 / 3.72。

#### `cover` 的图片变体（v1.3）

```json
{
  "type": "cover",
  "variant": "image",
  "layout": "split",
  "textSide": "left",
  "image": "assets/images/cover.jpg",
  "imageBrief": {
    "subject": "夜雨后空街与两名跑者，路灯把湿沥青照成橙色",
    "purpose": "证明城市在夜里被重新使用，而不是展示一双鞋",
    "sourceType": "commissioned",
    "license": "客户委托拍摄合同 SUYE-2026-11 / 广告使用",
    "credit": "摄影：XXX",
    "alt": "夜雨后湿漉漉的城市街道，两名跑者经过橙色路灯"
  },
  "kicker": "Night Pace / 2027",
  "title": "把城市跑成一条线。",
  "subtitle": "一场把夜跑变成城市内容的实验 / 提案",
  "note": "溯野 SUYE × 夜行计划",
  "credit": "摄影：XXX"
}
```

- `layout`: `full`（全幅 + scrim）或 `split`（左字右图 / 左图右字）。
- `textSide`: `left` / `right`；仅 split 使用。
- `panel`: `paper` / `dark`；仅 split 使用。`paper` 用暖纸面板 + 墨色文字，适合地方美食、文化、出版题材；不写则沿用 `dark`（深色面板）。**食物/地方题材不要用 dark 面板。**
- `scrim`: 0–0.92；全幅默认 0.5；split 不加。
- `textPosition`: `top`（默认）/ `bottom`；仅 full 使用。
- `imageBrief` 必填；字段规则见 `references/image-led-decks.md` §2。
- 标题建议手动换行（`\n`），避免 CJK 在“一/条”之间断行。

### `cover-type` — 字体封面（v2.1）

```json
{
  "type": "cover-type",
  "kicker": "小微企业现金流 / 3 页样张",
  "title": "现金流\n断点。",
  "subtitle": "利润表看不见的时间差。",
  "meta": "信用备忘录 / 2026.12",
  "index": "01",
  "note": "内部讨论稿"
}
```

- 标题是图像：96–132pt，4–8 个中文字最稳；超过 12 字拆两行或退回 `poster`。
- 只放一个主标题 + 一句副标题；不要正文、不要 3 行 meta。
- `meta` 9–10pt，副标题 18–24pt；标题与副标题尺度比 ≥ 4:1。
- 一条 accent 规或一个 accent 段足够；不要左侧竖条 + 顶部条 + 角标同时出现。
- 标题使用真 title placeholder；`index` 是右上角的小页码/编号，不是第二个标题。

### `section` — 章节页

```json
{ "type": "section", "number": "01", "title": "问题", "subtitle": "为什么增长突然停了" }
```

- `number` 2 位数字；`title` ≤ 10 字；`subtitle` ≤ 20 字。
- 章节页用大号编号作为视觉锚点，不用图片。

### `statement` — 单点陈述

```json
{ "type": "statement", "number": "01", "title": "真正的问题不是流量，而是留存", "body": "我们把 60% 的预算花在拉新，却只留下 12% 的用户。" }
```

- 用于“一页只讲一句话”的节奏页。
- `number` 可选，是右侧的巨型幽灵数字；多张 statement 页请给不同编号。**v1.1 建议改用 `variant: "plain"`，不要默认放幽灵数字。**
- `variant: "plain"`：标题左对齐、正文右栏，无幽灵数字，留白更大。
- `bodyY` 可选：正文起始 y（in）；默认 1.45。问题页可下移到 2.4–2.8，形成对角线，避免上半页过重。
- `title` ≤ 24 字；`body` ≤ 60 字。
- 版式：大标题居中偏左，正文在其下方，留白 ≥ 50%。

### `bullets` — 要点列表

```json
{
  "type": "bullets",
  "title": "三个结构性变化",
  "bullets": [
    { "text": "获客成本两年上涨 38%", "detail": "从 42 元涨到 58 元" },
    { "text": "用户决策周期缩短到 4.2 天" },
    { "text": "内容成为第一触点" }
  ],
  "columns": 1
}
```

- `bullets` 1–5 条；每条 `text` ≤ 24 字，`detail` ≤ 36 字。
- `columns` 1 或 2；2 栏时每条 ≤ 2 行。
- 不用项目符号图标；用数字/短横线/留白区分。

### `two-column` — 左右对照

```json
{
  "type": "two-column",
  "title": "旧方法 vs 新方法",
  "left": { "heading": "旧方法", "body": "靠投放买增长，ROI 持续下降。", "bullets": ["成本高", "留存低"] },
  "right": { "heading": "新方法", "body": "靠内容建立信任，复购驱动增长。", "bullets": ["成本低", "复购高"] }
}
```

- 用于对比、前后、问题/解法。
- 两侧标题 ≤ 8 字；正文 ≤ 50 字；每侧 bullets ≤ 3。
- 中间用 1 px 细线或 0.3 in 留白分隔，不用大色块。

### `memo` — 横向备忘录（v2.1）

```json
{
  "type": "memo",
  "kicker": "信用备忘录 / 02",
  "title": "同一家公司，两张表。",
  "rows": [
    { "label": "账面", "text": "收入在增长，毛利也稳定；利润表看起来没有问题。" },
    { "label": "时间", "text": "回款晚 30 天、工资刚兑付、续贷还没批；三件事不在同一张表里。" },
    { "label": "判断", "text": "不是利润变差，是现金在发薪日前断掉。" },
    { "label": "动作", "text": "把应收、应付、工资、续贷放进一张周表，提前 7 天看见缺口。" }
  ],
  "takeaway": "不是利润问题，是时间差。"
}
```

- 2–5 行；每行 `label` ≤ 4 字，`text` ≤ 45 字；不要写成表格。
- 行与行用 0.45pt 横规分隔；标题下用 2pt 粗规，不要 0.75pt 装饰下划线。
- 适合信用备忘录、投资备忘录、政策简报、项目复盘；不适合“三个卖点”。
- 左侧标签是判断类别（账面 / 时间 / 判断 / 动作），不是序号。

### `metrics` — 关键数字

```json
{
  "type": "metrics",
  "title": "三个数字说明问题",
  "metrics": [
    { "value": "38%", "label": "获客成本涨幅", "note": "2024–2026" },
    { "value": "12%", "label": "次月留存", "note": "行业均值 24%" },
    { "value": "4.2 天", "label": "决策周期", "note": "缩短 31%" }
  ],
  "takeaway": "三个约束同时成立，才有稳定的视觉节奏。"
}
```

- 2–4 个指标；`value` ≤ 8 字符；`label` ≤ 12 字；`note` ≤ 18 字。
- `variant: "asymmetric"`：第一个指标超大（约 118 pt），其余两个右侧堆叠；避免三栏等宽。
- `takeaway` 可选，≤ 40 字；放在指标下方，避免页面下半部过空。
- 数字用大字号（54–72 pt；asymmetric 首项可到 118 pt），标签用正文，注释用脚注。
- 指标之间用留白分隔，不用卡片边框。

### `linework` — 线条页（v1.5）

```json
{
  "type": "linework",
  "kicker": "LINE SYSTEM / 01",
  "title": "一条线，先让人看见路径。",
  "linework": {
    "mode": "route",
    "points": [
      { "x": 0.00, "y": 0.55, "label": "入口", "note": "北门 / 旧仓库" },
      { "x": 0.22, "y": 0.55 },
      { "x": 0.33, "y": 0.27, "label": "转折", "note": "新开口 / 2026.10" },
      { "x": 0.62, "y": 0.27 },
      { "x": 0.70, "y": 0.55, "label": "出口", "note": "河岸 / 新动线" },
      { "x": 0.95, "y": 0.55 }
    ],
    "accentFrom": 2,
    "dashedFrom": 3,
    "arrow": true,
    "annotations": [
      { "at": 2, "text": "拐一次，视线才转弯。", "note": "新开口 / 2026.10" }
    ]
  },
  "takeaway": "线不解释风格，它只回答：从哪进、在哪停、往哪走。"
}
```

- `mode`: `route` / `contour`。
- `route.points`: 2–8 个，坐标 0–1；`x/y` 是相对 field 的归一化坐标，不是英寸。
- `route` 可选：`accentFrom`（从第几段开始换 accent）、`dashedFrom`（从第几段开始虚线）、`arrow`（最后一段加箭头）、`width` / `accentWidth`。
- `contour.paths`: 1–4 条，每条 3–10 点；`tone` = `ink` / `accent` / `muted`；可选 `color` / `width` / `dashType`。
- `contour.labels`: 1–2 个 `{ x, y, text, note, align }`。
- `annotations`: ≤3；`at` 是 point index；`side` = `above` / `below` / `left` / `right`；可选 `dx` / `dy` / `color`。
- `grid: false` 关闭极淡标尺线；默认 3 条竖线 + 1 条底线，不是装饰网格。
- `legend: false` 关闭底部“实线/虚线”图例；默认显示。
- 一页只允许一个线系统；线必须有功能，不要为了填空画线。详见 `references/line-and-chart-craft.md`。

### `chart` — 原生图表（v1.5 增强）

```json
{
  "type": "chart",
  "title": "重开之后，停留不是冲高，是变长。",
  "titleWidth": 11.5,
  "chart": {
    "type": "bar",
    "layout": "editorial",
    "categories": ["第 1 月", "第 2 月", "第 3 月", "第 4 月", "第 5 月"],
    "series": [{ "name": "平均停留（分钟）", "values": [38, 44, 49, 55, 61] }],
    "unit": "分钟",
    "source": "World Bank / ITU，IT.NET.USER.ZS（CC BY 4.0）",
    "sourceUrl": "https://api.worldbank.org/v2/country/WLD/indicator/IT.NET.USER.ZS",
    "retrieved": "2026-12-04",
    "sourceType": "open-data",
    "showLegend": false,
    "showValue": true,
    "dataLabelPosition": "inEnd",
    "dataLabelColor": "#F3EEE4",
    "grid": "none",
    "referenceLine": { "value": 55, "label": "目标 55 分钟" },
    "annotations": [
      { "index": 4, "text": "+23 分钟", "note": "第 5 月 / 第二次到访", "side": "above", "dx": 0.35 }
    ]
  },
  "takeaway": "增长来自第二次到访，不是开业当天的人流。"
}
```

- `chart.type`: `bar` / `column` / `histogram` / `horizontalBar` / `line` / `pie` / `doughnut` / `donut`。
  - `column` 与 `histogram` 统一渲染为竖向 bar；`histogram` 需要调用方先分箱，并设 `barGapWidthPct: 0`。
  - `donut` 统一为 `doughnut`；`horizontalBar` 为横向 bar。
- `categories` 1–8；`series` 1–3；每条 values 必须与 categories 等长。
- 饼/环图：只能 1 个 series，categories ≤5；值必须为正。
- `layout`: `editorial`（默认，右栏 takeaway）或 `full`（全宽图表）。
- `colors`: 可选 hex 数组；单系列只取第一个，多系列/饼图才多色。
- 图例/标签：`showLegend` / `legendPos` / `showValue` / `showPercent` / `dataLabelPosition` / `dataLabelColor` / `dataLabelFormatCode`。
- 坐标轴：`grid` = `none` / `hairline`；`majorUnit`；`minValue` / `maxValue`（柱图强制从 0 开始）。
- 图形：`holeSize`（环图中心孔 1–100）；`barGapWidthPct`（直方图设 0）；`lineSmooth` / `lineSize` / `lineDataSymbol`。
- `referenceLine`: `{ value, label, color?, dashType? }`；柱/折线为水平线，横向柱为垂直线；一图最多一条。
- `annotations`: ≤3；`{ series?, index?, category?, text, note?, side?, dx?, dy?, color? }`；用引线 + 端点定位到数据点。
- `centerLabel`: 环图中心 `{ value: "100%", label: "一次改造" }`；用页面层排版，不是图表内置。
- `unit` / `source` 必填；渲染为可编辑文本，不是图片。
- 参考线与标注是原生形状覆盖层，不是图表内置对象；坐标按绘图区近似计算，交付前在 PowerPoint 实机确认。

### `table` — 表格

```json
{
  "type": "table",
  "title": "三条产品线的单位经济模型",
  "headers": ["产品线", "客单价", "毛利率", "复购率"],
  "rows": [
    ["A", "¥ 299", "62%", "28%"],
    ["B", "¥ 899", "48%", "41%"],
    ["C", "¥ 1,999", "55%", "19%"]
  ],
  "source": "内部数据，2026 Q3"
}
```

- `headers` ≤ 5 列；`rows` ≤ 6 行；单元格 ≤ 12 字；**每行单元格数必须等于 `headers` 数**，ragged table 会在 validate/build 阶段被拒绝。
- `variant: "editorial"`：去掉竖线和单元格边框，只保留横向细线；第一列加粗，表头降低对比度。适合广告/提案 deck。
- `takeaway` 可选，≤ 24 字；放在表格下方、来源上方，避免半页空白。
- 表头加粗；行间用细线；不用斑马纹 + 边框双重装饰。
- `source` 必填。

### `quote` — 引语

```json
{
  "type": "quote",
  "quote": "用户不是要一个钻头，他们要的是墙上那个洞。",
  "attribution": "Theodore Levitt",
  "role": "哈佛商学院"
}
```

- `quote` ≤ 60 字；`attribution` ≤ 20 字。
- `variant: "plain"`：去掉超大引号，引语左对齐，适合创意/广告 deck 的“立场页”。
- `surface`: `paper` / `dark`；`paper` 用暖纸底 + 墨色字，地方美食/文化类默认；不写则 `dark`。
- 默认引语居中，字号 36–44 pt；不要加引号图片/装饰。

### `image` — 图片页

```json
{
  "type": "image",
  "title": "真实的使用场景",
  "image": "assets/images/example.jpg",
  "caption": "门店早高峰，2026.11",
  "credit": "Photo: XX / Agency",
  "imageBrief": {
    "subject": "早高峰门店里排队与取餐的人",
    "purpose": "证明门店在早高峰的真实动线，而不是展示一杯饮料",
    "sourceType": "licensed",
    "license": "图库广告授权 / 发票号 XXX",
    "credit": "Photo: XX / Agency",
    "alt": "早高峰门店里排队取餐的顾客与柜台"
  }
}
```

- 图片必须等比裁切，不拉伸；一张页只放一张主图。
- **所有 `image` 页都必须有 `imageBrief`**；不再只要求 full / diptych。`image` 文件必须存在，缺图会在 build 前失败。
- `credit` 按素材许可证要求填写；Unsplash/Pexels 不强制，但建议保留。
- 没有合适图片时，用 `statement` 或 `metrics`，不要用通用 stock photo 凑。

#### `image` 的 v1.3 变体

**全幅图片页**

```json
{
  "type": "image",
  "variant": "full",
  "image": "assets/images/street.jpg",
  "imageBrief": {
    "subject": "夜间空斑马线，湿路面反射橙色与青色灯光",
    "purpose": "把“街道在夜里变成跑道”变成可见证据",
    "sourceType": "licensed",
    "license": "图库广告授权 / 发票号 XXX",
    "credit": "Photo: XXX / Agency",
    "alt": "夜间雨后空斑马线，湿路面反射橙色和青色灯光"
  },
  "title": "夜里九点，街道才开始属于跑者。",
  "caption": "街不是背景，是路线本身。",
  "scrim": 0.58
}
```

- 图铺满画布；标题/来源压在图上；`scrim` 默认 0.55。
- `imageBrief` 必填；文字压图对比度由 `audit_image.py` 预检。

**双联图片页**

```json
{
  "type": "image",
  "variant": "diptych",
  "images": ["assets/images/street.jpg", "assets/images/shoes.jpg"],
  "captions": ["街决定路线", "鞋决定今晚"],
  "imageBrief": {
    "subject": "夜间街角路线线与跑鞋细节，两个不同尺度的证据",
    "purpose": "左图证明路线如何穿过城市，右图证明个人准备",
    "sourceType": "ai-concept",
    "disclosure": "AI 生成概念图，不是真实拍摄，不作为活动证据",
    "notEvidence": true,
    "credit": "概念图：AI 生成",
    "alt": "左侧夜间街角弯曲的路线线，右侧湿沥青上的旧跑鞋"
  },
  "title": "一双鞋，一条街，一次出门。"
}
```

- 必须 2 张图；两张图承担不同证据，不要同一张图换裁切。
- `imageBrief` 必填；`credit` 必填。
- 双联图不压字；标题在图片上方。

### `closing` — 结尾

```json
{
  "type": "closing",
  "title": "下一步：先做 3 个留存实验",
  "body": "12 月完成实验设计，1 月跑第一批。",
  "contact": "xx@example.com"
}
```

- 不要只写“谢谢聆听”；给 takeaway / 行动项 / 联系方式。
- `variant: "plain"`：去掉巨型箭头，标题 + 正文 + 联系方式 + 一条路线 motif。
- `surface`: `paper` / `dark`；`paper` 用暖纸底 + 墨色字，地方美食/文化类默认；不写则 `dark`。
- `title` ≤ 20 字；`body` ≤ 50 字。

### `poster` — 全幅主张页

```json
{
  "type": "poster",
  "tone": "dark",
  "kicker": "NIGHT PACE / 2027",
  "title": "把城市跑成一条线。",
  "body": "不是把鞋卖得更快，是把夜晚还给人。",
  "meta": "STUDIO 27 / 2026.12",
  "footnote": "提案 07",
  "motif": "horizon",
  "motifY": 6.15
}
```

- 用于封面、主张页、章节转场、收尾；一页只放一个句子。
- `title` 72–110 pt；`body` 18–22 pt；`kicker`/`meta` 9–10 pt。
- `tone`: `dark` / `light` / `accent`。`accent` 一页最多 1–2 次。
- `motif`: 可选 `horizon` / `bend`；只在关键页出现 3–5 次。
- 不要加第二层解释、三个支持点、图标或按钮。

### `editorial` — 不对称分栏

```json
{
  "type": "editorial",
  "kicker": "策略",
  "title": "让每一公里，都留下一个信号。",
  "body": "不拍一条 TVC 就结束。把路线、跑者、门店串成一条内容链。",
  "points": [
    { "title": "路线即媒介", "detail": "把城市地图变成发布渠道。" },
    { "title": "跑者即内容", "detail": "真实配速、真实路线、真实反应。" },
    { "title": "城市即门店", "detail": "把补给站开进街区。" }
  ],
  "note": "三条动作，一条主线。",
  "motif": "horizon",
  "motifY": 5.78
}
```

- 左侧大标题（39–50 pt），右侧正文 + 3 条要点；中间一条细线分隔。
- `points` 最多 3 条；每条 `title` ≤ 10 字，`detail` ≤ 24 字。
- `tone`: `light` / `dark` / `accent`；默认 `light`。深色编辑页用于节奏换气，不要连续两页。
- 用于策略、方法、原则页；不要把它写成第二篇文章。
- 标题超过 13 个汉字时，宁可改短或降到 39 pt，也不要出现“一个”被拆到两行。

### `timeline` — 真实时间轴

```json
{
  "type": "timeline",
  "title": "夜里九点，城市才刚开始。",
  "items": [
    { "label": "21:00", "title": "第一公里", "body": "路灯刚亮，跑者需要一条不被打断的路线。" },
    { "label": "23:30", "title": "城市安静下来", "body": "车流退去，街道变成临时跑道。" },
    { "label": "05:40", "title": "天亮之前", "body": "最早的一批人决定一座城市的速度。" }
  ]
}
```

- 2–5 个节点；`label` 是真实时间/阶段，不是装饰编号。
- `takeaway` 可选，≤ 24 字；放在时间轴下方，避免页面下半部空。
- `title` ≤ 10 字；`body` ≤ 30 字。
- 只有真实时间/顺序才用；没有顺序就用 `statement` 或 `editorial`。

### `contents` — 目录 / 阅读路径

```json
{
  "type": "contents",
  "kicker": "目录 / Contents",
  "title": "先看结论，
再看路径。",
  "body": "五段就够了：问题、洞察、主张、执行、结果。",
  "sections": [
    { "no": "01", "title": "问题", "detail": "夜跑不缺人，缺一个出门的理由。", "page": "03" },
    { "no": "02", "title": "洞察", "detail": "城市在夜里，换了一套语法。", "page": "04" },
    { "no": "03", "title": "主张", "detail": "把 12 个街区连成一条路线。", "page": "05" },
    { "no": "04", "title": "执行", "detail": "路线、跑者、门店。", "page": "06–08" },
    { "no": "05", "title": "结果", "detail": "第二次出门，而不是曝光。", "page": "09–10" }
  ]
}
```

- 3–5 个 section；`page` 必须与真实页码一致，不能写装饰编号。
- 左侧标题 38–42 pt；右侧 section 18 pt、detail 10.5 pt、page 10 pt。
- 用于 6 页以上的 deck，给观众一张地图；不要写 8 行，也不要把每行写成一句话。
- 如果目录页没有真实页码，就不要用 `contents`，改用 `statement`。

---

### `matrix` — 四象限（v2.4）

```json
{
  "type": "matrix",
  "kicker": "FOOD / 05",
  "title": "四种信任，两条轴。",
  "note": "横轴是证据强度，纵轴是观看距离。",
  "axes": { "y": { "high": "近距离", "low": "远距离" }, "x": { "low": "弱证据", "high": "强证据" } },
  "quadrants": [
    { "label": "上手", "text": "手、蒸汽、切开的断面。", "tone": "accent" },
    { "label": "产地", "text": "土壤、果树、采收。" },
    { "label": "广告", "text": "摆拍、暖光、红黄标签。" },
    { "label": "档案", "text": "旧包装、黑白照片。" }
  ]
}
```

`quadrants` 必须正好 4 个，按 左上/右上/左下/右下 排。`axes.x` 与 `axes.y` 必填——没有命名轴的矩阵只是四张卡片。

### `ledger` — 台账（v2.4）

```json
{
  "type": "ledger",
  "kicker": "FINANCE / 02",
  "title": "六个口径，六种误读。",
  "unitLabel": "口径 / BASIS",
  "colLabel": "指标",
  "valueLabel": "最容易被换成",
  "ledgerRows": [
    { "label": "营收", "value": "GMV" },
    { "label": "毛利", "value": "收入" },
    { "label": "活跃用户", "value": "注册用户" }
  ],
  "total": { "label": "共同点", "value": "换一个词，数字就好看一点" },
  "takeaway": "口径写不清，颜色再稳也不可信。"
}
```

`ledgerRows` 3–10 行；没有表头底色，靠一条 1.8pt 起线与发丝线分层。和 `table` 的分工：`table` 做比较（有表头、列宽），`ledger` 做扫描（一行一件事，数值贴右）。

### `stage` — 物件页（v2.4）

```json
{
  "type": "stage",
  "object": "0.02",
  "objectSize": 230,
  "objectLabel": "公差不是风格，是承诺。",
  "annotations": [
    { "k": "01 量具", "text": "量具精度必须高于公差。" },
    { "k": "02 抽样", "text": "抽多少，谁签字。" },
    { "k": "03 漂移", "text": "刀具磨损后参数怎么补。" }
  ]
}
```

`object` 1–4 个字符（一个汉字、一个数字、一个年份、一个公差）。整页只有一个色场和一个物件，最多 3 条边缘注解。没有标题字段——物件就是标题。

### `panel` — 单侧边场（v2.4）

```json
{
  "type": "panel",
  "side": "left",
  "panelKicker": "FOOD / 02",
  "title": "真实的手，比完美的光更难伪造。",
  "body": "食品摄影里，过程会留下痕迹。",
  "kicker": "四条能拍到的证据",
  "points": [
    { "title": "手", "detail": "握、掰、倒。" },
    { "title": "蒸汽", "detail": "温度无法后期补。" }
  ]
}
```

`side` 为 `left` 或 `right`；边场 4.5in 满高，标题与正文在边场内，另一侧只放 1–4 条证据。边场色由 `fieldColor(palette, 3)` 决定：从 `light[3]` 起沿色梯加深，直到与纸底的相对亮度差 ≥0.05——否则色场与纸同值，看起来像没画。和 `editorial` 的区别：editorial 是“标题左、证据右 + 一条竖线”，panel 是“整条边成为色场”。

### `zine` — 错位拼贴（v2.4）

```json
{
  "type": "zine",
  "kicker": "CULTURE / 03",
  "title": "把日期放回封面。",
  "body": "展览海报最容易被删掉的是日期。",
  "annotation": "旁注：编号、尺寸、材质，三样至少留两样。",
  "rotate": -2.2
}
```

三条错位带：标题带、论点带、旁注带。`rotate` 默认 -2°，范围建议 -2.5°～-1.5°；旋转超过 3° 会与边距审计冲突。色带由 `fieldColor(palette, 4, 0.12)` 与 `(palette, 4, 0.07)` 取档，保证在纸上能看出层次；不加水平规线（会和斜边打架）。不做扫描质感、胶带、撕纸——那会变成假手工。

## 3. 推荐页序

### 10 分钟提案（8–10 页）

1. cover
2. statement（问题）
3. section（01 现状）
4. chart（数据）
5. two-column（旧 vs 新）
6. metrics（三个关键数字）
7. quote（用户原话）
8. closing（行动项）

### 广告/创意提案（9 页，v1.1 示例）

1. `poster`（深色封面：一句主张 + 客户/日期）
2. `statement` + `variant: "plain"`（问题，左标题右正文）
3. `timeline`（真实时间/洞察）
4. `editorial`（策略：左主张 + 右三条动作）
5. `poster` + `tone: "accent"`（全场唯一高饱和主张页）
6. `table` + `variant: "editorial"`（执行节奏，横向细线）
7. `metrics` + `variant: "asymmetric"`（1 大 + 2 小，避免三栏）
8. `quote` + `variant: "plain"`（立场，不要装饰引号）
9. `closing` + `variant: "plain"`（下一步，不要巨型箭头）

### 12 页广告/获奖案例（v1.2 示例）

1. `cover`（深色封面：一句主张 + 客户/日期）
2. `contents`（五段目录，真实页码）
3. `statement` + `variant: "plain"`（问题；可用 `bodyY` 下移正文）
4. `editorial`（洞察：左主张 + 右三条观察）
5. `poster` + `tone: "accent"`（全场唯一高饱和主张页）
6. `timeline`（真实时间/执行节奏）+ `takeaway`
7. `table` + `variant: "editorial"`（排期/证据）+ `takeaway`
8. `editorial` + `tone: "dark"`（执行/换气页）
9. `metrics` + `variant: "asymmetric"`（1 大 + 2 小）
10. `chart`（结果/证据，必须有单位与来源）
11. `quote` + `variant: "plain"`（立场页）
12. `closing` + `variant: "plain"`（下一步，不要巨型箭头）

完整示例：`demo/archive/examples/award-case.example.json`。

### 15 分钟答辩（10–12 页）

1. cover
2. statement（研究问题）
3. section（01 背景）
4. bullets（已有研究的缺口）
5. section（02 方法）
6. two-column（方法对比）
7. chart（结果）
8. table（消融/对比）
9. quote（结论）
10. closing（贡献与局限）

### 30 分钟汇报（15–18 页）

1. cover
2. statement（ executive summary）
3. section（01 业务现状）
4. metrics
5. chart
6. section（02 问题拆解）
7. bullets
8. two-column
9. section（03 解法）
10. chart
11. table
12. quote
13. section（04 下一步）
14. bullets
15. closing


---

## 3. `motion` 块（v1.3）

`motion` 是动效 storyboard，不写原生 entrance；可选 `scripts/add_transitions.py` 写原生转场。

```json
{
  "motion": {
    "principle": "只在解释顺序、变化、焦点时使用动效；封面不表演。",
    "transition": { "type": "fade", "duration": 600 },
    "slides": [
      {
        "page": 2,
        "transition": "fade",
        "duration": 500,
        "builds": [
          { "order": 1, "element": "左侧标题", "effect": "fade", "duration": 350, "delay": 0 },
          { "order": 2, "element": "右侧五段索引", "effect": "fade", "duration": 350, "delay": 150 }
        ],
        "hold": 1500
      }
    ]
  }
}
```

- `principle` 必填；空泛的“高级/流畅”不通过。
- `transition.type`: `fade` / `cut` / `wipe` / `push` / `cover` / `morph` / `none`。
- 每页 `builds` ≤4；数据页 ≤2；封面 ≤2。
- `effect`: `fade` / `appear` / `wipe` / `none`；禁止 spin/bounce/flip/fly/wheel/random/zoom。
- 有 build 的页必须写 `hold`（1000–4000ms）。
- 详见 `references/motion-design.md`；审计：`scripts/audit_motion.py`。


---

## 4. 内容约束（生成前自检）

| 项目 | 上限 | 超出后 |
|---|---|---|
| 每页标题 | 18 个中文字（建议） | 拆页或改短 |
| 每页 bullet | 5 条 | 拆页 |
| 每条 bullet | 2 行 / 24 字 | 改写成短句 |
| 每页角色层级 | 4 层 | 合并字号；小字统一到一个 footnote 级 |
| 每页强调色 | 3 处 | 取消次要强调 |
| 每页图表 | 1 个 | 拆页 |
| 图表系列 | 3 条 | 合并/筛选 |
| 表格行 | 6 行 | 拆页/放附录 |
| 每页字数（正文） | 120 字 | 删/拆/改讲稿 |
| 同一标题骨架 | ≤ 50% 页数 | 换构图（poster/editorial/timeline/table/contents） |
| 全大写英文小标签 | ≤ 2 页 | 改中文分区或删 |
| 装饰性两位数编号 | 0 页（除非真实顺序） | 删，或改成真实序号 |

---

## 5. 最小示例

```json
{
  "meta": {
    "title": "把复杂的事，讲清楚",
    "subtitle": "2026 年度复盘",
    "author": "XX 团队",
    "date": "2026-12-03",
    "language": "zh-CN",
    "canvas": "16:9"
  },
  "theme": {
    "palette": "palettes/editorial-ink.json",
    "headingFont": "Noto Sans CJK SC",
    "bodyFont": "Noto Sans CJK SC",
    "monoFont": "JetBrains Mono"
  },
  "slides": [
    { "type": "cover", "kicker": "2026 年度复盘", "title": "把复杂的事，讲清楚", "subtitle": "XX 团队 / 2026.12" },
    { "type": "statement", "title": "真正的问题不是流量，而是留存", "body": "我们把 60% 的预算花在拉新，却只留下 12% 的用户。" },
    { "type": "bullets", "title": "三个结构性变化", "bullets": ["获客成本两年上涨 38%", "用户决策周期缩短到 4.2 天", "内容成为第一触点"] },
    { "type": "closing", "title": "下一步：先做 3 个留存实验", "body": "12 月完成实验设计，1 月跑第一批。" }
  ]
}
```

---

## v1.6 补充字段与约束

| 字段 | 适用页面 | 说明 |
|---|---|---|
| `specVersion` | 顶层 | 可选，建议写 `"1.6"`；用于未来做不兼容迁移时判断。 |
| `tone` | `statement` | `"light"`（默认）或 `"dark"`。v1.6 起 `statement` 真正支持深色结尾页，此前该字段被静默忽略。 |
| `chart.source` / `chart.unit` | `chart` | 结构化字段优先于页面上的文本匹配；`来源：待补 / TODO / 无` 视为缺失。 |
| `chart.annotations[].index` | `chart` | 标注锚定的数据点下标（从 0 开始）；`text` 里的数字必须能由数据推导（原值、两两差值、占比及其补数）。 |
| `chart.barGapWidthPct` | `histogram` | 必须为 `0`；Schema 强制，`audit_chart.py` 也会检查 XML 里的 `<c:gapWidth>`。 |

机器可读契约：`schemas/deck-spec.schema.json`；校验：`node bin/pptx-aesthetic.js validate <spec.json>`。

---

## v1.7 补充：`style`、`display`、`treatment`

### `style` — 气候开关

```json
"style": { "mode": "expressive", "family": "acid-rave" }
```

| 字段 | 取值 | 作用 |
|---|---|---|
| `mode` | `restrained`（默认）/ `expressive` | 切换审计阈值：中性色下限、色相上限、彩色数、满版色块比例、文本密度、对齐线、标题区位 |
| `family` | 见 `style-atlas.md` 的十个家族 | 决定色板、字体策略、版式装置与图片处理；不参与计算，用于自检与文档 |

省略 `style` 时等价于 `restrained`，v1.6 的 spec 不需要改。

### `display` — 一句主张占满版面

```json
{
  "type": "display",
  "tone": "light",
  "kicker": "ACID EDITORIAL / 01",
  "lines": [
    { "text": "NOISE" },
    { "text": "IS A", "color": "accent", "dx": 0.62 },
    { "text": "MATERIAL", "color": "blockAlt" }
  ],
  "size": 138,
  "x": 0.62, "y": 1.46, "w": 9.55,
  "lineHeight": 0.88,
  "tracking": -2,
  "blocks": [{ "color": "blockAlt", "x": 10.62, "y": 0, "w": 2.72, "h": 7.5 }],
  "caption": "整页只允许一句主张。",
  "captionPos": "bottom-left"
}
```

| 字段 | 说明 |
|---|---|
| `lines` | 1–5 行；字符串或 `{text, color, dx, dy, gap, style, stroke, weight, italic, fill}`。所有行共用一个字号：按最长行自动缩到栏宽。 |
| `size` | 28–220pt。54 以上建议收紧 `tracking` 到 −2。 |
| `color` | 语义 token：`text` / `muted` / `accent` / `support` / `paper` / `ink` / `block` / `blockAlt` / `blockThird` / `signal` / `onBlock`；也可直接写 hex。 |
| `blocks` | 硬边实色块（先画，字压在上面）；`color` 同上。用于 18–22% 面积的"一块色"。 |
| `field` | 满版底色 `{color,x,y,w,h}`。有它时页码与图注会自动选可读墨色。 |
| `rotate` | −15…15°，整组文字旋转。 |
| `style: "outline"` | 镂空字：字内填底色、只留描边。**仅 PowerPoint 渲染**，LibreOffice 预览会丢失，验收不要依赖它。 |
| `caption` / `captionPos` | 右下/左下/右上/左上；默认 y = H − 0.92。 |

- 第一行会自动成为真正的 `title` 占位符（大纲视图与读屏可用）。
- 一页只允许一个"过分"的元素：超大字号、旋转、出血块，三选一。

### `treatment` — 双色印图片

```json
"treatment": {
  "type": "duotone",
  "shadows": "#1A0FBF",
  "highlights": "#FF9EBA",
  "gamma": 1.4, "contrast": 1.05,
  "paper": "#F2EDE4", "ink": 0.96,
  "grain": 0.04
}
```

| 字段 | 说明 |
|---|---|
| `type` | `duotone` / `riso` / `none`。`riso` 与 `duotone` 目前同一算法，语义上用于孔版印刷家族。 |
| `shadows` / `highlights` | 两个油墨。线性光空间插值，避免中间调发灰。 |
| `gamma` | >1 压暗中间调；双色图通常 1.3–1.5。 |
| `halftone` | 网点间距 px（2–24）。幻灯片尺度建议 ≥5；小于 3 缩放后成噪点。 |
| `paper` / `ink` | 模拟印在纸上的密度；`ink` 0.9–0.97 保留一点纸色。 |
| `grain` | 0–0.3；0.03–0.06 足够。 |

> **食物图默认不用双色。** 地方美食、日常饮食、市场与鲜艳食材要先保留本色；只有明确的档案、匮乏、纪念叙事才可去色，并在 `direction` 里写明理由。食物去色会删掉“新鲜/成熟/有食欲”的感官信息，见 `references/food-deck-patterns.md`。

输出写入 `<spec 目录>/.pptx-cache/`，按（源图, 参数, mtime）哈希缓存；改参数会自动重算。

直接调用：

```bash
python3 scripts/duotone.py in.jpg out.png --shadows "#0078BF" --highlights "#FF6B8A" \
  --gamma 1.4 --paper "#F2EDE4" --ink 0.96 --grain 0.04
python3 scripts/duotone.py in.jpg out.png --shadows "#1A1A1A" --highlights "#E30613" --halftone 6
```
