# 许可证与商用边界

> 核验日期：2026-12-03 / 2026-12-04。以下是工程与产品层面的合规梳理，不构成法律意见；涉及大额商业发行时，请让律师复核具体版本与条款。

## 一句话结论

这个 skill 的**原创代码与文档**可以商用；真正需要隔离风险的是三类东西：**别人的代码（AGPL / 自定义许可）**、**别人的模板与品牌资产**、**字体/图标/图片的再分发条款**。本 skill 不打包任何第三方模板或图标；字体只打包 **一套 OFL 授权的 Archivo Black**（见 §2.1）用于跨平台一致性，许可文本随包分发；图片只打包有明确 provenance 的 demo 素材：`demo/assets/` 里有 4 张本次用 AI 生成的概念图（已标注“非真实拍摄、不构成证据”）和 1 张 NASA 公共领域卫星图（已标注 credit/source，仅用于真实照片封面验证）；两者都只用于版式演示，不作为可商用图库再分发。v1.4 的 5 张参考作品图只放在 `demo/tmp-ref/` 做本地颜色分析，**不进入 zip、不上传、不作为交付素材**；它们的版权归原作者。

---

## 1. 参考项目许可证核验

| 项目 | 许可证 | 商用 | 关键义务 / 风险 |
|---|---|---|---|
| Anthropic `skills/pptx` | **Apache-2.0**（仓库内 `LICENSE.txt` 实际文本） | 可以 | 保留版权与许可声明；修改过的文件要注明；如仓库含 NOTICE 需一并保留。**以仓库 `LICENSE.txt` 为准，不要依据二手文章的描述。** |
| PPTAgent / DeepPresenter | **MIT** | 可以 | 保留版权与许可声明；其依赖的 Tavily、MinerU、视觉模型 API 另有商业条款。 |
| PPT-Master | **MIT** | 可以 | 保留版权与许可声明；PyPI 页面明确 MIT。 |
| Presenton | **Apache-2.0** | 可以 | 保留版权/许可/NOTICE；其模板与品牌素材需单独确认。 |
| LandPPT | 官网称 **Apache-2.0**，GitHub 元数据为 NOASSERTION | 需复核 | 以仓库 `LICENSE` 文件为准；未复核前不要直接复制代码。 |
| PPTist | **AGPL-3.0** | 有条件 | 网络服务使用/修改后可能触发源码开放义务。**闭源商业产品不要直接复制其代码**；只学习 schema 思路。 |
| PptxGenJS | **MIT** | 可以 | 保留版权与许可声明；本 skill 通过 npm 依赖使用，不复制其源码。 |
| Power Design | **NOASSERTION / 自定义** | 不建议复制 | 仓库元数据无法自动识别，README 未复述条款。**只借鉴方法，不复制其规则文本、品牌库、代码**；72 个品牌库还涉及商标与风格模仿风险。 |
| slide-agent | **MIT** | 可以 | 依赖中 `@resvg/resvg-js` 为 MPL-2.0（未修改使用即可）；保留 THIRD_PARTY_NOTICES。 |
| Radix Colors | **MIT** | 可以 | 保留版权与许可声明。 |
| Open Color | **MIT** | 可以 | 保留版权与许可声明。 |
| Tufte CSS | **MIT** | 可以 | 保留版权与许可声明；Tufte 的书籍文本本身仍受版权保护，不能摘抄。 |
| Lucide | **ISC**（部分 Feather 图标 MIT） | 可以 | 再分发图标文件时保留许可文本；在 deck 中使用无需逐页署名。 |
| Material Design 3 | **Apache-2.0 或 CC BY 4.0** | 可以 | 保留声明；不要使用 Google 商标暗示背书。 |
| IBM Carbon | **Apache-2.0** | 可以 | 保留声明；IBM 商标除外。 |
| U.S. Web Design System | **CC0**（少量第三方部分除外） | 可以 | 基本无义务；第三方部分看 LICENSE。 |
| `pbakaus/impeccable` | **Apache-2.0** | 可以 | 只参考 anti-slop 方法论；不复制代码/文本。 |
| `Nutlope/hallmark` | **MIT** | 可以 | 只参考 anti-slop 检查项；不复制代码/文本。 |
| `miqdadbadjuber/anti-slop` | **MIT** | 可以 | 只参考 UI 默认值分类；不复制代码/文本。 |
| `Gesso-Build/skills` | **MIT** | 可以 | 只参考 deterministic guard 分类；不复制代码/文本。 |
| `mocasus/unprompted` | **MIT** | 可以 | 只参考 design-gate 结构；不复制代码/文本。 |
| `funboy322/avoid-ai-design` | **MIT** | 可以 | 只参考 AI-tell 分类；不复制文本。 |
| `huzjie/deckforge` | **MIT** | 可以 | 只参考 slide-deck agent 架构；不复制代码。 |
| `superdesigndev/superdesign-skill` | **MIT** | 可以 | 只参考 design-direction 工作流；不复制代码/文本。 |
| `ningzimu/codex-ppt-skill` | **MIT** | 可以 | 只参考 image-first gated workflow；不复制其提示词、脚本、样式或生成图。 |
| `dakjdakd/PPT-Design-DNA` | **Apache-2.0** | 可以 | 保留版权/许可/NOTICE；只参考 Design DNA/Profile 结构；不复制 HTML/CSS/模板/示例图。 |
| `sebyx07/power-point-factory` | **MIT** | 可以 | 只参考 slides-as-code + QA gate；不复制示例 deck。 |
| `CodeHalwell/power-pptx` | **MIT** | 可以 | 可选依赖，仅用于原生转场；保留许可；entrance API 仍 experimental，不作交付承诺。 |
| `@ejsink/pptxgenjs` / `@jsamuel1/pptxgenjs` / `@bapunhansdah/pptxgenjs` | **MIT** | 可以（未采用） | 只做候选评估；未在本项目实测，不替换主依赖，不复制 fork 代码。 |
| Zapion / Mindset / PIXELS / X8 Media / PaneFlow / OKAD | **保留所有权利**（公开网页） | 只读参考 | 只分析版式结构与节奏；不复制模板、图片、文案。 |
| Presented / Liégeois / Jennifer Anderson / The Unspoken Pitch / Presentation Guild | **保留所有权利**（公开网页/作品集） | 只读参考 | 只分析封面、版式、动效语法；不复制图片、文案、模板、品牌资产。 |
| jsonschema（Python，MIT） | MIT | 直接依赖 | 仅用于 `scripts/validate_spec.py`；缺失时脚本退化为结构化兜底校验。 |
| PptxGenJS charts/shapes 文档、DeepWiki custom geometry、python-pptx charts 文档 | 文档版权归原作者；代码 MIT | 只读参考 | 只提取 API 事实与图表/线条语法；不复制示例代码、模板或文档全文。 |
| Presenti / Poesius / Graphtelling / vocab.design / arXiv annotation 研究 | **保留所有权利**（公开文章/论文） | 只读参考 | 只提炼“直接标注优先、引线短而不交叉、一图一个 callout、参考线标签放端部”等方法；不复制文案、图表或研究原文。 |

