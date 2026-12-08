# 线条与原生图表工艺

> v1.5，2026-12-04。  
> 目标：让 PPT 里的线承担功能，让饼图/环图/柱状/直方图/折线图是**原生、可编辑、可审计**的，而不是截图或装饰。  
> 边界：本文只写方法与实现映射，不复制任何第三方模板、代码、图片或文案。

---

## 1. 先定问题：线不是装饰，图表不是插画

一条线在 PPT 里只应该回答下面七个问题之一。答不上来，就删掉。

| 功能 | 回答的问题 | 典型形式 | 不该出现的地方 |
|---|---|---|---|
| 规则线 / 分隔 | 这两块为什么分开？ | 0.4–0.6 pt 细横线、栏间线 | 标题下划线、每页页眉色带 |
| 路径线 / 带路 | 读者应该按什么顺序看？ | 折线路径、路线图、流程线 | 没有顺序关系的装饰曲线 |
| 括线 / 归组 | 这几个元素属于同一类？ | 轻括号、包围线、端点括号 | 把整页都圈起来 |
| 引线 / 标注 | 这个数字/拐点是什么意思？ | 0.8 pt 引线 + 小圆点 + 12 pt 标注 | 每个数据点都拉一条线 |
| 基准线 / 阈值 | 跟什么比？ | 1–1.5 pt 虚线 + 端部标签 | 没有目标值的“平均线” |
| 网格线 / 刻度 | 怎么读数值？ | 2–4 条极淡水平线 | 密集网格、竖向网格一起上 |
| 包围线 / 轮廓 | 这一组是一个语义单元？ | 1–4 条平滑曲线、轻包围 | 为了“有设计感”画曲线 |

**一条经验：** 一页最多一个“线系统”（route 或 contour），最多 2–3 条引线。线越多，越像流程图，越不像编辑设计。

---

## 2. 线条语法（可直接执行的数值）

| 项目 | 默认 | 允许 | 说明 |
|---|---|---|---|
| 结构线宽 | 0.4–0.6 pt | 0.3–0.75 pt | 分隔、标尺、页脚线；透明度 70–85% |
| 数据线宽 | 1.0–1.6 pt | 0.9–2.0 pt | 路径、折线、基准线；一条线只用一个宽度 |
| 引线宽 | 0.75–0.9 pt | 0.6–1.0 pt | 必须比数据线细，不能抢主角 |
| 端点 marker | 0.08–0.14 in | 0.06–0.18 in | 起点空心、终点实心；不要每个拐点都加 |
| 虚线 | 4–6 pt dash | `dash` / `sysDash` | 只表示“未发生/预测/待验证/阈值” |
| 箭头 | 小三角 | `triangle` / `stealth` | 只在有方向时用；一页最多 2 个 |
| 线的颜色 | ink 或 1 个 accent | palette 内 | 不要给每条线一个新颜色 |
| 透明度 | 结构线 70–85% | 0–90% | 数据线不透明；网格线必须退后 |

### 2.1 线的三个层级

1. **结构层**：标尺、分隔、页脚。0.4–0.6 pt，低对比，透明度 70–85%。它只建立秩序。
2. **数据层**：路径、折线、基准线。1.0–1.6 pt，实色；只给一条主路径 accent。
3. **注释层**：引线、括号、端点标签。0.75–0.9 pt，短、直、不交叉；文字 9–12 pt。

### 2.2 虚线只表达“不确定”

- 已发生 = 实线；未发生/预测 = 虚线；阈值/目标 = 虚线；不要用虚线做“装饰节奏”。
- 一页最多一个虚线系统；实线和虚线同时出现时，底部给一个小图例（实线=已发生，虚线=待验证）。
- 虚线不要和箭头一起用在同一条短引线上；引线要短而实。

### 2.3 箭头只表达“方向”

- 路径末端、流程下一步、标注指向数据点，才用箭头。
- 不要用箭头做“强调”；强调用颜色、字号、留白。
- 箭头大小随线宽：1.2 pt 线配 `triangle`，0.8 pt 引线配小三角；不要巨大箭头。

### 2.4 端点与标签

- 路径起点/终点用空心/实心圆点区分；中间拐点只在需要标注时加小点。
- 标签放在端点外侧，和线端留 0.15–0.25 in；不要压在线或数据标签上。
- 一条线最多 2 个端点标签；其余靠讲稿。

### 2.5 网格线不是装饰

