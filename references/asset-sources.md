# 公开可用素材与学习资源

> 目标：让 deck 的字体、图标、图片、插画、模板都能**合法商用**，并且知道什么时候必须署名。
> 许可条款会更新；下载前再看一眼源站。本文不是法律意见。

---

## 1. 字体

| 来源 | 许可 | 商用 | 怎么用 |
|---|---|---|---|
| Google Fonts | OFL / Apache-2.0 / Ubuntu Font License | ✅ | 直接下载；随模板再分发字体文件时附许可文本 |
| Noto Sans/Serif CJK | OFL | ✅ | 中文默认；跨平台稳 |
| Source Han Sans/Serif（思源） | OFL | ✅ | 与 Noto 同源；适合品牌/出版 |
| Inter | OFL | ✅ | 拉丁标题/数字；几何感 |
| IBM Plex | OFL | ✅ | 企业/数据；有 Sans/Serif/Mono |
| JetBrains Mono | OFL | ✅ | 代码/数字对齐 |
| LXGW WenKai（霞鹜文楷） | OFL | ✅ | 文化/叙事型 deck |
| Source Serif 4 | OFL | ✅ | 学术/出版 |

**不要**：从系统字体目录拷出字体文件放进模板；来源不明的“免费字体包”；未授权的品牌字体。

> 图片型 deck 的完整版权阶梯（client-owned / commissioned / licensed / public-domain / ai-concept）与 AI disclosure 规则，见 `references/image-led-decks.md` §7。

---

## 2. 图标

| 来源 | 许可 | 风格 | 安装/使用 |
|---|---|---|---|
| Lucide | ISC（部分 Feather MIT） | 线性、1.5–2 px 线宽 | `npm i lucide-static` 或 lucide.dev |
| Tabler Icons | MIT | 线性、统一 2 px | `npm i @tabler/icons` |
| Phosphor Icons | MIT | 多字重（thin→fill） | `npm i @phosphor-icons/web` |
| Heroicons | MIT | 线性/实心，Tailwind 生态 | `npm i @heroicons/react` |
| Material Symbols | Apache-2.0 | 线性/实心，Google 生态 | fonts.google.com/icons |

**用法**：
- 一套 deck 只用一套图标；线宽、圆角、尺寸统一（24/32/40 px）。
- 图标只做“锚点”，不要每个 bullet 都配一个。
- 再分发图标文件时保留许可文本。

---

## 3. 图片

| 来源 | 许可 | 署名 | 限制 |
|---|---|---|---|
| Unsplash | Unsplash License | 不强制，建议 | 不能打包成竞争性图库；不能卖未修改复制品 |
| Pexels | Pexels License | 不强制，建议 | 不能单独转售原图；不能暗示人物/品牌背书 |
| Pixabay | Pixabay Content License | 不强制 | 不能单独转售；广告中可识别人物需模特授权 |
| Wikimedia Commons | 逐文件 | 看具体 CC | CC BY-SA 有传染性；商用模板慎用 |
| The Met Open Access | CC0 | 不强制 | 作品本身版权状态看标注 |
| Smithsonian Open Access | CC0 | 不强制 | 第三方权利除外 |
| NASA | 公共领域（多数） | 不强制 | 标识/徽标/第三方素材除外 |
| Openverse | 聚合，逐文件 | 看具体 | 用 CC0/CC BY 过滤 |

**搜索建议**：
- Unsplash：`minimal office architecture`、`texture paper`、`team working window light`；避免 `business handshake`。
- Pexels：`quiet workspace`、`printing paper`、`city morning`；选“纵向/横向”匹配版式。
- 需要人物时：选背影/手部/环境，避免“假笑握手”；不要用于暗示背书。
- 下载后记录：URL、作者、许可、下载日期，写进 `sources.md`。

---

## 4. 插画

| 来源 | 许可 | 商用 | 注意 |
|---|---|---|---|
| unDraw | 自定义开放许可 | ✅ | 不需署名；**禁止 AI 训练**；禁止打包再分发 |
| Open Peeps | CC0 | ✅ | 人物插画；可改 |
| Humaaans | CC BY 4.0 | ✅ | 需署名；适合人物组合 |
| Storyset | Freepik 许可 | 有条件 | 免费层需署名；商用前看条款 |
| Blush | 自定义 | 有条件 | 部分免费；看具体作者许可 |

> 本 skill 不内置插画文件，避免把“可商用但不可打包”的素材混进交付物。

---

## 5. 设计系统（学习用，不是模板）

| 系统 | 许可 | 可以学什么 |
|---|---|---|
| Material Design 3 | Apache-2.0 / CC BY 4.0 | 色彩角色、字阶、布局、组件状态 |
| IBM Carbon | Apache-2.0 | token 三层结构、网格、数据可视化 |
| U.S. Web Design System | CC0 | 无障碍、间距、政府级可读性 |
| GOV.UK Design System | OGL v3 | 内容优先、表单、可读性 |
| Radix Colors | MIT | 12 级色阶、背景/边框/文本分工 |
| Open Color | MIT | 明度一致的 UI 色板 |
| Tailwind CSS | MIT | 间距/字阶/响应式尺度 |
| Tufte CSS | MIT | data-ink、边注、图表与文本关系 |