### 需要特别记住的三条

1. **PPTist 是 AGPL-3.0**。它很适合学习“页面 JSON schema + 编辑器承载”的思路，但不适合把代码直接搬进闭源商业产品。若要做 SaaS，要么遵守 AGPL 开放相应源码，要么购买商业授权/重写。
2. **Power Design 的许可证无法自动识别**。它的“20 条原则”作为设计思想可以学习，但不要复制其 `principles/design-principles.md` 文本，也不要把 72 个品牌样式打包进商业模板库。
3. **Anthropic pptx skill 实际是 Apache-2.0**，商用可行；但本 skill 仍然选择“只学结构、不抄文本”，避免衍生作品边界争议，也保持自己的规则体系。

---

## 2. 素材许可证速查

### 字体（可商用）

#### 2.1 本包实际捆绑的字体

| 文件 | 家族 | 许可证 | 来源 | 义务 |
|---|---|---|---|---|
| `fonts/ArchivoBlack-Regular.ttf`（89 KB） | Archivo Black | **SIL Open Font License 1.1**，全文见 `fonts/OFL.txt` | `github.com/google/fonts`（ofl/archivoblack） | 随包保留 OFL 文本；不得单独售卖字体文件；**修改版不得使用保留字体名 "Archivo"**；字体本身不因嵌入 PPTX 而改变许可 |

说明：捆绑它是因为 Linux 上没有 Arial Black / Helvetica Neue，`fc-match` 会把它们回落到文泉驿正黑，导致大字页的中文与拉丁文一起变成同一款黑体。PDF/PPTX 中嵌入该字体属于 OFL 允许的文档嵌入；若你要再分发字体文件本身，必须同时带上 `fonts/OFL.txt`。