- 折线图只保留 2–4 条水平网格；柱状图可以完全去掉网格，直接标值。
- 竖向网格只在需要读时间/类别边界时保留；不要横竖同时上。
- 参考线用 1–1.5 pt 虚线，标签放端部；不要横跨整页。

### 2.6 禁止清单

- 标题下划线、标题左侧色条、页眉色带。
- 每页都出现的“装饰网格”。
- 无方向的曲线、无节点的长弧线、手绘感涂鸦。
- 3 条以上引线同时指向同一图。
- 线穿过文字、数据标签或图例。
- 用红/绿线单独表示“好/坏”而不给文字说明。

---

## 3. 线条配方

### 3.1 Route：一条能走通的路径

**用途**：流程、动线、用户旅程、改造前后、决策路径。

**结构**：

1. 2–8 个归一化点 `(x,y)`，`0–1` 相对页面 field；建议 4–6 个。
2. 实线 = 已发生；`accentFrom` 之后 = 重点段；`dashedFrom` 之后 = 未发生/预测。
3. 起点空心圆、终点实心圆；中间拐点小实心圆。
4. 端点标签（入口/出口）在外侧；1–2 个引线标注指向拐点。
5. 底部小图例：实线/虚线；只在同时出现时加。

**避免**：路径太曲折、点太多、每个点都有标签、箭头太大。

**demo**：`demo/line-chart-craft.pptx` 第 2 页。入口→转折→停留→出口；鼠尾草 accent 从第 3 段开始；末段虚线。

### 3.2 Contour：一条轻包围线

**用途**：把一组相关元素圈成一个语义单元；表达“场”“范围”“气质”，不是画插画。

**结构**：

1. 1–4 条平滑曲线，每条 3–10 点；`0–1` 相对坐标。
2. 1 条 accent，其余 ink/muted；宽度 1.0–1.6 pt。
3. 起终点小圆点；可选标签 1–2 个。
4. 曲线不要闭合，不要画成云朵/波浪；它应该像一条被拉长的等高线。

**避免**：4 条以上曲线、每条都不同颜色、曲线穿过文字、为了“流动感”而画。

### 3.3 Bracket / enclosure：分组线（v1.5 通过 `addLine` 组合，不单独做页面模式）

- 轻括号/包围线只用于“这 3 个是一组”；不要圈整页。
- 括号端点对齐元素边缘；线宽 0.6–0.8 pt；不要加箭头。
- 如果一组超过 5 个元素，改用留白/底色分组，不要画大括号。

### 3.4 Leader：引线标注

- 先有“问题”，再有标注；标注要回答“为什么重要”，不是重复数值。
- 文字 9–12 pt，注释 9 pt；引线 0.75–0.9 pt；端点 0.08 in 圆点。
- 引线要短、直、不交叉；文字放在数据点外侧，不压线。
- 一图最多 2–3 条；一条最强 callout 足够。

---

## 4. 图表选择：先问题，后类型

| 问题 | 首选 | 备选 | 不要 |
|---|---|---|---|
| 部分与整体，类别 ≤5 | 饼图 / 环图 | 100% 堆叠条 | 3D 饼、8 类饼、两个饼并排比较 |
| 比较大小，类别 ≤8 | 柱状/条形 | 点图 | 饼图、折线图 |
| 时间趋势，系列 ≤3 | 折线 | 面积（慎用） | 每点都标、双 Y 轴无说明 |
| 分布/频数 | 直方图（等宽分箱） | 箱线图、点图 | 柱状图假装直方图、不等宽分箱不说明 |
| 相关关系 | 散点 | 气泡 | 折线连接无序类别 |
| 排名 | 横向条形（排序） | 点图 | 3D 柱、彩虹色 |

### 4.1 饼图 / 环图

- **一个系列，最多 5 类**；4 类最稳。类别多时改用条形。
- 值必须为正；不能有 0 切片；不要用饼图表示负数。
- 直接百分比标签优先；图例放底部，不要右侧远距离图例。
- 环图中心只放一个数字/短标签；不要中心再放图例。
- 不用 3D、不用爆炸片、不用彩虹分类；颜色从 palette 取，最多 4–5 个。
- 如果必须比较两个饼，改成 100% 堆叠条；两个饼并排很难读。

### 4.2 柱状 / 直方图

