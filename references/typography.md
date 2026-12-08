# 字体与排版规范

> 目标：在 16:9 投影、笔记本屏幕、打印 PDF 三种场景下都可读；中文和英文都不“翻车”。

---

## 1. 字体栈（可商用）

### 中文无衬线（默认）

```css
"Noto Sans CJK SC", "Source Han Sans SC", "PingFang SC", "Microsoft YaHei", "WenQuanYi Micro Hei", sans-serif
```

- **Noto Sans CJK SC / 思源黑体**：开源（OFL），跨平台最稳；适合正文、标题、数据。
- **PingFang SC**：macOS 系统字体，显示细腻；Windows 客户机器可能没有。
- **Microsoft YaHei**：Windows 系统字体；投影兼容性好，字形略宽。
- **WenQuanYi Micro Hei**：Linux 回退；不要作为主字体。

### 中文衬线（用于文化/学术/叙事型 deck）

```css
"Noto Serif CJK SC", "Source Han Serif SC", "Songti SC", "SimSun", serif
```

- 适合：历史、文化、出版、学术、品牌故事。
- 不适合：数据密集、投影小字；衬线在小字号下容易糊。
- **不要默认“衬线 + 米色 = 高级”。** 这是 2024–2026 的高频 AI 审美默认；如果品牌没有出版/文化资产，先考虑无衬线或混合字重。

### 拉丁无衬线

```css
"Inter", "Helvetica Neue", "Arial", sans-serif
```

- **Inter**：OFL，几何感强，数字好看；适合标题/数据。
- **Helvetica Neue / Arial**：系统回退；不要在同一个 deck 里混用。

### 等宽

```css
"JetBrains Mono", "SFMono-Regular", "Consolas", "Liberation Mono", monospace
```

- 只用于代码、公式、表格里的数字对齐；不要拿等宽字体排正文。

### 推荐配对

| 场景 | 标题 | 正文 | 备注 |
|---|---|---|---|
| 通用商务 | Noto Sans CJK SC Bold | Noto Sans CJK SC Regular | 最稳，投影友好 |
| 编辑/文化 | Noto Serif CJK SC Bold | Noto Sans CJK SC Regular | 衬线标题 + 黑体正文，对比清楚 |
| 科技/产品 | Inter SemiBold + Noto Sans CJK SC Bold | Inter Regular + Noto Sans CJK SC Regular | 英文用 Inter，中文用 Noto |
| 学术/论文 | Noto Serif CJK SC Bold | Noto Serif CJK SC Regular | 字号要更大，行高 1.5 |
| 数据/咨询 | Inter SemiBold + Noto Sans CJK SC Bold | Inter Regular + Noto Sans CJK SC Regular | 数字用 Inter，表格更整齐 |

> 原则：**最多两套字体家族**。如果要“第三种”，用字重/字号/颜色解决，不要新增字体。

---

## 2. 字阶

以正文 16–18 pt 为基准，比率 1.25–1.5：

| Token | 字号 | 用途 |
|---|---|---|
| `display` | 72 pt | 封面主标题、超大数字 |
| `h1` | 54 pt | 章节页标题、关键数字 |
| `h2` | 40 pt | 内容页大标题 |
| `h3` | 32 pt | 内容页标题 |
| `h4` | 24 pt | 小标题、卡片标题 |
| `body` | 18 pt | 正文（大屏） |
| `body-s` | 16 pt | 正文（信息密集） |
| `caption` | 12 pt | 图注、表注、标签 |
| `footnote` | 10 pt | 来源、页码、法律声明 |

**每页最多 4 个字号。** 如果一页出现 5 种以上，合并层级。

---

## 3. 行高与行宽

| 类型 | 行高 | 行宽 |
|---|---|---|
| 正文（中文） | 1.4–1.5 | 24–34 字 |
| 正文（英文） | 1.35–1.45 | 45–65 字符 |
| 标题（1–2 行） | 1.05–1.2 | 12–18 中文字 |
| 引语 | 1.3–1.4 | 20–28 字 |
| 表格 | 1.2–1.3 | 单元格 ≤ 12 字 |
| 脚注 | 1.3 | 不限制，但 ≤ 2 行 |

**不要**用 1.0 行高排中文正文；字会粘在一起。**不要**用 1.8 行高排标题；会散。

---

## 4. 中文排版细节