| 来源 | 许可证 | 注意 |
|---|---|---|
| Google Fonts | OFL / Apache-2.0 / Ubuntu Font License | 可商用、可嵌入文档；**再分发字体文件**时要带许可文本；不能单独售卖字体文件。 |
| Noto Sans CJK / Source Han Sans | OFL | 可商用；保留 OFL 文本；修改版不要使用保留字体名。 |
| Inter / IBM Plex / JetBrains Mono / LXGW WenKai | OFL | 同上。 |
| 系统字体（PingFang SC / Microsoft YaHei） | 随系统授权 | 在客户机器上可用，但**不要把字体文件打包进模板**。 |

### 图标（可商用）

| 来源 | 许可证 | 注意 |
|---|---|---|
| Lucide | ISC | 可商用；再分发图标文件时保留许可。 |
| Tabler Icons | MIT | 可商用；保留许可。 |
| Phosphor Icons | MIT | 可商用；保留许可。 |
| Heroicons | MIT | 可商用；保留许可。 |
| Material Symbols | Apache-2.0 | 可商用；保留声明。 |

### 图片（可商用，但有边界）

| 来源 | 许可证 | 注意 |
|---|---|---|
| Unsplash | Unsplash License | 可商用、无需署名；不能把图片打包成竞争性图库；不能售卖未修改的复制品。 |
| Pexels | Pexels License | 可商用、无需署名；不能单独转售原图；不能暗示人物/品牌背书。 |
| Pixabay | Pixabay Content License | 可商用、无需署名；不能单独转售；含可识别人物用于广告时需模特授权。 |
| Wikimedia Commons | 逐文件（CC0 / CC BY / CC BY-SA 等） | 必须逐张核对；CC BY-SA 有传染性，商用模板中慎用。 |
| The Met Open Access | CC0 | 可商用；作品本身若仍在版权期需看标注。 |
| Smithsonian Open Access | CC0 | 可商用；第三方权利除外。 |
| NASA | 公共领域（多数） | NASA 标识、徽标、第三方素材除外；NASA 不背书；demo 用图已按 NASA Media Usage Guidelines 标注 credit。 |
| Openverse | 聚合搜索，逐文件许可 | 用 CC0 / CC BY 过滤；不要只看“免费”。 |

### 插画

| 来源 | 许可证 | 注意 |
|---|---|---|
| unDraw | 自定义开放许可 | 可商用、无需署名；**禁止用于 AI 训练/微调**；禁止打包再分发。因此本 skill 不内置 unDraw 素材，只建议终端用户按需使用。 |

### 模板

| 来源 | 许可证 | 注意 |
|---|---|---|
| SlidesCarnival | CC BY 4.0 | 可商用，但必须保留署名/链接；不能把未修改模板单独转售。若要用，必须在 deck 内保留 credits。 |
| SlidesMania | 自定义 | 仅限个人/学校/工作演示，需保留 `SLIDESMANIA.COM` 标记；**不允许再分发、转售、收录进数据库**。不适合作为商业模板产品素材。 |
| Slidesgo | 免费层需署名，付费层可去 | 不能转售模板本身；免费层需保留 credits。商业模板产品慎用。 |
| Microsoft Create | 需看具体条款 | 不要默认“可商用”；模板中的图片/字体可能另有条款。 |
| Canva | 禁止 | 不要把 Canva 模板当作可自由再分发的素材。 |

---

## 3. 本 skill 的许可策略

- `scripts/`、`palettes/` 中的原创代码与 JSON：**MIT**（含 v1.5 `audit_chart.py` 与 linework/chart 生成逻辑）。`palettes/archive-warm.json` 是原创 palette，不是从第三方作品提取的品牌色；参考页只用于验证“暖 ground / material / support / signal”的关系。你可以用于商业项目、修改、分发。
- `references/`、`SKILL.md`、`README.md` 中的原创文档：**CC BY 4.0**。你可以商用、改写，只需保留来源说明。
- `assets/templates/` 中的原创模板：**CC BY 4.0**；如果你要把模板作为付费产品单独售卖，建议替换为你的商业 EULA。
- 第三方依赖（pptxgenjs、jszip、python-pptx、Pillow、jsonschema、LibreOffice）各自保留原许可证；本 skill 不复制其源码。v1.5 图表/线条只调用 PptxGenJS 的公开 API，不复制其示例代码或文档全文。
- 图表数据由用户提供或来自公开可核验来源；demo 中的“Atelier North”数据是虚构示例，已在来源行标注。

> 如果你要把**这个 skill 本身**作为付费产品出售，建议把根目录 `LICENSE` 换成商业 EULA，并保留 `LICENSES.md` 作为第三方声明。MIT 允许客户再分发，不适合作为“付费 skill”的唯一许可。