- **柱状图从 0 开始**；不要截断基线。
- 单系列只用一个 accent 色；不要每根柱不同色。要突出一个柱，用 annotation 或一根不同色，不要彩虹。
- 直接标值；标签放柱顶外侧，深色柱内标签要用浅色。
- 类别 ≤8；类别名太长用横向条形。
- 直方图：等宽分箱、柱间无 gap、类别写区间（0–15 / 15–30…），注明样本量和箱宽。
- 直方图不是柱状图：柱间不能有分类间隙；`barGapWidthPct: 0`。
- 参考线只放一个（均值/目标/阈值）；标签放端部，不要压在柱上。

### 4.3 折线

- 系列 ≤3；只给主角系列 accent，其余 ink/muted。
- 折线可以不从 0 开始（当变化量是故事时）；但要在轴/注释里说明。
- 标端点/拐点，不要每个点都标；一图最多 2 个 callout。
- 网格 2–4 条；线宽 1.5–2.4 pt；数据点 marker 3–5 pt。
- 不要用平滑把真实拐点抹平；`lineSmooth` 只在趋势确实平滑时开。

---

## 5. 图表解剖：一页只留一个结论

```
claim title（结论，不是“XX 趋势”）
  ├─ unit / time range（单位/口径）
  ├─ plot（原生图表）
  │   ├─ direct labels（优先）
  │   ├─ one reference line（可选）
  │   └─ one callout（可选）
  ├─ takeaway（一句“所以呢”）
  └─ source（来源，可编辑文本）
```

- 标题是结论；不要写“预算占比图”。
- 单位/口径写在图上或左下；来源写在右下。
- 直接标签优先于图例；图例只帮助识别系列，不承担读数。
- 一张图只留一个最强 callout；第二个标注必须有独立信息，不能重复。
- 来源必须可编辑，不要做成图片水印。

---

## 6. 标注语法

| 元素 | 默认 | 说明 |
|---|---|---|
| 文字 | 12 pt bold | 一句，≤12 字；不重复坐标轴已给的数 |
| 注释 | 9 pt muted | 口径/时间/样本量；一行 |
| 引线 | 0.8 pt | 从文字框边缘到数据点；短、直、不交叉 |
| 端点 | 0.08 in 圆点 | 必须落在真实数据点上 |
| 位置 | above / below / left / right | 优先放在数据点外侧；不压柱/线/标签 |
| 数量 | ≤3，建议 1 | 超过 3 条，观众开始读线不读图 |

**放置顺序**：先放文字框，再画引线，最后画端点；文字框和注释之间留 0.02 in 以上，避免几何审计判重叠。

---

## 7. 实现映射：PptxGenJS（主路径）

### 7.1 原生图表

```js
slide.addChart(pres.ChartType.bar, data, {
  x, y, w, h,
  chartColors: ["4F6150"],
  showLegend: false,
  showValue: true,
  dataLabelPosition: "outEnd",
  valAxisMinVal: 0,
  valAxisMaxVal: 70,
  valGridLine: { style: "none" },
  catGridLine: { style: "none" },
});
```

- `pres.ChartType` 支持 `bar` / `line` / `pie` / `doughnut` 等；本项目只暴露这四类，避免 3D/雷达等默认。
- 图表是原生对象，内嵌 Excel 数据；在 PowerPoint 里可“编辑数据”。
- 单系列只传一个 `chartColors`；多色会被 PptxGenJS 按数据点分配，导致“彩虹柱”。
- 饼/环图：`showPercent` + `showLegend`；`holeSize` 50–65；`centerLabel` 由页面层叠加，不是图表内置。
- 折线：`lineSize` 1.5–2.4；`lineDataSymbol:"circle"`；`lineSmooth` 慎用。
- 直方图：`ChartType.bar` + `barGapWidthPct:0` + 预先分箱的 categories；PptxGenJS 不做自动分箱。

### 7.2 原生线条

```js
slide.addShape(pres.ShapeType.line, {
  x, y, w, h,
  line: {
    color: "4F6150",
    width: 1.2,
    dashType: "dash",
    beginArrowType: "none",
    endArrowType: "triangle",
    transparency: 0,
  },
});
```

- `dashType`: `solid` / `dash` / `sysDash` / `lgDash` 等。
- `beginArrowType` / `endArrowType`: `none` / `triangle` / `stealth` / `arrow`。
- 线是独立形状；在 PowerPoint 里可选中、改色、改宽。

### 7.3 原生曲线（freeform）