1. **避头尾**：句号、逗号、顿号、分号、冒号、问号、叹号不要出现在行首；前引号、前括号不要出现在行尾。
2. **中英文混排**：中文与英文/数字之间可加 1/4 空格（`U+2004`）或 1/8 空格；不要用普通空格，距离太大。
3. **标点挤压**：连续标点（如“。””），在 PPT 里手动调字距，避免出现大洞。
4. **不要 faux bold**：用真正的 Bold/Medium 字重；如果字体没有 Bold，换字体，不要描边。
5. **不要拉伸文字**：用字号/字距调整，不要横向缩放。
6. **数字对齐**：表格里的数字右对齐或小数点对齐；用等宽数字（tabular figures）更整齐。
7. **英文标题**：sentence case（只有首字母和专有名词大写），不要全大写长句。
8. **单位与数字**：数字和单位之间加半角空格（`42 %` 或 `42%` 选一种，全 deck 统一）。
9. **标题换行**：不要把双字词拆到两行（“一个”“我们”“以及”“没有”）。先改文案，再调宽度，最后才降字号；渲染图必须逐页看。
10. **不要每页全大写小标签**：`THE PROBLEM / STRATEGY / THE IDEA` 是 AI deck 的高频 tell。需要分区时用中文短标签，且不要每页都加。

---

## 5. 字号与场景

| 场景 | 正文最小 | 标题最小 | 备注 |
|---|---|---|---|
| 大屏投影（礼堂） | 18 pt | 36 pt | 后排可读 |
| 会议室投影 | 16 pt | 30 pt | 默认 |
| 笔记本/线上会议 | 14 pt | 28 pt | 屏幕近，但仍建议 16 |
| 打印/阅读型 | 11 pt | 24 pt | 可加密度，但要留白 |
| 海报/展板 | 24 pt | 48 pt | 远距离阅读 |

**本 skill 默认**：正文 16–18 pt，内容标题 30–40 pt，封面 54–72 pt，注释 11–12 pt，脚注 9–10 pt。

---

## 6. 字体嵌入与交付

- PPTX 的字体嵌入在不同版本的 PowerPoint/WPS/Keynote 中表现不一致；**不要假设嵌入一定生效**。
- 最稳的做法：用跨平台开源字体（Noto/思源）+ 系统回退栈；交付时附 `fonts.md` 说明。
- 如果必须嵌入：只嵌入许可证允许嵌入的字体（OFL 通常允许嵌入文档）；保留 OFL 文本；不要单独分发字体文件。
- 客户机器没有字体时，回退顺序要写清楚：`Noto Sans CJK SC → PingFang SC → Microsoft YaHei → sans-serif`。

---

## 7. 可商用字体清单

| 字体 | 许可证 | 适合 | 来源 |
|---|---|---|---|
| Noto Sans CJK SC / Noto Serif CJK SC | OFL | 中文正文/标题 | https://fonts.google.com/noto |
| Source Han Sans / Serif（思源黑体/宋体） | OFL | 中文正文/标题 | https://github.com/adobe-fonts |
| Inter | OFL | 拉丁标题/数字 | https://fonts.google.com/specimen/Inter |
| IBM Plex Sans / Serif / Mono | OFL | 企业/数据 | https://github.com/IBM/plex |
| JetBrains Mono | OFL | 代码/数字 | https://www.jetbrains.com/lp/mono/ |
| LXGW WenKai（霞鹜文楷） | OFL | 文化/叙事 | https://github.com/lxgw/LxgwWenKai |
| Source Serif 4 | OFL | 学术/出版 | https://github.com/adobe-fonts/source-serif |

> 不要使用：未授权的商业字体（如某些品牌字体）、从系统里拷出的字体文件、来源不明的“免费字体包”。

---

## 8. 快速检查

- [ ] 全 deck 字体家族 ≤ 2（+1 等宽）
- [ ] 正文 ≥ 16 pt，脚注 ≥ 9 pt
- [ ] 每页角色层级 ≤ 4 层
- [ ] 中文行宽 24–34 字
- [ ] 标题 ≤ 2 行
- [ ] 没有 faux bold / 描边 / 阴影
- [ ] 标点不在行首
- [ ] 数字/单位格式统一
- [ ] 客户机器有字体回退方案

### 标题里的双字词

- “我们 / 一个 / 以及 / 没有 / 可以”被拆到两行，比字号小一号更伤阅读。
- 先改文案；改不动就把标题框加宽 0.2–0.4 in，或降 1–2 pt；仍不行就在 JSON 里用 `\n` 手动断行。
- 不要依赖 PowerPoint/WPS 的自动换行来保护双字词；不同渲染器结果会变。