---

## 4. 商用前的 18 项检查

1. 模板里有没有客户/第三方品牌 logo、商标、品牌色？——有书面授权再用。
2. 图片里有没有可识别人物？——不要用于暗示背书；广告用途需模特授权。
3. 字体文件是否被打包进模板？——只嵌入许可允许的字体，或改用系统字体回退。
4. 图标是否保留许可文本？——再分发图标文件时保留 ISC/MIT/Apache 声明。
5. 是否复制了书/文章/别人的 SKILL.md，或 anti-slop 仓库的规则文本/代码？——重写，不摘抄、不复制代码。
6. 是否使用了 AGPL 代码（如 PPTist）？——闭源产品不要直接复制。
7. 是否使用了 Power Design 的品牌库/规则文本？——不要打包；只学方法。
8. 是否使用了 SlidesMania/Slidesgo 模板？——不要进入商业模板库；SlidesCarnival 需署名。
9. 是否用 unDraw 素材训练模型？——明确禁止。
10. AI 生成图片是否包含真实人物/品牌？——避免；保留生成记录与提示词。
11. 是否标注了数据来源？——图表、统计数据、引用都要有 source。
12. 是否给客户交付了“可编辑源文件 + 许可清单”？——建议随附 `THIRD_PARTY_NOTICES.md`。
13. 是否跑过 `audit_style.py`，并把 AI 味指数与遗留项写进交付说明？——建议 ≤30，且 critical/high 有书面理由。
14. 是否跑过 `audit_composition.py`，并把构图分与遗留项写进交付说明？——建议 ≥80，且 medium warning 有书面理由。
15. 图片型 deck 是否跑过 `audit_image.py --strict`，每张图有 purpose/sourceType/license/credit/alt？——AI 概念图必须有 disclosure + `notEvidence`；客户/图库图必须有合同/授权；NASA 等公共领域图要有 sourceUrl/credit，且不得暗示背书。
16. 动效 deck 是否跑过 `audit_motion.py`，并在目标 PowerPoint 实机播放？——原生 entrance 不作承诺；Morph 必须实机预览；导出 PDF 确认无动画也能读。
17. 是否跑过 `audit_color.py`，并把 neutral/chromatic 面积、彩色家族数、colour-field 页数写进交付说明？——建议 ≥85；单页 ≤2 个彩色家族；照片色不得算作品牌色；`MONOCHROME` 是 low，不是硬失败。
18. 是否跑过 `audit_layout.py`，并检查 0.55 in 安全边距、title zone 数、栏宽比、图片面积？——建议 ≥85；50/50 只在真对比时保留；一张图 <12% 页面时，要么放大，要么删掉。

---

## 5. 参考链接

- Anthropic skills LICENSE：https://raw.githubusercontent.com/anthropics/skills/main/skills/pptx/LICENSE.txt
- PPTAgent：https://github.com/icip-cas/PPTAgent
- PPT-Master（PyPI，MIT）：https://pypi.org/project/ppt-master/0.1.0/
- Presenton：https://github.com/presenton/presenton
- LandPPT：https://github.com/sligter/LandPPT
- PPTist LICENSE（AGPL）：https://raw.githubusercontent.com/pipipi-pikachu/PPTist/master/LICENSE
- PptxGenJS：https://github.com/gitbrent/PptxGenJS
- Power Design：https://github.com/inematds/power-design
- slide-agent：https://github.com/ghassenbrg/slide-agent
- Radix Colors LICENSE：https://raw.githubusercontent.com/radix-ui/colors/main/LICENSE
- Open Color：https://yeun.github.io/open-color/
- Tufte CSS LICENSE：https://raw.githubusercontent.com/edwardtufte/tufte-css/master/LICENSE
- Lucide LICENSE：https://lucideicons.co/license/
- Material Design 3：https://m3.material.io/get-started
- IBM Carbon：https://github.com/carbon-design-system/carbon
- USWDS：https://designsystem.digital.gov/documentation/code-guidelines/
- Unsplash License：https://help.unsplash.com/en/articles/2612315-can-i-use-unsplash-images-for-personal-or-commercial-projects
- Pexels License：https://www.pexels.com/license/
- Pixabay License：https://pixabay.com/service/license-summary/
- unDraw License：https://undraw.co/license
- SlidesCarnival License：https://www.slidescarnival.com/faqs
- SlidesMania License：https://slidesmania.com/copyright-and-legal-information/
- Google Fonts FAQ：https://developers.google.cn/fonts/faq?hl=zh-cn
- codex-ppt-skill LICENSE：https://raw.githubusercontent.com/ningzimu/codex-ppt-skill/main/LICENSE
- PPT-Design-DNA：https://github.com/dakjdakd/PPT-Design-DNA
- power-point-factory LICENSE：https://raw.githubusercontent.com/sebyx07/power-point-factory/main/LICENSE
- power-pptx：https://github.com/CodeHalwell/power-pptx
- power-pptx PyPI：https://pypi.org/project/power-pptx/2.14.0/
- @jsamuel1/pptxgenjs：https://www.npmjs.com/package/@jsamuel1/pptxgenjs
- @ejsink/pptxgenjs：https://www.npmjs.com/package/@ejsink/pptxgenjs
- NASA images/media guidelines：https://www.nasa.gov/nasa-brand-center/images-and-media/
- NASA Earthdata data use：https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-use-guidance