```js
slide.addShape(pres.ShapeType.custGeom, {
  x, y, w, h,
  points: [
    { x: 0, y: 0.5, moveTo: true },
    { x: 0.5, y: 0.2, curve: { type: "cubic", x1: 0.2, y1: 0.5, x2: 0.3, y2: 0.2 } },
    { x: 1, y: 0.4 },
  ],
  fill: { type: "none" },
  line: { color: "4F6150", width: 1.4 },
});
```

- 点坐标是 `0–1` 相对 shape box；曲线用三次贝塞尔，整条曲线是一个可编辑 freeform，不是几十段散线。
- 支持 `arc` / `quadratic`；本项目用 `cubic` 足够。
- 曲线不要闭合；`fill:{type:"none"}`。
- LibreOffice 可渲染；PowerPoint 里可编辑顶点。

### 7.4 覆盖层坐标

- 参考线/标注是**原生形状覆盖层**，不是图表内置对象。
- 本项目用 `chartPlotBox()` 估算绘图区：`left 6% / right 90% (bar) 或 98% (line) / top 1.5% / bottom 85.5%`；按 16:9 校准。
- 这是近似值；**交付前必须在 PowerPoint 里打开确认**，尤其是改了图例位置/轴标签宽度/画布比例后。
- 如果标注落点偏移，优先调 `dx/dy` 或改用 `side:"left/right"`，不要改图表数据。

### 7.5 python-pptx（备选/读取路径）

```python
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE

chart_data = CategoryChartData()
chart_data.categories = ["A", "B", "C"]
chart_data.add_series("Series 1", (42, 27, 31))
slide.shapes.add_chart(
    XL_CHART_TYPE.PIE, x, y, cx, cy, chart_data
)
```

- python-pptx 支持 `PIE` / `DOUGHNUT` / `COLUMN_CLUSTERED` / `LINE` 等；适合读取/修改已有 deck，不是本项目主生成器。
- 官方文档明确：饼图只有一个系列；这是审计规则 `PIE_MULTI_SERIES` 的依据。

---

## 8. Schema 摘要

### 8.1 `linework`

```json
{
  "type": "linework",
  "title": "一条线，先让人看见路径。",
  "kicker": "LINE SYSTEM / 01",
  "linework": {
    "mode": "route",
    "points": [
      { "x": 0, "y": 0.55, "label": "入口", "note": "北门 / 旧仓库" },
      { "x": 0.22, "y": 0.55 },
      { "x": 0.33, "y": 0.27, "label": "转折", "note": "新开口" },
      { "x": 0.62, "y": 0.27 },
      { "x": 0.7, "y": 0.55, "label": "出口", "note": "河岸 / 新动线" },
      { "x": 0.95, "y": 0.55 }
    ],
    "accentFrom": 2,
    "dashedFrom": 3,
    "arrow": true,
    "annotations": [
      { "at": 2, "text": "拐一次，视线才转弯。", "note": "新开口 / 2026.10" }
    ]
  }
}
```

- `mode`: `route` / `contour`。
- `route.points`: 2–8 个，坐标 0–1。
- `contour.paths`: 1–4 条，每条 3–10 点；`tone` = `ink` / `accent` / `muted`。
- `annotations`: ≤3；`at` 是 point index；`side` = `above` / `below` / `left` / `right`。
- `grid`: false 可关闭极淡标尺；默认 3 条竖线 + 1 条底线。

### 8.2 `chart`

```json
{
  "type": "chart",
  "title": "重开之后，停留不是冲高，是变长。",
  "chart": {
    "type": "bar",
    "categories": ["第 1 月", "第 2 月", "第 3 月", "第 4 月", "第 5 月"],
    "series": [{ "name": "平均停留（分钟）", "values": [38, 44, 49, 55, 61] }],
    "unit": "分钟",
    "source": "World Bank / ITU，IT.NET.USER.ZS（CC BY 4.0）",
    "sourceUrl": "https://api.worldbank.org/v2/country/WLD/indicator/IT.NET.USER.ZS",
    "retrieved": "2026-12-04",
    "sourceType": "open-data",
    "showValue": true,
    "dataLabelPosition": "inEnd",
    "dataLabelColor": "#F3EEE4",
    "grid": "none",
    "referenceLine": { "value": 55, "label": "目标 55 分钟" },
    "annotations": [
      { "index": 4, "text": "+23 分钟", "note": "第 5 月 / 第二次到访" }
    ]
  }
}
```