**怎么学**：读它们的 token 命名和文档结构，不要复制组件代码/品牌样式；把“方法”转成自己的规则。

---

## 6. 模板

### 可商用但需署名

- **SlidesCarnival**：CC BY 4.0。可商用、可改，但必须保留 `SlidesCarnival` 署名和链接；不能把未修改模板单独转售。
  - 用法：只在 deck 内保留 credits 页；不要把它打包进你的付费模板库。

### 不建议用于商业模板产品

- **SlidesMania**：仅限个人/学校/工作演示，需保留 `SLIDESMANIA.COM` 标记；禁止再分发、转售、收录进数据库。
- **Slidesgo**：免费层需保留 credits；不能转售模板本身。
- **Microsoft Create**：具体条款因模板而异；不要默认可商用。
- **Canva**：禁止把 Canva 模板当作可自由再分发的素材。

### 最稳的做法

自己写原创模板。用本 skill 的 `assets/templates/` 里的原创布局作为起点；需要参考时，只看“结构”，不要复制视觉细节。

---

## 7. 公共领域/开放档案

| 来源 | 许可 | 适合 |
|---|---|---|
| The Met Open Access | CC0 | 艺术、历史、文化 |
| Smithsonian Open Access | CC0 | 科学、历史、设计 |
| Library of Congress | 逐项 | 历史照片、地图、手稿 |
| NASA Image Library | 公共领域（多数） | 太空、地球、科技 |
| Wikimedia Commons | 逐文件 | 地标、人物、事件、图表 |
| Internet Archive | 逐项 | 老书、海报、音频 |
| Europeana | 逐项 | 欧洲文化遗产 |

**注意**：公共领域只覆盖“作品本身”；其中的商标、人物肖像权、隐私权仍可能限制商用。

---

## 8. 素材使用流程

1. **先定需求**：这张图要证明什么？没有它，论点是否成立？
2. **再选来源**：优先 CC0/Unsplash/Pexels；需要特定历史/艺术再查公共领域。
3. **记录元数据**：URL、作者、许可、下载日期、是否修改。
4. **检查限制**：人物/品牌/商标/地图/艺术品。
5. **放入 deck**：等比裁切，不拉伸；统一色调/比例。
6. **写 attribution**：需要署名的，放在图下/最后一页/notes。
7. **交付时附** `sources.md` 或 `THIRD_PARTY_NOTICES.md`。

---

## 9. Attribution 模板

```text
Photo: [Author] / Unsplash
Photo: [Author] / Pexels
Illustration: unDraw (no attribution required)
Icons: Lucide (ISC License)
Template inspiration: SlidesCarnival (CC BY 4.0) — [link]
Data: [Source], [year], [URL], accessed [date]
```

---

## 10. 不要使用的素材

- 带水印的预览图/付费模板截图。
- 从 Google 图片/百度图片直接下载的“不知道来源”的图。
- 品牌 logo、吉祥物、官方海报（除非有书面授权）。
- 可识别人物用于暗示产品背书。
- 未授权字体、破解字体、系统字体文件。
- 用 unDraw 素材训练模型。
- 把 SlidesMania/Slidesgo 模板重新打包出售。
- 用 AI 生成真实人物/名人/品牌 logo 的“近似图”。

---

## 11. 快速链接

- Google Fonts：https://fonts.google.com/
- Noto：https://fonts.google.com/noto
- Adobe Fonts（思源）：https://github.com/adobe-fonts
- Lucide：https://lucide.dev/
- Tabler：https://tabler.io/icons
- Phosphor：https://phosphoricons.com/
- Heroicons：https://heroicons.com/
- Material Symbols：https://fonts.google.com/icons
- Unsplash：https://unsplash.com/
- Pexels：https://www.pexels.com/
- Pixabay：https://pixabay.com/
- Openverse：https://openverse.org/
- Wikimedia Commons：https://commons.wikimedia.org/
- The Met Open Access：https://www.metmuseum.org/art/collection
- Smithsonian Open Access：https://www.si.edu/openaccess
- NASA Images：https://images.nasa.gov/
- unDraw：https://undraw.co/
- Open Peeps：https://www.openpeeps.com/
- Humaaans：https://www.humaaans.com/
- Material 3：https://m3.material.io/
- IBM Carbon：https://carbondesignsystem.com/
- USWDS：https://designsystem.digital.gov/
- GOV.UK Design System：https://design-system.service.gov.uk/
- Radix Colors：https://www.radix-ui.com/colors
- Open Color：https://yeun.github.io/open-color/
- Tailwind：https://tailwindcss.com/
- Tufte CSS：https://edwardtufte.github.io/tufte-css/