### 审美 / 编辑设计参考（只读方法）

- eCampusOntario, Graphic Design and Print Production Fundamentals：https://ecampusontario.pressbooks.pub/graphicdesign/chapter/3-3-compositional-principles-strategies-for-arranging-things-better/
- International Typographic Style reference：https://chrislemke.github.io/website_designs/examples/International_Typographic_Style.html
- Adobe layout basics：https://www.adobe.com/learn/illustrator/web/layout-basics
- 4As Jay Chiat Awards：https://www.aaaa.org/event/jay-chiat-awards-2025/
- San Diego Ad Club, how to win advertising awards：https://www.sandiegoadclub.com/blog/how-to-win-advertising-awards/
- Hypermatic, agency award entry workflow：https://www.hypermatic.com/articles/pitchdeck-agency-award-entry-presentation-workflow-in-figma/
- GitHub Blog, how we illustrate：https://github.blog/engineering/how-we-illustrate-at-github/
- Modular type scale：https://sajjad.me/blog/modular-type-scale
- Piktochart, asymmetrical balance：https://piktochart.com/blog/asymmetrical-balance/

这些页面只用于提炼“层级、张力、工艺、案例结构”等方法；不复制原文、图片、模板或版式文件。它们各自的版权/许可仍归原作者。

### 图片型 / 动效参考（只读方法）

- Presented award-winning presentation design：https://presented.co.uk/award-winning-presentation-design/
- Liégeois / The Special Event Company：https://www.liegeoisdesigns.com/portfolio/the-special-event-company-20-b7a3c
- Jennifer Anderson / Genie IPA：https://www.jenniferandersondesign.com/portfolio/genie-ipa-presentation-deck
- The Unspoken Pitch / Stork：https://www.theunspokenpitch.com/stork
- Presentation Guild / Orlagh Finegan：https://presentationguild.org/playing-powerpoint-st-paddy039s-day-orlagh-finegan/
- Microsoft Morph：https://support.microsoft.com/zh-CN/PowerPoint/morph-transition-tips-and-tricks
- BrightCarbon visual storytelling with animation：https://www.brightcarbon.com/wp/wp-content/uploads/2025/05/BrightCarbon-Visual-Storytelling-With-Animation-Summary-ATD-2025.pdf
- animation principles for presentations：https://lobehub.com/skills/dylantarre-animation-principles-presentations

### 反 AI 味 / 设计方向参考（只读方法）

- impeccable：https://github.com/pbakaus/impeccable
- hallmark：https://github.com/Nutlope/hallmark
- anti-slop：https://github.com/miqdadbadjuber/anti-slop
- Gesso anti-slop：https://github.com/Gesso-Build/skills
- unprompted：https://github.com/mocasus/unprompted
- avoid-ai-design：https://github.com/funboy322/avoid-ai-design
- deckforge：https://github.com/huzjie/deckforge
- superdesign-skill：https://github.com/superdesigndev/superdesign-skill
- Zapion agency deck examples：https://www.zapion.com/blogs/advertising-agency-deck-examples
- Mindset agency deck design：https://mindsetagency.com/creative-agency-deck-design/
- PIXELS ad agency pitch deck：https://www.pixelswithin.com/post/ad-agency-pitch-deck-design-that-wins-clients
- X8 Media capabilities deck：https://x8media.com/advertising-agency-capabilities-deck/
- PaneFlow creative agency presentation：https://paneflow.com/creative-agency-presentation-examples/
- OKAD agency deck case study：https://www.okad.fr/en/portfolio/advertising-agency-deck-design/