- `type`: `bar` / `column` / `histogram` / `horizontalBar` / `line` / `pie` / `doughnut` / `donut`。
- `categories`: 1–8；`series`: 1–3；values 长度必须一致。
- 饼/环：1 个 series，categories ≤5。
- `layout`: `editorial` / `full`。
- `showLegend` / `legendPos` / `showValue` / `showPercent` / `dataLabelFormatCode`。
- `minValue` / `maxValue` / `majorUnit` / `grid` / `holeSize` / `lineSmooth` / `lineSize` / `lineDataSymbol` / `barGapWidthPct`。
- `referenceLine`: `value` / `label` / `color` / `dashType`。
- `annotations`: ≤3；`series` / `index` / `text` / `note` / `side` / `dx` / `dy` / `color`。
- `centerLabel`: 环图中心 `{ value, label }`。
- `source` / `unit` 必填。

---

## 9. 审计与验收

### 9.1 自动

```bash
python3 scripts/audit_chart.py deck.pptx --json chart.json --md chart.md
```

`audit_chart.py` 检查：

- 是否原生图表、图表类型、系列/类别数量；
- 饼/环是否单系列、≤5 类、值是否为正；
- 柱/线是否 ≤3 系列、≤8 类；
- 3D、数据标签、图例、来源、单位；
- 值长度一致、非数值、重复类别、图表面积。

它不检查：图表是否误导、数据真假、标注是否压线、颜色语义；这些看渲染图。

### 9.2 人工 12 条

1. 标题是不是结论，不是“XX 趋势”？
2. 这张图回答一个问题吗？换一种图会不会更清楚？
3. 饼/环 ≤5 类、一个系列、值为正吗？
4. 柱状图从 0 开始吗？直方图柱间无 gap 吗？
5. 是否只强调一个系列/一个柱/一个拐点？
6. 有直接标签吗？图例是不是可以删？
7. 参考线只有一条吗？标签在端部吗？
8. 标注落在真实数据点上吗？引线穿字了吗？
9. 网格线是否超过 4 条？竖向网格有必要吗？
10. 单位、时间范围、来源都在吗？来源可编辑吗？
11. 图表和标题左边缘对齐吗？底部留白是否足够？
12. 在 PowerPoint 里点图表，能“编辑数据”吗？点线，能改色/改宽吗？

---

## 10. 商用与许可边界

- 本文档原创，CC BY 4.0；示例代码为本项目原创，MIT。
- PptxGenJS 是 MIT；python-pptx 是 MIT。可以使用，但不要复制其文档全文或示例模板。
- 不复制 PPTist（AGPL-3.0）代码；不复制 Power Design / LandPPT 的规则文本或模板；不打包第三方模板、字体、图标、图片。
- 图表数据必须来自用户提供或公开可核验来源：`source` + `sourceUrl` + `retrieved` + `sourceType` 四个字段缺一不可；禁止“虚构/示例/示意”作为数据来源。全量规则见 `references/data-integrity.md`。
- 不使用品牌 logo、官方海报、系统字体、破解字体；字体只引用系统已安装字体，不随包分发。

---

## 11. 参考来源（只读）

- PptxGenJS charts：https://gitbrent.github.io/PptxGenJS/docs/api-charts.html
- PptxGenJS shapes：https://gitbrent.github.io/PptxGenJS/docs/api-shapes.html
- PptxGenJS custom geometry（DeepWiki）：https://deepwiki.com/gitbrent/PptxGenJS/3.3-shapes
- PptxGenJS LICENSE（MIT）：https://github.com/gitbrent/PptxGenJS/blob/master/LICENSE
- python-pptx charts：https://python-pptx.readthedocs.io/en/stable/user/charts.html
- Presenti, chart annotation：https://presenti.ai/blog/annotate-charts-in-presentations/
- Poesius, annotation techniques：https://poesius.com/blog/annotation-techniques-consulting-charts
- Graphtelling, chart annotation：https://graphtelling.com/blog/how-to-annotate-a-chart/
- vocab.design, chart annotation：https://vocab.design/chart-annotation
- arXiv, annotations in visualization：https://arxiv.org/html/2604.07691v1

> 这些来源用于提炼“直接标注优先、引线短而不交叉、一图一个 callout、参考线标签放端部、饼图单系列≤5类”等方法；没有复制其文案、图表或模板。
