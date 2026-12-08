# 全行业广告审美调研与蒸馏

版本 1.3 · 2026-12-04 · 为 `ppt-aesthetic` v2.5.0 建立并修订广告审美层（v1.0 建层；v1.2 补版式节目单；v1.3 补排版语气与溢出）

> 这份文件不是“2026 流行色预测”，也不是把 20 种风格做成 20 套模板。
> 它回答的是：**当一份 deck 要像广告一样有主张、有识别、有工艺时，哪些变量必须被决定，哪些规则可以跨行业迁移，哪些只是品类惯性。**
>
> 所有可核验来源见 `references/aesthetic-sources-2026.json`（83 条，分 A/B/C 三级）。
> 机器可读的风格/行业/版式/线条数据见 `references/aesthetic-atlas.json`。
> 方向解析器：`scripts/aesthetic_router.py`；CLI：`node bin/pptx-aesthetic.js direction ...`。

---

## 0. 结论先行

### 0.1 审美不是“风格”，是约束的可见结果

2025–2026 的奖项与设计系统给出同一个信号：**最有力的视觉，不是加了一个风格，而是主动接受了一个限制。**

- Cannes 2025 Outdoor Grand Prix 之一 KitKat `Phone Break` 没有文字、没有 logo，只把公共场所里的手机换成 KitKat，让“Have a break”被一眼看懂。[S01]
- Cannes 2025 Print & Publishing Grand Prix 的 PENNY `Price Packs` 把价格直接变成包装和货架设计，价格就是版面。[S01]
- Cannes 2026 Outdoor Grand Prix 的 Mercado Livre `Field Barcode` 把 104 米球场变成条形码，媒介本身成为创意。[S03]
- Cannes 2026 Print & Publishing Grand Prix 的 Heinz `Look Familiar?` 几乎只靠一个形状的相似性，评审主席说“在一个痴迷于加更多的年份，最好的作品有删减的自信”。[S03]
- Cannes 2026 Design Grand Prix 的 Apple TV Rebrand 被评审称为“gloriously human-made”，奖励的是光、声、材质和电影感，而不是一套可复制的渐变。[S04]

这些案例的共同点不是“极简”。**是主张被压缩到一个可被瞬间读懂的视觉装置，并且工艺足以支撑它。**

### 0.2 六个结构性转变

| 转变 | 证据 | 对 deck 的意思 |
|---|---|---|
| **从“媒介承载信息”到“媒介就是创意”** | 球场条形码、价格包装、把媒体计划表变成音乐视频 | 封面/章节页不要只放图；让版式、对象、材料本身承担论点 |
| **从“更多”到“删减的自信”** | Heinz 一个形状；KitKat 无字无 logo | 一页只允许一个 claim；删掉不承担证据的装饰 |
| **从“风格滤镜”到“品牌 DNA”** | D&AD 2025 `Brand DNA`；2026 `Defying Category Conventions` | 先找品牌/题材的独特资产，再选风格；不要先选风格再套内容 |
| **从“精致无瑕”到“人做的工艺”** | Apple TV 的 human-made；D&AD `Unmistakably Human`；Riso/手作/档案 | 允许材料、印刷、手、真实照片的证据；不要用 AI 光滑感替代细节 |
| **从“单点 campaign”到“制度/系统”** | AXA `Three Words` 把条款写进约 250 万份合同；One Show 2026 Best of Show | 设计可以是一个流程、一条条款、一个系统，不只是一张海报 |
| **从“单一现代主义”到“多极并存”** | 2026 同时出现 quiet minimalism 与 maximalism / expressive type / collage | 风格不是年代进化，是不同约束下的并行答案；一个 deck 只能选一个主气候 |

### 0.3 三个反趋势（同样重要）

1. **反“AI 高级感”**：米色底、陶土色、衬线标题、细金线、无意义留白，这些不是“高级”，是没有决策。D&AD 2025 的 `Radical Candour` 与 `Unmistakably Human` 都在反对这种可预测的精致。[S05]
2. **反“行业制服”**：科技不是黑紫，医疗不是糖果蓝，金融不是深蓝，食品不是暖米色。D&AD 2026 的 `Defying Category Conventions` 明确把“打破品类代码”作为评审主题。[S06]
3. **反“无意图的极繁”**：2026 的 maximalism 回潮是真的，但评审把它描述为对从众的反拨，不是“把所有东西都堆上”。[S07] 极繁必须有主次、阅读路径和一个安静区。

### 0.4 一句可执行公式

> **审美 = 一个主张 × 一个识别资产 × 一个气候 × 一个网格 × 一个线条纪律 × 一个工艺证据。**

这六个变量缺一个，画面就会退回“模板感”：有主张没识别，像口号；有识别没网格，像拼贴；有网格没工艺，像默认模板；有工艺没主张，像装饰。

---

## 1. 方法与证据分级

### 1.1 样本结构

本次调研不是随机抽样，而是 **purposive sample（目的性样本）**：

- 奖项：Cannes Lions 2025/2026 的 Outdoor、Print & Publishing、Design、Craft、Entertainment；D&AD 2025/2026 Trend Report 与 Annual；One Show 2025/2026；TDC71。
- 设计系统：IBM Carbon、Material 3、Apple HIG、GOV.UK、USWDS、WCAG 2.2。
- 排版/信息设计：Vignelli、Butterick、NN/g、Gestalt、Tufte、FT Visual Vocabulary。
- 风格史：Bauhaus、MoMA 现代海报、Memphis、Met Art Deco、RISO 双色印刷。
- 品牌：Oatly、Liquid Death、Aesop、IKEA、Nike、Apple、Airbnb、Duolingo、Polestar、Patagonia、Whitney、MIT Media Lab、Stripe、Monzo、NHS。
- 中文品牌：喜茶、观夏、花西子、瑞幸。

选择标准是“能看见视觉证据，且能说明一个可迁移的机制”，不是“最近很火”。

### 1.2 证据分级

| 级别 | 定义 | 用法 |
|---|---|---|
| **A** | 奖项官方公告/评审词、设计系统文档、标准、博物馆/印刷手册、品牌官方规范 | 可作为默认规则或硬约束 |
| **B** | 品牌官网/官方案例、设计媒体、有署名的趋势报告 | 可作为风格证据，但需结合场景 |
| **C** | 单一观察、从业者文章、SEO 趋势页 | 只做三角验证，不单独成为规则 |

这份报告中的规则，至少有一条 A 或两条 B 支撑；标注为“本项目判断”的，属于 D 级综合判断，不冒充外部事实。

### 1.3 从证据到规则的蒸馏链

不是“看到一张图 → 说它高级”。每一步都要能复核：

```
观察（case）
  → 机制（它为什么被看懂/被记住）
    → 不变量（跨行业仍然成立的条件）
      → 参数（字号、栏宽、对比度、线宽、色角色）
        → 反模式（什么时候不成立）
          → 测试（audit / 人工检查）
```

例子：

```
Heinz 一个形状
  → 识别依赖“形状资产”而不是 logo
    → 不变量：品牌资产必须在 0.5 秒内可识别，且能脱离产品出现
      → 参数：一个主形状；复制比例 ≥ 60%；不超过 2 个辅助形状
        → 反模式：形状太多、每页换一个、靠文字解释
          → 测试：黑白测试；缩到 1/10 仍可识别；无 logo 测试
```

### 1.4 局限

- 奖项偏向 craft、novelty、英语/欧美作品；不能代表全部市场。
- 品牌案例是“存在证明”，不是因果证明；不能因为 Oatly 用米白就说米白能提高销量。
- 趋势报告描述提交作品中的模式，不做因果推断。
- 本报告不重新分发任何第三方图片；URL 是引用，不是资产授权。
- 24 个行业是“行业簇”，不是穷尽所有子行业；每个簇给出默认与替代，不给出唯一答案。

---

## 2. 奖项与行业正在奖励什么

### 2.1 Cannes Lions 2025–2026：把主张压成一个装置

| 案例 | 年份/奖项 | 视觉机制 | 可迁移规则 | 边界 |
|---|---|---|---|---|
| KitKat `Phone Break` | 2025 Outdoor GP | 无文字、无 logo；把手机换成 KitKat，让公共场景自己说话 | 如果一个画面能承载主张，删掉标题和 logo；让场景做主语 | 需要极高的品牌资产与场景匹配；新品牌不可直接模仿 |
| PENNY `Price Packs` | 2025 Print & Publishing GP | 价格成为包装正面、货架和版面的主角 | 把“利益点”变成视觉结构，而不是写在角落 | 只适用于价格/利益点本身就是主张的品牌 |
| Mercado Livre `Field Barcode` | 2026 Outdoor GP | 104 米球场变成可扫描条形码 | 让媒介的物理属性成为创意；比例/尺度就是构图 | 需要真实媒介与制作，不是平面 mockup |
| Heinz `Look Familiar?` | 2026 Print & Publishing GP | 薯条盒与 Heinz 瓶标的形状相似性；极简文案 | 一个形状 + 一句短文案；减法需要品牌自信 | 没有长期资产积累，减法会变成空洞 |
| Apple TV Rebrand | 2026 Design GP | 光、声、材质、电影感；评审称“human-made” | 工艺证据（真实材质/光/声音）比风格滤镜更有说服力 | 高制作成本；deck 中要用真实素材/细节替代 |
| AXA `Three Words` | 2026 One Show Best of Show | 把“and domestic violence”写进约 250 万份保险合同 | 设计可以进入制度/流程/条款，而不只是传播 | 需要组织权力与法务协作；不是视觉技巧 |
| Spotify `Spreadbeats` | 2025 One Show Best of Show | 把媒体计划 Excel 变成 4 分钟音乐视频 | 找到品类里“最功能化”的界面，把它变成叙事装置 | 需要极强的概念与制作，不是换皮 |

**蒸馏出的四条硬规则：**

1. **一个装置，不是一个风格。** 先问“这张图/这页的视觉装置是什么”，再问“它是什么风格”。
2. **删减必须由资产支撑。** 没有识别资产时，减法会变成空白；有资产时，减法才是自信。
3. **媒介属性是构图资源。** 尺寸、比例、材料、播放环境、货架距离，都可以成为版式参数。
4. **工艺要可见。** 真实照片、真实材料、真实印刷、真实数据，比“高级灰”更能建立信任。

### 2.2 D&AD 2025–2026：从“看起来好”到“改变了什么”

D&AD 2025 的六个主题是：`Sea Change Design`、`Unmistakably Human`、`The Emotive Screen`、`Brand DNA`、`Full Service Creator`、`Radical Candour`。[S05]

D&AD 2026 的六个主题是：`The Constraint is the Idea`、`Institutional Courage`、`Closing the Cultural Chasm`、`The New Attention Grabbers`、`Defying Category Conventions`、`The Brand Hack`。[S08]

把它们翻译成 deck 语言：

| 主题 | 对版面的要求 | 对内容的要求 |
|---|---|---|
| The Constraint is the Idea | 限制字号/栏数/色数，让限制可见 | 主张必须能被一句话说清 |
| Institutional Courage | 不用装饰掩盖立场；标题是句子 | 敢放风险、代价、反方证据 |
| Closing the Cultural Chasm | 真实文化素材，不用符号拼贴 | 说明谁在说话、为谁说话 |
| The New Attention Grabbers | 第一帧/第一页就是海报 | 先给冲突，再给解释 |
| Defying Category Conventions | 只打破一个品类代码，其他保持可读 | 破码要有理由，不是为反而反 |
| The Brand Hack | 把品牌资产变成可复用的装置 | 识别资产要能跨页重复 |

D&AD 2026 的 maximalism 讨论值得单独说：评审室看到大量“loud, expressive, maximalist”的新品牌识别，但把它解释为对“design conformity”的反拨，而不是无限堆叠。[S07] 这意味着：

- 极繁可以用，但必须有 **一个主色/一个主形状/一个阅读路径/一个安静区**。
- 极繁的反面不是极简，是 **无意图**。
- 如果一份 deck 的每一页都在喊，它其实没有主张。

### 2.3 One Show / TDC：字体与系统也是 craft

- One Show 2025 把 Best of Show 给 Spotify `Spreadbeats`：一个功能性的 Excel 媒体计划被转成音乐视频，说明“格式”本身可以成为创意表面。[S09]
- One Show 2026 把 Best of Show 给 AXA `Three Words`：设计进入合同条款，说明“系统”也是设计对象。[S10]
- TDC71 的 170 个获奖作品里，communication design、type design、lettering 并列；NYT Magazine、Pentagram 等获奖，动态海报/品牌字体系统被当作 typographic craft 评判。[S11]

对 deck 的启示：

- **字体不是“选一个好看的”，是声音。** 标题的宽度、字重、字距、对齐方式，决定它是“宣告”“叙述”还是“低语”。
- **系统不是“统一模板”，是可复用的决策。** 一套 deck 的页序、页型、线宽、色角色，应该像品牌系统一样可被复用和审计。
- **动态不是“加动画”，是阅读路径。** 静态稿要能看出运动方向；动态稿不能牺牲可读性。

---

## 3. 风格的底层语法：20 个原型

### 3.1 为什么是 20 个，而不是 200 个

风格史可以列出 200 个名字，但一份 deck 只能执行有限的参数。我们把“可执行的视觉决策”归并成 **20 个风格原型**，再映射到 skill 已有的 **10 个 `style.family`**。

这样做有三个好处：

1. **不膨胀 schema**：不新增 10 个 builder 家族，不新增字体栈，不新增审计分支。
2. **保留风格辨识**：20 个原型在配色、版式、线条、图像政策上仍有明显差异。
3. **可审计**：每个原型都能落到现有 family + palette + layout + line system，能被 `validate_spec` / `audit_*` 检查。

### 3.2 二十个原型总表

| # | 原型 | family | 默认色板 | 主版式 | 线条 | 一句话 | 主要避免 |
|---|---|---|---|---|---|---|---|
| 1 | 瑞士理性 Swiss Rational | `swiss-international` | `swiss-red` | swiss-grid | structural | 网格与字号说话，一个信号红 | 三栏等宽卡片；红色用两次 |
| 2 | 现代编辑 Editorial Modern | `editorial-mono` | `editorial-ink` | editorial-spread | column-rule | 像一篇特稿，标题跨栏、正文单栏 | 每页大图+空话；正文跨三栏 |
| 3 | 静奢材料 Quiet Material | `quiet-luxe` | `quiet-luxe` | object-stage | hairline | 材料、侧光、一个对象 | 黑金渐变；低对比灰字 |
| 4 | 信号波普 Signal Pop | `electric-brights` | `market-pop` | poster-claim | accent-underline | 3 秒一个 claim，硬边高饱和 | 彩虹平均；荧光小字 |
| 5 | 夜间舞台 Night Stage | `ultraviolet-nocturne` | `night-pace` | full-bleed | edge-light | 黑位有层次，一束光 | 紫蓝渐变；全页霓虹 |
| 6 | 工业实用 Industrial Utility | `swiss-international` | `steel-amber` | data-dashboard | axis-grid | 设备、单位、流程、现场 | 蓝色科技渐变；无单位仪表盘 |
| 7 | 有机感官 Organic Sensory | `archive-warm` | `forest-sand` | split-field | hairline | 自然光、材料、手、产地 | 米色+陶土+枯枝三件套 |
| 8 | 包豪斯几何 Bauhaus Geometric | `swiss-international` | `market-pop` | modular-matrix | structural | 圆/方/三角作为结构 | 直接复制包豪斯海报 |
| 9 | 装饰艺术 Art Deco Heritage | `quiet-luxe` | `quiet-luxe` | centered-classical | frame | 几何、金属、对称、舞台感 | 黑金+大理石+羽毛 |
| 10 | 孟菲斯游戏 Memphis Play | `hyper-collage` | `hyper-collage` | broken-grid | bracket | 一件元素故意不守规矩 | 随机彩色碎片；每页都在跳 |
| 11 | 粗野原生 Brutalist Raw | `swiss-international` | `swiss-red` | broken-grid | structural | 系统字体、裸露表格、扫描 | 脏乱；无层级大字 |
| 12 | Y2K 铬感 Y2K Chrome | `y2k-chrome` | `y2k-chrome` | full-bleed | edge-light | 铬、液态高光、界面残片 | 全页镀铬；玻璃拟态 |
| 13 | Riso 独立志 Riso Zine | `riso-zine` | `riso-pink-blue` | zine-overlay | misregistration | 两色套印、纸、错位 1–2mm | 四色照片直接套双色 |
| 14 | 极繁拼贴 Maximal Collage | `hyper-collage` | `hyper-collage` | broken-grid | misregistration | 信息密度，但只有一条阅读路径 | 五种字体；无主次满版 |
| 15 | 动态字体 Kinetic Type | `electric-brights` | `acid-lime` | poster-claim | motion-vector | 字体就是图像，方向就是节奏 | 每页都动；动到不可读 |
| 16 | 新中式 New Chinese | `archive-warm` | `archive-warm` | centered-classical | frame | 宋体、窗格、留白、材料 | 红金+龙纹+书法三件套 |
| 17 | 数据编辑 Data Editorial | `editorial-mono` | `signal-cobalt` | data-dashboard | axis-grid | 标题是结论，图有单位/来源 | 无来源百分比；3D 图表 |
| 18 | 公共现代 Civic Modern | `swiss-international` | `signal-cobalt` | memo-column | structural | 高可读、行动导向、无障碍 | 口号+剪影；蓝色渐变 |
| 19 | 档案传承 Archive Heritage | `archive-warm` | `archive-warm` | editorial-spread | hairline | 真实档案、编号、日期、出处 | 假档案；怀旧滤镜 |
| 20 | 美妆工坊 Beauty Atelier | `quiet-luxe` | `atelier-rose` | object-stage | hairline | 材料微距、真实肤色、色号 | 千禧粉+玫瑰金；过度磨皮 |

### 3.3 风格不是年代服装

每个原型都有一个历史来源，但历史来源不等于“复刻”：

- **Bauhaus** 的核心是“标准格式 + 强对比 + 图像/文字整合”，不是红黄蓝三色滤镜。[S26]
- **Memphis** 的核心是“打破现代主义的单一规则 + 明亮色彩 + 几何 + 不协调排列”，不是随机彩色碎片。[S28]
- **Art Deco** 的核心是“几何化自然 + 机器时代金属 + 干净线条”，不是黑金影楼风。[S29]
- **Riso** 的核心是“有限油墨 + 套印 + 纸”，不是给照片加颗粒。[S30]

**判断一个风格是否被正确使用：** 去掉它的颜色，它是否还有结构？去掉它的装饰，它是否还有主张？如果两个答案都是否，它只是滤镜。

---

## 4. 配色：从“行业色”到角色系统

### 4.1 设计系统给出的硬证据

| 来源 | 规则 | 对 deck 的翻译 |
|---|---|---|
| IBM Carbon | 颜色按 role/token 分配；中性层承载大部分表面，accent 只用于交互/状态 [S14] | 先定 ground/ink/accent/support/signal，再选 hex |
| Material 3 | primary/secondary/tertiary/surface/error 是不同角色，有 light/dark 映射 [S15] | 同一色相可以做 surface，也可以做 on-colour；不要一个 hex 用全页 |
| Apple HIG | 布局由安全区、可读宽度、层级决定 [S16] | 颜色不能弥补版面没有层级 |
| GOV.UK | 黑白承载大部分文字；蓝=链接；红=错误 [S17] | 语义色必须稳定；不要用红色做装饰 |
| WCAG 2.2 | 正文 4.5:1；大字 3:1 [S18] | 这是下限，不是审美建议 |
| USWDS | 用 grade 系统选择可访问值，而不是每个组件新造颜色 [S19] | 用一套色阶，不要每页新 hex |

### 4.2 五个角色，不是五个颜色

| 角色 | 作用 | 预算（参考） | 常见错误 |
|---|---|---|---|
| **ground** | 纸/场/底 | 55–75% | 每页换底色；用纯白/纯黑 |
| **ink** | 正文/标题 | 15–25% | 用 accent 写正文 |
| **accent** | 一个信号/动作 | 3–10% | 给每个标题都加 |
| **support** | 图表/次级信息/材料 | 5–15% | 与 accent 争主 |
| **signal** | 状态/风险/价格/CTA | 2–8% | 语义不稳定（红有时是品牌，有时是错误） |

**60/30/10 不是法律。** 它是“一个主色、一个辅色、一个信号”的默认预算。静奢可以 75/20/5；极繁可以 45/15/40，但必须有主次。

### 4.3 对比度门槛

| 用途 | 最低 | 建议 |
|---|---|---|
| 正文 < 24pt | 4.5:1 | 7:1 更稳 |
| 大字 ≥ 24pt / 粗体 ≥ 18.66pt | 3:1 | 4.5:1 更稳 |
| 非文本 UI/图形边界 | 3:1 | 不要用 0.25pt 线 |
| 小标签 9–11pt | 4.5:1 | 优先 text/textMuted，不用 accent |

**已知坑（来自本项目实测）：**

- `quiet-luxe` 的 accent `#9E7B56` 对纸底 `#F0EEE9` 只有 3.34:1，不能用于 9.5pt 小标签；回退到 `borderStrong` / `textMuted`。
- `market-pop` 的 accent 对纸底 3.05:1；二级文字回退到 `textMuted #717486` 才 4.54:1。
- 深色页的纯白正文会“发光”；用暖白/米白（如 #F2EFE9）更稳。
- 金色小字在投影上几乎必死；金色只做色块/大字号/材料。

### 4.4 十二套配色配方

| 配方 | 色板 | 角色预算 | 适用 | 护栏 |
|---|---|---|---|---|
| 纸+墨+一个信号 | `swiss-red` | 60–70 / 20–30 / 5–10 | 瑞士、公共、研究、建筑 | accent 只做一件事 |
| 冷灰+钴蓝+琥珀 | `signal-cobalt` | 55–65 / 15–20 / 5–8 | 金融、科技、B2B、政务 | 钴蓝做结构，琥珀做信号 |
| 临床冷白+深青 | `clinic-mint` | 60–70 / 15–20 / 8–12 | 医疗、健康、研究 | 语义色只给状态 |
| 纸色+墨+编辑红 | `editorial-ink` | 60–70 / 20–25 / 5–10 | 媒体、文化、特稿 | 纸色不是米色滤镜 |
| 材料暖纸+牛血+鼠尾草 | `archive-warm` | 55–65 / 20 / 10–15 | 文化、地产、茶/香、农业 | 每 3–4 页要有 value break |
| 云舞白+羊绒灰+烟褐 | `quiet-luxe` | 65–75 / 15–20 / 5–10 | 美妆、珠宝、酒店、汽车 | accent 不做小字 |
| 白+海军蓝+琥珀+红 | `market-pop` | 55–65 / 20 / 10–15 / 5–8 | 零售、食品、体育、3C | 琥珀小字回退 textMuted |
| 近黑+暖白+暖信号 | `night-pace` | 70–80 / 10–15 / 5–10 | 娱乐、游戏、酒、夜间 | 黑位保留层次 |
| 钢纸+安全橙+蓝图蓝 | `steel-amber` | 60–70 / 15–20 / 8–12 | 制造、能源、物流 | 安全橙只做状态 |
| 新闻纸+多色块 | `hyper-collage` | 45–55 / 15 / 30–40 | 潮流、音乐、艺术、社交 | 最多 5 色；留安静区 |
| 纸+两色套印 | `riso-pink-blue` | 55–65 / 15 / 15+15 | 独立出版、艺术、咖啡 | 正文不套印 |
| 虚空黑+电蓝+霓虹粉+铬 | `y2k-chrome` | 65–75 / 10–15 / 8–12 | 游戏、音乐、潮牌 | 铬只做一件元素 |

### 4.5 二十四行业的默认与替代

| 行业 | 默认气候 | 首选风格 | 默认色板 | 第二选择 | 主要避免 |
|---|---|---|---|---|---|
| 食品饮料 | sensory-warm | organic-sensory | forest-sand | market-pop | 米色+陶土+衬线默认风 |
| 酒类烈酒 | night-stage | night-stage | night-pace | quiet-luxe | 黑金+大理石 |
| 美妆个护 | quiet-luxe | beauty-atelier | atelier-rose | quiet-luxe | 千禧粉+玫瑰金 |
| 时装奢侈 | quiet-luxe | quiet-material | quiet-luxe | midnight-amber | 黑金万能公式 |
| 科技 SaaS | trust-cool | data-editorial | signal-cobalt | deep-teal | 紫蓝渐变/玻璃拟态 |
| 消费电子 | signal-bright | signal-pop | market-pop | y2k-chrome | 参数卡片墙 |
| 游戏电竞 | night-stage | night-stage | night-pace | y2k-chrome | 全页霓虹/HUD |
| 媒体娱乐 | night-stage | night-stage | night-pace | editorial-ink | 海报拼贴无主图 |
| 体育户外 | signal-bright | signal-pop | market-pop | swiss-red | 黑红火焰 |
| 汽车出行 | quiet-luxe | quiet-material | quiet-luxe | night-pace | 弯道+蓝光 |
| 金融保险 | trust-cool | data-editorial | signal-cobalt | editorial-ink | 深蓝+金币+箭头 |
| 医疗医药 | trust-cool | civic-modern | clinic-mint | deep-teal | 糖果蓝+药片 |
| 教育研究 | editorial-paper | editorial-modern | campus-ink | editorial-ink | 小学彩虹/图标墙 |
| 政府公共 | trust-cool | civic-modern | signal-cobalt | campus-ink | 口号+剪影 |
| 地产建筑 | quiet-luxe | quiet-material | quiet-luxe | steel-amber | 效果图+金色衬线 |
| 旅游酒店 | sensory-warm | organic-sensory | archive-warm | quiet-luxe | 天空蓝渐变 |
| 零售电商 | signal-bright | signal-pop | market-pop | hyper-collage | 商品卡墙 |
| 制造工业 | industrial-utility | industrial-utility | steel-amber | swiss-red | 蓝色科技渐变 |
| 能源公用 | industrial-utility | industrial-utility | steel-amber | deep-teal | 绿色叶子+地球 |
| 电信 | trust-cool | data-editorial | signal-cobalt | market-pop | 信号格+地球 |
| 公益非营利 | editorial-paper | editorial-modern | archive-warm | signal-cobalt | 苦难奇观 |
| 文化博物馆 | editorial-paper | archive-heritage | archive-warm | quiet-luxe | 黑底+细金线 |
| 专业服务 B2B | editorial-paper | swiss-rational | signal-cobalt | editorial-ink | 抽象几何+空话 |
| 农业食品生产 | sensory-warm | organic-sensory | forest-sand | archive-warm | 田园插画+绿色渐变 |

**读法：** 默认是起点，不是制服；第二选择是“同一行业可以有的另一种气候”。真正的选择要看证据、场合、受众，而不是行业标签。

### 4.6 中文品牌四个极端样本

| 品牌 | 配色策略 | 可迁移的 | 不可直接复制的 |
|---|---|---|---|
| 喜茶 | **无品牌彩色**：白纸、纯黑单线、灰阶、中文先行、小程序菜单式细线 [S48] | 用“线”和“留白”做识别；不需要一个品牌色 | 需要极强的线稿资产与高频触点；单张 deck 容易显得空 |
| 观夏 | 材料色：陶土、瓷、玻璃、木、金属；宋体变体、八棱花窗、留白 [S49] | 颜色来自材料，不来自“东方”标签；空间/材料是证据 | 需要真实空间与产品；平面 mockup 会失真 |
| 花西子 | 黛色、松石绿、鎏金、轩窗、雕花、非遗工艺 [S50] | 把工艺/纹样变成结构，不是满版图案 | 容易滑向红金+古风符号堆叠；必须克制 |
| 瑞幸 | 深蓝 + 白鹿头 + 小蓝杯；用蓝色与星巴克绿形成品类对比 [S51] | 一个 object colour + 一个形状，重复到成为视觉锤 | 需要大规模重复；单页使用会像普通蓝色 |

**共同结论：** 中文品牌的高辨识度不来自“中国风元素”，而来自 **一个可重复的资产 + 一个材料/工艺系统 + 一个克制的色彩角色**。

---

## 5. 排版：版面是阅读路径

### 5.1 五个不可违反的排版事实

1. **网格不是装饰，是决策。** Vignelli 的实践把网格、字体、语义结构当作一个系统；网格决定内容如何被读，不是背景纹理。[S20]
2. **行宽决定可读性。** Butterick 指出正文行宽需要控制；长行需要更大字号/行距。[S21] 对 deck：正文 45–75 字符/行；中文 24–40 字/行。
3. **层级不是“大字+小字”。** NN/g 把视觉层级定义为大小、颜色、对比、间距、位置的综合排序；如果所有元素都在强调，就没有层级。[S22]
4. **分组先于装饰。** Gestalt 的 proximity/similarity/closure/common region 解释了为什么“靠近”比“加框”更有效。[S23]
5. **留白是结构。** 留白不是“空着”，是把注意力推到主张上；没有留白的版面，读者不知道先看哪里。

### 5.2 十四种版式

| 版式 | 网格 | 适用 | 避免 |
|---|---|---|---|
| swiss-grid | 12 栏；3/9、4/8、5/7；边距 0.6–1.0in | 封面、目录、数据、政策 | 所有内容塞 12 栏；每页同比例 |
| editorial-spread | 2–4 栏；标题跨栏；正文单栏 | 特稿、案例、文化、研究 | 正文跨三栏；图注混正文 |
| poster-claim | 一个视觉中心；标题 72–160pt；3–8 词 | 封面、转折、社交 OOH | 两个 claim；>20 词 |
| split-field | 50/50、60/40、40/60 | 产品、人物、地点、对比 | 两边都放正文；三重分隔 |
| full-bleed | 满版图/色场；安全区 ≥0.5in | 封面、章节、情绪转折 | 文字压脸部；每页全出血 |
| memo-column | 标签 20–25%；正文 75–80% | 投资/政策/临床/咨询 | 标签与正文同权；>5 行 |
| data-dashboard | 1 主结论 + 3–5 KPI/图 | 年报、运营、金融、能源 | 6 个同权图；3D 环图 |
| comparison-table | 4–6 列；文本左对齐、数字右对齐 | 方案、竞品、财务、规格 | 斑马纹+边框+底色；单元格塞段落 |
| route-timeline | 一条主轴；3–6 节点 | 流程、病史、里程碑、旅程 | 无序列表画时间轴；节点过多 |
| modular-matrix | 2×2、3×2、4×2 | 多案例、多方案、多市场 | 等宽卡片墙；没有比较轴 |
| centered-classical | 中轴对称；正文仍左对齐 | 奢侈品、珠宝、酒店、文化 | 居中长文；每页对称 |
| broken-grid | 底层 12 栏；1–2 个元素越界 | 潮流、音乐、艺术、青年 | 全页无序；每个元素都旋转 |
| zine-overlay | 2–3 层；1–3° 旋转；套印 1–2mm | 独立出版、艺术、音乐 | 四层以上；没有阅读路径 |
| object-stage | 一个对象 30–55%；留白 ≥40% | 产品、珠宝、美妆、汽车 | 对象太小；背景太复杂 |

**设计语法不等于 builder 能力。** 2026-12 的七份验收 deck 把 14 种版式逐条跑过，实际状态是：

- **直接执行（6）**：`editorial-spread` → `editorial`、`poster-claim` → `poster`、`split-field` → `two-column`、`memo-column` → `memo`、`comparison-table` → `table`、`route-timeline` → `timeline`。
- **近似执行（3）**：`swiss-grid` 用 `memo`/`table` 的严格边距近似，`centered-classical` 用 `statement`/`quote` 近似，`broken-grid` 用 `display` 的 field/blocks 近似；能出效果，但不是原生网格对象。
- **条件执行（2）**：`full-bleed` 需要授权图片（`image` 页型），`data-dashboard` 需要真实数据（`chart`/`metrics`）；无图或假数据时应降级，不要用色场冒充全幅图、用 `table` 冒充仪表盘。
- **缺失（3）**：`modular-matrix`、`zine-overlay`、`object-stage` 没有对应页型，必须新增 builder 能力，不能靠文字描述交付。

机器可读状态在 `aesthetic-atlas.json` 的 `execution` / `builder_pages` / `execution_note` 字段；`direction` 输出会打印这三项。校验会拒绝“声称 direct 却没有 builder 页型”的条目。

### 5.3 页型节奏：不要每页同一骨架

一份 8–12 页 deck 至少要有 4 种“页面职能”，否则再好看的模板也会疲劳：

```
封面（一个主张）
  → 证据（图/数据/引语）
    → 转折（反方/风险/限制）
      → 比较（两个方案/前后）
        → 路径（流程/时间）
          → 收束（一个行动）
```

**每 2–3 页换一次构图，但不要每页换风格。** 风格是常量，版式是变量。

### 5.4 字体：三个声音，不是三套字体

| 声音 | 用途 | 字体建议 | 禁止 |
|---|---|---|---|
| **宣告** | 封面、章节、一个 claim | 粗几何无衬线/高反差衬线 | 用细体写大字；用书法写长句 |
| **叙述** | 正文、案例、解释 | 高可读无衬线/宋体 | 正文用 display 字体；行距 <1.2 |
| **证据** | 数据、单位、来源、代码 | 等宽/表格数字 | 用等宽写长段；用斜体做数据 |

**CJK/Latin 混排：**

- 中文标题用宋/黑，正文用黑；不要用书法字体写正文。
- 中英混排按行切换字体，避免一行两套骨架。
- 中文正文 16–18pt（投影），行距 1.5–1.7；英文 14–16pt，行距 1.4–1.6。
- 标题与正文比例：克制 2.2–4×；表现 4–12×；封面 6–12×。

### 5.5 八个常见排版错误

1. **标题是标签，不是句子。** “财务情况”不如“现金流覆盖 1.8 倍，但依赖单一大客户”。
2. **三栏等宽卡片。** 不是网格，是默认模板；没有比较轴。
3. **每页都居中。** 居中只适合短句/对象/仪式感；长文居中会疲劳。
4. **正文跨三栏。** 读者会跳行；正文只在一栏。
5. **图注混进正文。** 图注是证据层，必须独立、字号小、颜色弱。
6. **标题压图脸。** 人像/产品的高细节区不能放字；用低细节区或色块。
7. **字号跳级不够。** 标题/正文只差 1.5×，读者看不出主次。
8. **页面没有“安静区”。** 每个角落都有东西，等于没有重点。

---

### 5.6 版式节目单：为什么审计全绿还是长得一样（v2.4）

v2.3.1 交了 7 份跨行业 deck，`bin all` 全绿、构图审计 97–100。用户看完只说了一句：**第二张的排版几乎都一样**。把 28 页压成结构签名后，批评成立：

| 页位 | v2.3.1 的主导骨架 | 占比 |
|---|---|---|
| 第 1 页 | 居中单栏无装置（poster/cover 家族） | 5/7 |
| 第 2 页 | 左标题 + 竖线 + 右编号轨（editorial） | 3/7 |
| 第 3 页 | 表头 + 3–4 行 + source + takeaway（table） | 6/7 |
| 第 4 页 | 大标题 + 一句正文（statement/closing） | 7/7 |

28 页只有 8 个骨架（29%）；三对 deck 的骨架重合 100%。原因不在审美，在**工具链只审计单页**：`audit_composition` 在单份 deck 内算指纹，`audit_portfolio` 只比前 3 个位置，没有任何检查看“一批 deck 是否共用一套骨架”。

#### 三个概念

1. **网格是节目，不是模板。** Gerstner 把网格定义为“比例调节器”：“最大程度服从规则，同时最大程度可变”。他为《Capital》做的 mobile grid 把同一页分成 1/2/3/4/5/6 栏，同一系统生成多种页面。[S52] Müller-Brockmann 同样把网格写成“系统化、澄清的意志”，而不是一张贴上去的格子。[S53]
2. **节奏来自模块尺寸，不来自换皮。** 复合网格（2+3、3+4、4+6）用模块大小控制阅读速度：小模块加速，大模块减速。[S54] 每页同一骨架的 deck，是“把十二拍从头敲到尾”。
3. **每种网格都有失效模式。** 栏网格容易滑向“单调的栏”，模块网格容易变成“等分盒子”；读者任务决定网格：连续阅读用栏，反复比较用模块。[S55]

#### 五种新页型，对应五种阅读方向

| 页型 | 读法 | 结构 | 不做什么 |
|---|---|---|---|
| `matrix` | 四象限 | 两条**命名**轴 + 四格 + 一个高亮格 | 没有轴标签就不是矩阵，是卡片墙 |
| `ledger` | 纵向扫描 | 无表头带、发丝线分行、数值右对齐 | 不做第二张表格 |
| `stage` | 单物件 | 一个字/数字 220–320pt，边缘只放读法 | 不放第二篇文章 |
| `panel` | 单侧边场 | 4.5in 满高色场，标题进边场 | 两侧都写满 |
| `zine` | 错位叠层 | 三条错位带，±2° | 错位超过 2°，或错位两次 |

#### 可执行的节目单

`scripts/plan_sequence.py` 把页序变成可检查对象：

```
三页窗口内不重复页型 / 网格页（table·ledger·matrix·timeline）≤2 / 表格≤1
至少 1 个色场或物件页 / 第 1 页属封面家族 / 最后 1 页属收束家族
跨 deck：第 2 页页型不得重复；两两页型重合 ≤50%
```

`audit_diversity.py` 在建好之后复核真实骨架（不是页型名）：全局骨架份额 ≤30%、第 2 页起逐位主导率 ≤60%、两两重合 ≤50%。签名只看几何（标题区位、文本栏数、阅读方向、装置），不看颜色和文案，所以“换字不换骨”会被抓出来。

#### 验收结果

| 指标 | v2.3.1（7×4 页） | v2.4.0（7×6 页） |
|---|---|---|
| 唯一骨架 | 8 / 28（29%） | 17 / 42（40%） |
| 最大骨架份额 | 29% | 14% |
| 第 2 页主导率 | 43% | 14% |
| 第 3 页主导率 | 71% | 29% |
| 两两最高重合 | 100% | 50% |
| `audit_diversity` | FAIL | PASS |

**边界**：这套指标只证明“结构不再重复”，不证明每一页都好看；6 页样本仍不足以代表长 deck；`matrix` 的轴标签、`stage` 的物件选择仍是内容判断，脚本只能检查它们是否存在、是否可读。

---

## 6. 线条与图形语法

### 6.1 线是结构/信息，不是装饰

Tufte 的 data-ink 原则：数据墨水应该承载数据，chartjunk 和冗余装饰降低清晰度。[S24] Vignelli 的网格实践：线是结构的一部分，不是叠加的样式。[S20]

对 deck 的直接翻译：

- **一条线必须有一个 job**：分隔、连接、分组、指向、坐标、框定、强调。
- **没有 job 的线，删掉。**
- **线的粗细是层级**：0.5pt 是分隔，1.5–2pt 是结构，3pt 是强调。
- **线的数量是预算**：每页 ≤3 条（不含图表网格）。

### 6.2 十二种线条语法

| 线型 | 重量 | 功能 | 限制 |
|---|---|---|---|
| hairline | 0.5–0.75pt | 分隔信息组/图注/页脚 | 每页 ≤3；不要给每个标题加 |
| structural | 1.5–2.0pt | 标记章节/内容区起点 | 每页 ≤2；≥82% 版心宽才成立 |
| column-rule | 0.5pt | 多栏文本分隔 | 栏间距 ≥0.25in；不要同时加底色 |
| frame | 0.75–1.0pt | 框定证据/展品/卡片 | 只框需要被看作整体的内容；默认直角 |
| bracket | 0.75pt | 把多个对象编成一组 | 每页 ≤2 组；不要包整页 |
| connector | 1.0–1.5pt | 因果/流程/路径 | 每页 ≤3；箭头方向单一 |
| leader | 0.5pt 点线 | 标签/注释连到对象 | 每页 ≤4；不要穿过文字 |
| axis-grid | 0.5pt，20–30% 墨色 | 帮助读值；零基线；单位 | 网格线不多于刻度；柱图从 0 |
| accent-underline | 2.0–3.0pt | 只标一个关键词/结论 | 每页 ≤1；长度 ≤文字宽 |
| edge-light | 不画线；明度/材质边界 | 深色页分隔图像/文字 | 需要真实光源；不要发光描边 |
| misregistration | 1–2mm 偏移 | Riso/独立志的套印语言 | 只用于标题/图形；正文不偏移 |
| motion-vector | 方向/速度/残影 | 静态稿预示运动 | 一个主方向；静态仍可读 |

### 6.3 图表：先问问题，再选图

FT Visual Vocabulary 的核心是“图表类型跟随分析问题”（比较、变化、分布、关系、构成）。[S25]

| 问题 | 图 | 硬规则 |
|---|---|---|
| 比较大小 | 横向条形图 | 从 0 开始；排序；直接标值 |
| 变化趋势 | 折线图 | 时间等距；不要截断轴；标注转折 |
| 构成（小整体） | 饼图 ≤5 片 | 一个系列；从大到小；不要 3D |
| 分布 | 直方图 | 分箱连续；零间隙；标单位 |
| 关系 | 散点图 | 两个轴都有单位；不要用面积误导 |
| 路径/边界 | 线稿/地图 | 方向明确；比例尺；来源 |

**每张图必须有：** 一个结论式标题、一个单位、一个真实来源、一个注释（可选但优先）。没有来源的数字不是证据，是负债。

### 6.4 线条审计清单

- [ ] 每条线能说出 job；说不出的删掉。
- [ ] 结构线 ≥1.8pt 且 ≥82% 版心宽；否则只是装饰。
- [ ] 标题下划线不是默认；只有强调一个关键词时才用 accent-underline。
- [ ] 表格线少于边框；不要斑马纹+全边框+底色三重。
- [ ] 图表网格线不多于刻度；零基线可见。
- [ ] 连接线方向单一；箭头大小 2–3× 线宽。
- [ ] 深色页的边缘光来自真实材质/光源，不是发光描边。
- [ ] Riso 套印只用于标题/图形；正文不偏移。

---

## 7. 媒介：同一审美在不同尺寸的翻译

| 媒介 | 阅读条件 | 核心规则 | 常见错误 |
|---|---|---|---|
| **OOH/海报** | 3–5 秒；10–50m | 一个 claim；3–8 词；高对比；环境即创意 | >20 词；低对比；把海报当信息页 |
| **平面/印刷** | 30 秒–3 分钟 | 减法；一个形状/证据/标题；纸/工艺是内容 | 四色照片套双色；无出处档案 |
| **影片/视频** | 前 2 秒；15/30/60 秒 | 一个转折；品牌结尾落位；关声音也能懂 | 前 5 秒 logo；无字幕 |
| **社交/短视频** | 0.5–2 秒；9:16/4:5 | 第一帧就是海报；字幕在安全区；一个动作 | 横屏裁竖屏；文字贴边 |
| **包装/零售** | 3m 识品类；1m 识品牌；0.3m 读信息 | 一个货架资产；一个品类信号；一个利益点 | 正面 >7 信息块；货架同色 |
| **品牌识别** | 0.5 秒识别；跨触点 | 一个 distinctive asset 反复；色彩是角色系统 | 只换 logo；趋势拼盘 |
| **提案/deck** | 投影 3–10 秒/页；文档 30 秒–3 分钟/页 | 一页一个结论；标题是句子；证据在下一层 | 报告段落直接投屏；三栏卡片 |

**翻译原则：**

1. **同一个主张，不同压缩率。** OOH 压到 3–8 词；print 可以多一个证据；deck 可以多一层解释，但每页仍然只有一个结论。
2. **不要跨媒介直接缩放。** 横屏广告裁成竖屏会丢失构图；海报缩成 deck 会丢失阅读层级。
3. **媒介的物理属性是资源。** 球场、货架、手机屏、投影幕、纸张，都有尺寸/距离/光；这些应该进入构图。

---

## 8. 24 个行业：品类代码、破码与安全区

### 8.1 五个行业簇

| 簇 | 行业 | 共同约束 | 默认审美 |
|---|---|---|---|
| **受监管/信任** | 金融、医疗、政府、B2B、能源 | 证据、合规、可读性、来源 | 冷调、数据编辑、公共现代 |
| **感官/材料** | 食品、酒、美妆、时装、旅游、农业、地产 | 颜色/材料是证据；不能去色 | 暖调、材料、编辑、夜间（酒） |
| **信号/注意力** | 零售、体育、消费电子、游戏、媒体 | 3 秒识别；高对比；一个资产 | 波普、夜间、动态字体 |
| **工业/功能** | 制造、能源、电信、汽车 | 单位、流程、现场、参数 | 工业实用、瑞士、数据 |
| **文化/公共** | 文化、教育、公益、政府 | 真实档案、出处、尊严、无障碍 | 编辑、档案、公共现代 |

### 8.2 品类代码：先识别，再打破

D&AD 2026 的 `Defying Category Conventions` 不是“随便反”，而是“知道规则，然后有理由地打破一个”。[S06]

| 行业 | 品类代码（默认预期） | 可以打破的一个点 | 不能打破的 |
|---|---|---|---|
| 金融 | 深蓝、金币、上升箭头、白皮书 | 用珊瑚/暖色做 object colour（Monzo）[S46] | 数据来源、风险披露、对比度 |
| 医疗 | 糖果蓝、药片、白大褂 | 用真实患者叙事/公共现代（NHS）[S47] | 隐私、尊严、疗效证据 |
| 科技 | 紫蓝渐变、玻璃拟态、3D 球 | 用编辑排版/数据新闻（Stripe）[S45] | 产品可读性、单位、来源 |
| 食品 | 暖米色、木桌、陶土 | 用黑白/重字/娱乐化（Liquid Death）[S34] | 食物保色、真实食材 |
| 美妆 | 千禧粉、玫瑰金、磨皮 | 用科学/反广告（The Ordinary）[S06] | 肤色真实、成分证据 |
| 奢侈品 | 黑金、衬线、留白 | 用粗野/街头/反精致（Balenciaga 式） | 材质、工艺、品牌资产 |
| 教育 | 彩虹、卡通、图标墙 | 用编辑/数据/档案（MIT Media Lab）[S44] | 可读性、年龄适配 |
| 政务 | 蓝红、口号、剪影 | 用真正的服务设计/公共现代（GOV.UK）[S17] | 无障碍、事实、尊严 |

**规则：** 一份 deck 最多打破 **一个** 品类代码；其他部分保持该品类的可读性。打破两个以上，读者会失去方向。

### 8.3 六个行业深潜

#### 食品饮料

- **颜色是证据。** 食物、食材、蒸汽、手，必须保色；不要用双色/黑白处理“刚出锅”的食物。
- **默认气候：** sensory-warm；允许 1 页 night-stage（夜间灶火/酒馆），但不能放封面/引语/结尾。
- **版式：** split-field（左纸右图）、full-bleed（食材特写）、route-timeline（做法/供应链）。
- **避免：** 米色+陶土+衬线三件套；把地方小吃拍成 fine dining 黑盘；三个等宽产品卡。
- **证据：** Oatly 用 off-white + 黑字 + 怪字，拒绝食品品类红黄 [S33]；Liquid Death 用黑白重字把水变成娱乐 [S34]。

#### 美妆个护

- **材料/肤色是证据。** 产品微距、质地、手部、真实肤色；不要统一磨皮/漂白。
- **默认气候：** quiet-luxe；替代：editorial-paper（科学/成分）、signal-bright（年轻/色彩）。
- **版式：** object-stage（产品）、editorial-spread（成分/故事）。
- **避免：** 千禧粉+玫瑰金；裸色低对比文字；把成分做成无证据的“科技感”。
- **证据：** Aesop 用琥珀玻璃/纸标签/材料空间 [S35]；The Ordinary 用“反广告”的科学课拆解 beauty myths [S06]。

#### 金融保险

- **证据优先。** 每个数字有来源、单位、口径；风险不能写成小字。
- **默认气候：** trust-cool；替代：editorial-paper（备忘录）、quiet-luxe（私人银行）。
- **版式：** data-dashboard（主图+3–5 KPI）、memo-column（决策/风险）。
- **避免：** 深蓝+金币+上升箭头；无来源收益图；把风险写成 8pt 脚注。
- **证据：** Stripe 用 slate/white + blurple 角色系统 [S45]；Monzo 用 coral 做 object colour [S46]；AXA 把条款变成设计 [S10]。

#### 科技/SaaS

- **产品/界面是证据。** 真实 UI、真实数据、真实工作流；不要抽象 3D 球。
- **默认气候：** trust-cool；替代：night-stage（发布会）、editorial-paper（思想领导力）。
- **版式：** data-dashboard、swiss-grid、comparison-table。
- **避免：** 紫蓝渐变；玻璃拟态；每个功能一张图标卡。
- **证据：** IBM Carbon 的角色色 [S14]；Stripe 的品牌资产 [S45]；Apple 的产品 hero + 大留白 [S38]。

#### 文化/博物馆

- **档案/展品是证据。** 日期、出处、作者、材质；不要假档案。
- **默认气候：** editorial-paper；替代：quiet-luxe、night-stage。
- **版式：** object-stage、editorial-spread、full-bleed。
- **避免：** 黑底+细金线；把展品裁成装饰；无出处的老照片。
- **证据：** Whitney 的 responsive W + 黑白编辑系统 [S43]；MoMA 现代海报 [S27]；Met Art Deco [S29]。

#### 工业/制造

- **流程/现场/参数是证据。** 设备、剖面、单位、版本号；不要 stock 握手+齿轮。
- **默认气候：** industrial-utility；替代：trust-cool、editorial-paper。
- **版式：** data-dashboard、split-field、route-timeline。
- **避免：** 蓝色科技渐变；无单位仪表盘；装饰性网格。
- **证据：** IBM Carbon [S14]；USWDS 色阶 [S19]；Tufte 数据墨水 [S24]。

---

## 9. 中文品牌与东方审美

### 9.1 喜茶：用“线”代替“色”

喜茶的设计系统是一个极端案例：没有品牌彩色，白纸、纯黑单线、灰阶、中文先行、小程序菜单式细线。[S48]

**可迁移：**

- 一个单线资产可以成为识别核心；不需要每个品牌都有颜色。
- 线稿必须有“手”的痕迹，不能是图标库。
- 留白不是空，是让线成为主角。
- 中文可以先行；不要用英文大写 kicker 冒充国际感。

**不可直接复制：**

- 喜茶有高频触点（杯、袋、店、小程序）反复训练识别；单张 deck 没有这个训练量。
- 线稿资产需要长期积累；临时画几个线框图标会显得廉价。

### 9.2 观夏：材料是颜色

观夏用宋体变体、八棱花窗、留白、东方新摩登、金属/瓷/玻璃材料。[S49] 它的颜色不是“东方色卡”，是材料在光下的颜色。

**可迁移：**

- 先选材料（陶、瓷、玻璃、木、金属），再选颜色。
- 空间/建筑是品牌证据；不要只用平面 mockup。
- 宋体可以做标题，但正文要现代；不要全页书法。

**不可直接复制：**

- 需要真实空间、产品、光影；平面拼贴会失去材料感。
- “留白”需要精确比例；不是把内容删到很少。

### 9.3 花西子：工艺是结构

花西子用黛色、松石绿、鎏金、轩窗、雕花、非遗工艺。[S50] 它的风险是“符号堆叠”，它的机会是“工艺结构”。

**可迁移：**

- 把窗格/雕花变成网格/框线/分割，而不是满版图案。
- 颜色从材料/工艺来：黛色、石绿、金，不是红+金。
- 产品/工艺特写是证据；不要用插画替代真实工艺。

**不可直接复制：**

- 红金+龙纹+书法三件套会立刻变成“国潮模板”。
- 非遗工艺需要真实合作/授权；不能虚构。

### 9.4 瑞幸：一个 object colour + 一个形状

瑞幸用深蓝 + 白鹿头 + 小蓝杯，用蓝色与星巴克绿形成品类对比。[S51]

**可迁移：**

- 一个 object colour 反复出现在产品/包装/门店，比“品牌色用在 logo”更有效。
- 一个形状（鹿头）可以在没有文字时被识别。
- 品类对比不需要复杂：一个颜色 + 一个形状就够。

**不可直接复制：**

- 需要大规模重复；单页使用会像普通蓝色。
- 鹿头是注册商标；不能模仿。

### 9.5 新中式的四条护栏

1. **不要红金默认。** 用黛、石绿、茶、墨、瓷白；金只做小面积材料。
2. **不要符号堆叠。** 一个窗格/一条线/一个材料就够；不要龙、云、鹤、书法全上。
3. **不要伪档案。** 用真实年代/出处/工艺；不要做旧滤镜。
4. **不要书法长文。** 书法只做短标题/一个词；正文用现代黑体/宋体。

---

## 10. 反 AI 味与工艺

### 10.1 十二个 AI 味信号

1. 米色/奶油底 + 陶土色 + 衬线标题 + 细金线（“高级感”默认拼盘）。
2. 紫蓝渐变 + 玻璃拟态 + 3D 球（“科技感”默认拼盘）。
3. 三栏等宽卡片 + 图标 + 两行说明（“ Consulting 模板”）。
4. 每个标题下加一条 0.75pt 下划线。
5. 每页同一个骨架，只换文字。
6. 无来源的百分比、无单位的数字、无日期的数据。
7. 低对比灰字（“看起来高级”，实际读不清）。
8. 假手写、假纹理、假档案、假报纸。
9. 用“极简”掩盖没有内容：大留白 + 一句空话。
10. 用“极繁”掩盖没有主次：满版拼贴 + 五种字体。
11. 图片是 stock 笑脸/握手/齿轮/地球；没有具体地点/人物/材料。
12. 动画是默认淡入/飞入；没有方向/节奏/叙事。

### 10.2 什么算“人做的工艺”

不是“手写字体”，是 **可追溯的具体性**：

- 一张真实照片，有拍摄地点/时间/人物/授权。
- 一个真实数据，有来源/口径/单位/日期。
- 一个真实材料，有材质/工艺/产地。
- 一个真实档案，有编号/年代/收藏地。
- 一个真实版式决定，能说出为什么（不是“看起来好看”）。

**工艺测试（10 条）：**

- [ ] 去掉颜色，版面还有层级吗？
- [ ] 去掉装饰，还有主张吗？
- [ ] 黑白打印，还能读吗？
- [ ] 缩到 50%，标题还能读吗？
- [ ] 遮住 logo，还能认出品牌/题材吗？
- [ ] 每个数字都有来源/单位吗？
- [ ] 每张图都有用途/授权吗？
- [ ] 每页只有一个结论吗？
- [ ] 线条都能说出 job 吗？
- [ ] 最后一页有一个明确行动吗？

---

## 11. 蒸馏结果：v2.3.0 → v2.3.1 的改动

### 11.1 新增

| 文件 | 作用 |
|---|---|
| `references/advertising-aesthetics.md` | 本报告：全行业调研、风格/配色/排版/线条/媒介/行业规则 |
| `references/aesthetic-atlas.json` | 机器可读：20 风格 / 24 行业 / 14 版式 / 12 线条 / 7 媒介 / 12 配色配方 |
| `references/aesthetic-sources-2026.json` | 83 条来源，A/B/C 分级，含 URL/日期/支持点 |
| `scripts/aesthetic_router.py` | 行业+媒介+语气 → family/palette/layout/line；含 atlas 校验 |
| `bin/pptx-aesthetic.js direction` | CLI 入口：`direction --industry ... --medium ... --tone ...` |
| `tests/run_tests.py` | 新增 atlas/router 回归（数量、引用、对比度、解析） |

### 11.2 不新增

- **不新增 `style.family`**：20 个原型映射到现有 10 个 family，避免 builder/schema/audit 膨胀。
- **不新增 palette**：复用现有 20 套；先解决角色分配和对比度，不靠新色板制造新鲜感。
- **不新增 builder 页型**：先用现有 cover/poster/editorial/memo/table/chart/linework 组合；2026-12 验收确认 4 种版式仍缺页型，但本版只把缺口写进 atlas 的 `execution`，不仓促加页型。

### 11.3 为什么

- 用户要的是“审美知识层”，不是“更多模板”。模板越多，选择越廉价。
- 现有 10 个 family 已经覆盖了主要的视觉气候；缺的是“什么时候用哪个、为什么、怎么审计”。
- 新 palette 会扩大对比度回归面；先把 20 套用对，比再加 10 套更有价值。

### 11.4 怎么用

```bash
# 1. 查行业方向
node bin/pptx-aesthetic.js direction --industry finance-insurance --medium deck --tone restrained

# 2. 机器可读
node bin/pptx-aesthetic.js direction --industry food-beverage --medium ooh --json

# 3. 校验 atlas
node bin/pptx-aesthetic.js direction --validate

# 4. 把结果写进 spec 的 style/theme/direction
```

输出会给出：

- `family`（现有 10 个之一）
- `palette`（现有 20 套之一）
- `layout`（14 种之一，含 `execution`：direct/approximate/conditional/missing 与 `builder_pages`）
- `line_system`（12 种之一）
- `type_voice` / `image_policy` / `avoid`
- `evidence`（来源 URL）

---

---

### 11.5 第一次验收：七份 4 页 deck（v2.3.1）

用 router 的默认方向，为食品、美妆、金融、科技、文化、工业、零售各做一份 4 页 deck；不用 stock 图、不编造数字，所有主张都带来源行。七份都跑 `bin all`（validate → build → render → 7 项审计），最终 7/7 退出码 0：

| deck | 方向 | 页序 | 最低分 |
|---|---|---|---|
| 食品与饮料 | organic-sensory / archive-warm / forest-sand | poster → two-column → memo → statement | 100 |
| 美妆个护 | beauty-atelier / quiet-luxe / atelier-rose | cover-type → editorial → table → closing | 95（colour） |
| 金融保险 | swiss-rational / swiss-international / swiss-red | poster → memo → table → statement | 95（colour） |
| 科技 SaaS | data-editorial / editorial-mono / signal-cobalt | cover-type → section → editorial → statement | 95（colour） |
| 文化机构 | archive-heritage / archive-warm / archive-warm | poster → editorial → table → statement | 88（colour，一条 medium） |
| 工业制造 | industrial-utility / swiss-international / steel-amber | poster → memo → table → closing | 95（colour） |
| 零售电商 | signal-pop / electric-brights / market-pop | poster → editorial → table → closing | 100 |

**验收逼出的三个代码缺陷（v2.3.1 已修）**

1. **accent 小字没有回退。** `atelier-rose` 的 `#B76E79` 在纸底只有 3.57:1，`market-pop` 的 `#CC8200` 只有 3.05:1；editorial 的 9pt 编号、cover 的 13pt kicker、contents 的 9pt 编号都在用 accent。修法是 `pickInk` + `shadeToContrast`：先保色相，再逐步加深/提亮到 4.5:1，用于所有小号 accent 文本。
2. **色场方向判错。** `#FCA311` 的亮度 0.469 被当成“深底”，于是把文字提亮成白色，实测只有 1.89:1；按测量对比度选方向后，黑字 10.4:1。修法是 `shadeToContrast` 用 `contrast(white,bg)` vs `contrast(black,bg)` 决定加深还是提亮。
3. **中英文字体被重复计数。** `Noto Serif` 与 `Noto Serif CJK SC` 被算成两个族，双语 deck 稳定报 `FONT_SPRAWL`（5 分）。修法是 `font_family()` 把 `" CJK…"` 折叠回拉丁族；科技 deck 的 AI 味从 5 降到 0。

**验收逼出的一条内容规则**

`colorPolicy: carry` 不是声明，是画面里真的要有色。第一轮食品/美妆/文化都是纸面-only，painted area 中性占 92.1%，`COLOUR_CARRY_NEUTRAL` 直接扣 22 分到 65。修法不是调低审计，而是给封面一个真正的色场：食品换深绿 `poster accent` 后 colour 100；文化换牛血红封面后 88（77.5% 中性，仍有一条 medium，说明 4 页里一页色场还不够）；美妆没有色场页型，改声明 `balanced` 后 95。

规则写成一句话：**type-only deck 若声明 carry，至少要有 1 页真色场或照片；没有就声明 balanced，不要用“低对比高级灰”冒充材料色。**

**验收逼出的版式缺口**

14 种版式里 6 种可直接执行、3 种可近似、2 种有条件、3 种缺失（见 5.2）。这不是文案问题，是 builder 能力问题；验收后已把状态写进 atlas，`direction` 会明确打印 `execution`，避免“纸面 14 种、实际 9 种”。

### 11.6 第二次验收：同质化与修复（v2.4.0）

第一次验收的七份 deck，单页审计全部通过，用户看完只说了一句：**“第二张的排版几乎都差不多。”** 把 28 页压成结构签名后，这句话成立：8 个唯一骨架（29%），第 2 页 3/7 同一 editorial，第 3 页 6/7 表格，第 4 页 7/7 statement/closing，三对 deck 重合 100%。

**修法不是“多换模板”，而是把节奏写进工具链：**

| 层 | 改动 | 验证 |
|---|---|---|
| 页型 | 新增 matrix / ledger / stage / panel / zine（19→24） | 5 个页型全部可构建、可校验；矩阵缺轴直接报错 |
| 度量 | 签名新增 cross / sidepanel / rot2 三个装置 | 矩阵不再与 editorial 同签名（这条是被测试断言逼出来的） |
| 审计 | 标题一致性改为同骨架内比较；新增 SAME_SKELETON / DUPLICATE_SKELETON；新增跨 deck 审计 | 单一骨架 ≥60%、全局份额 >30%、逐位 >60%、两两 >50% 判 FAIL |
| 规划 | `plan_sequence.py`：三页窗口不重复、网格页 ≤2、表格 ≤1、至少 1 个色场页、第 2 页跨 deck 不重复 | 7 份 spec `check` 全过；第 2 页 7 个页型互不相同 |

**结果（同口径 4 页对 4 页）**：唯一骨架 8→14（29%→50%），第 2 页主导率 43%→14%，第 3 页 71%→29%，第 4 页 100%→29%，两两最高重合 100%→50%。6 页全批 42 页 / 17 骨架（40%），每份 6 页 6 骨架，`audit_diversity` PASS。

**边界**：这套指标只证明“结构不再重复”，不证明每页都好看；收束页仍是 43% 的最挤位置；签名不含字号；6 页仍不足以代表长 deck。

### 11.7 第三次验收：溢出与语气（v2.5.0）

第二次验收把唯一骨架从 40% 提到 60%，用户仍然说 “同质化还是太严重”，同时指出 “图表内容溢出了”。这两句指向同一个事实：**结构变了，语法没变**。7 份 deck 的标题族只有 serif / sans 两种，页边距只有 0.55 / 0.68–0.70 两种，页码全在右下，页脚全是 “细线 + 标题 + 页码”；表格行高按固定值算，字体一替换就涨高，`Math.min(5.75, tableBottom+0.42)` 再把 takeaway 压到表上。

| 层 | 改动 | 验证 |
|---|---|---|
| 语气 | 7 套 `VOICES`：margin 0.68–1.24、heading serif/sans/mono、页码 6 位、页脚 6 种、titleScale 0.90–1.18、leading 1.28–1.58 | 7 份 deck 7 种 voice；`audit_diversity` 的 `VOICE_DUPLICATE` 会判 high |
| 溢出 | `fitFontSize` 字符宽度模型 + 贪心断行 + 6% 字体替换余量；到 floor 仍溢出记 `TEXT_OVERFLOW` | 7 份 deck fit 100；合成溢出用例被 `audit_fit` 拦下 |
| 表格 | 三线表、真实行高、数字右对齐、来源去重、takeaway 跟表底 | `renderTable` 输出 `border:none` + 三条线；6 页表格页全部 fit 通过 |
| 图表 | 标签 10–14 pt、类目 >5 隔位、>9 拒绝、不旋转、图例 >2 系列 | `renderChart` 写入 `catAxisLabelFrequency` / `catAxisLabelRotate:0` |
| 密度 | `meta.density` live/dual/document；正文 20/16/12 pt | 7 份 deck 用 dual；正文 16 pt 为下限 |

**结果**：唯一骨架 17→25（40%→60%），最大骨架份额 7%，第 2/3/5 页各 7 种骨架，两两最高重合 50%，7 种 voice 互不相同；7 份 `bin all` 全过，fit 全 100。

**边界**：voice 是参数组合，不是七套模板；字符宽度表是近似，真实字体 metrics 仍可能差 1–2%；6 页样本不能代表长 deck；收束页仍有 2/7 同骨架，需下一轮压到 <20%。

---

## 12. 局限与下一步

### 12.1 已知局限

- **样本偏差**：奖项偏向欧美/英语/craft；中文品牌样本只有 4 个，不足以代表中国广告全貌。
- **因果缺失**：不能证明“某风格导致某效果”；只能证明“某风格在某语境下被评审/品牌采用”。
- **行业粒度**：24 个行业簇不是 24 个细分行业；每个簇内部差异很大（如“医疗”包含器械/药/服务）。
- **审美主观性**：规则能排除已知失败模式，不能保证“好看”；最终仍需人看每一页。
- **文化授权**：风格史中的纹样/字体/工艺， commercial use 需要单独授权；本报告不授予任何第三方资产使用权。
- **版式能力**：v2.4 后 14 种版式全部有页型（9 直接 / 3 近似 / 2 条件 / 0 缺失），但“有页型”不等于“每种都经过真实题材检验”。
- **验收样本量**：两轮验收是 7 个行业簇 × 6 页，不能代表 24 个簇；8 页以上才触发的 value-break / portfolio 规则仍未覆盖。
- **同质化阈值**：30% / 60% / 50% 来自 42 页的分布，是工程设定，不是审美定律。

### 12.2 下一步（建议，不是承诺）

1. **跨行业验收 deck**：已完成两轮各 7 个行业（4 页 / 6 页，见 11.5、11.6）；下一步扩到 12 个行业、8 页，才能触发 value-break 与 portfolio 检查。
2. **收束页变体**：第 6 页仍是 43% 的最挤位置，下一步给收束页加反白 stage、单行 ledger 两种结构。
3. **对比度回归**：把 12 套配方的 accent 小字全部跑一遍 `audit_color`，记录回退规则。
4. **中文样本扩展**：增加 8–12 个中文品牌（茶/香/服饰/餐饮/科技/地方文旅），补足文化维度。
5. **阅读测试**：找 5–8 位非设计读者，测“3 秒主张识别”“标题记忆”“图表误读”，用数据修正规则。
6. **动态/媒介扩展**：目前 deck 为主；OOH/film/social 的规则是“翻译规则”，还需要真实媒介案例验证。

## 附录 A：83 条来源索引

> 完整字段（publisher/date/url/supports）见 `references/aesthetic-sources-2026.json`。
> 这里只列 ID、级别、来源与用途，方便快速定位。

| ID | 级 | 来源 | 用途 |
|---|---|---|---|
| S01 | A | Cannes Lions 2025 第一天 | KitKat 无字无 logo；PENNY 价格包装 |
| S02 | A | Cannes Lions 2025 Craft/Entertainment | 字幕系统；craft 标准 |
| S03 | A | Cannes Lions 2026 第一天 | 球场条形码；Heinz 形状减法 |
| S04 | A | Cannes Lions 2026 Craft/Entertainment | Apple TV human-made；fandom |
| S05 | A | D&AD Trend Report 2025 | 六个主题；anti-design；Brand DNA |
| S06 | A | D&AD 2026 打破品类代码 | Coinbase/The Ordinary 破码 |
| S07 | A | D&AD 2026 Maximalism | 极繁回潮与反从众 |
| S08 | A | D&AD Annual 2026 | 2026 评审室主题 |
| S09 | B | One Show 2025 | Spotify Spreadbeats |
| S10 | B | One Show 2026 | AXA Three Words |
| S11 | A | TDC71 | 字体/动态海报/品牌系统 |
| S12 | A | D&AD Tameko | 字体像织物 |
| S13 | A | D&AD Vigne | 小批量包装/插画/产地 |
| S14 | A | IBM Carbon | 角色色/token |
| S15 | A | Material 3 | primary/secondary/tertiary/surface |
| S16 | A | Apple HIG | 布局/安全区/可读宽度 |
| S17 | A | GOV.UK | 语义色/链接蓝/错误红 |
| S18 | A | WCAG 2.2 | 4.5:1 / 3:1 |
| S19 | A | USWDS | 色阶/token |
| S20 | A | Vignelli Center | 网格/语义结构 |
| S21 | A | Butterick | 行宽/measure |
| S22 | A | NN/g | 视觉层级 |
| S23 | B | IxDF | Gestalt |
| S24 | A | Tufte | data-ink/chartjunk |
| S25 | A | FT Visual Vocabulary | 图表选择 |
| S26 | A | Bauhaus Typography | 标准格式/对比/图文整合 |
| S27 | A | MoMA Modern Poster | 海报史 |
| S28 | A | Design Museum Memphis | 孟菲斯 |
| S29 | A | Met Art Deco | 装饰艺术 |
| S30 | A | RISO dual color | 双色套印 |
| S31 | B | Adobe 2026 trends | 2026 多极趋势 |
| S32 | B | D&AD 2026 themes | 约束/制度/文化 |
| S33 | B | Oatly | 米白+黑字+怪字 |
| S34 | B | Liquid Death | 黑白重字 |
| S35 | B | Aesop | 材料/纸标签 |
| S36 | B | IKEA | 蓝黄货架识别 |
| S37 | B | Nike | 黑白+能量色 |
| S38 | B | Apple | 产品 hero+留白 |
| S39 | B | Airbnb | 珊瑚+摄影 |
| S40 | B | Duolingo | 绿色 mascot |
| S41 | B | Polestar | 北欧克制 |
| S42 | B | Patagonia | 纪实摄影+earth tone |
| S43 | B | Whitney | responsive W |
| S44 | B | MIT Media Lab | 黑白网格 |
| S45 | A | Stripe | slate+blurple 角色系统 |
| S46 | B | Monzo | coral object colour |
| S47 | A | NHS | 机构蓝 |
| S48 | B | 喜茶 | 无彩色/单线/白纸 |
| S49 | B | 观夏 | 宋体/窗格/材料 |
| S50 | B | 花西子 | 黛色/松绿/鎏金/窗 |
| S51 | B | 瑞幸 | 深蓝+鹿头+蓝杯 |
| S52 | A | Gerstner《Designing Programmes》 | 网格是比例调节器；“mobile grid”一页 1–6 栏 |
| S53 | A | Müller-Brockmann 网格哲学（City Tech OER） | 网格是系统化的意志，不是贴上的格子 |
| S54 | B | Smashing《Pressing Matters》 | 复合网格 2+3/3+4/4+6 控制阅读速度 |
| S55 | B | Imprint《Column Grid vs Modular Grid》 | 栏网格→单调栏；模块网格→等分盒子 |
| S56 | C | Baumann 设计随笔：节奏 | “每页同一版式”是节奏失败的标准案例 |
| S57 | C | DeVry《Building Blocks of Functional Design》 | 打破两栏/三栏监狱；尺寸应对应信息价值 |
| S58 | B | JAB：专业 PPT 的布局/字体/颜色规则 | 13.33×7.5 in；外边距 5% 页宽 = 0.67 in |
| S59 | B | Noxi：professional presentation design | 12 栏 / gutter 0.2 in / 8 的倍数 |
| S60 | B | Trypreso：grids & alignment | 网格先于装饰；对齐噪声 |
| S61 | A | Microsoft Support：split body text | AutoFit 只对占位符生效 |
| S62 | A | Microsoft Q&A：AutoFit not working | 手绘文本框不参与 AutoFit |
| S63 | B | SlidesMate：presentation fonts | 缺字体→替换→换行 |
| S64 | B | WPS：text moving to new lines | 字体替换导致换行/间距变化 |
| S65 | B | WPS：演示文稿排版技巧 | 表头 20pt+ / 正文 16pt+ / 宁可减行不缩字号 |
| S66 | B | WPS：排版技巧 | 表格 6–8 行 × 4–5 列 |
| S67 | A | 国家新闻出版行业标准（PDF） | 三线表：顶线/表头细线/底线，无竖线 |
| S68 | B | 华南师大学报排版规范（PDF） | 三线表与数字右对齐 |
| S69 | B | Masnick：lines in tables | 灰横线或无线；Tufte 原则 |
| S70 | A | Tufte：Visual Display（Chs 5/9） | data-ink / 去网格线 |
| S71 | B | Presentation Guild：8H rule | 最小字高 ≥ 屏高 1/50 ≈ 11pt |
| S72 | A | Microsoft accessibility | 正文 18pt+；对比度 |
| S73 | A | W3C clreq | 中文行高 = 字号 + 行距 |
| S74 | A | WCAG 中文 | 长文本 1.5 倍行距 |
| S75 | B | iotools：modular type scale | 1.125 / 1.25 / 1.333 / 1.414 / 1.5 |
| S76 | B | FontFYI：building a type scale | 一份 deck 一条比例 |
| S77 | B | 清华大学出版社《版面设计》（PDF） | 版面率：高=密集、低=安静 |
| S78 | C | UISDC：layout design | 跳跃率=元素尺寸对比 |
| S79 | C | 豆瓣笔记：版面率与跳跃率 | 两个轴的综合判断 |
| S80 | B | Morningstar：data viz responsive | 主刻度 5–7；标签 14/12pt；不旋转 |
| S81 | B | Skillveris：fix overlapping labels | 空间不足降到 2–4 刻度 |
| S82 | B | data.europa：axes/grids/legends | 轴标签最多 8 个 |
| S83 | B | Syncfusion：chart design tips | 单位/格式统一 |

---

## 附录 B：20 个原型的一句话使用条件

1. **Swiss Rational**：你有清晰的主张和数字，愿意让网格说话。
2. **Editorial Modern**：你需要读者停下来读，而不是只看一张图。
3. **Quiet Material**：你有真实材料/产品/光影，愿意让对象占中心。
4. **Signal Pop**：你只有 3 秒，需要一个高对比的 claim。
5. **Night Stage**：你在暗环境/舞台上，需要一个情绪峰值。
6. **Industrial Utility**：你要证明流程、参数、现场，不是讲生活方式。
7. **Organic Sensory**：颜色/材料/产地本身就是内容。
8. **Bauhaus Geometric**：你需要一个现代主义的几何系统，而不是复古滤镜。
9. **Art Deco Heritage**：你有真实的建筑/金属/工艺，不是黑金模板。
10. **Memphis Play**：你要年轻/挑衅，但还能读懂。
11. **Brutalist Raw**：你要反精致，但仍有层级。
12. **Y2K Chrome**：你做游戏/音乐/潮牌，能控制铬的用量。
13. **Riso Zine**：你有独立出版/艺术/咖啡的语境，能接受套印。
14. **Maximal Collage**：你有信息密度，但能给出唯一阅读路径。
15. **Kinetic Type**：你的主张可以变成一个动作/方向。
16. **New Chinese**：你有真实材料/工艺/空间，不是符号拼贴。
17. **Data Editorial**：你的核心是数据，不是氛围。
18. **Civic Modern**：你要让所有人读懂，包括无障碍。
19. **Archive Heritage**：你有真实档案/年代/出处。
20. **Beauty Atelier**：你有真实产品/肤色/质地，不是磨皮。

---

## 附录 C：交付前 30 条检查

### 主张

- [ ] 封面是一句主张，不是主题词。
- [ ] 每页标题是句子，不是标签。
- [ ] 一页只有一个结论。
- [ ] 最后一页有明确行动。

### 识别

- [ ] 有一个可重复的识别资产（形状/字/色/角色/材料）。
- [ ] 遮住 logo 仍能认出品牌/题材。
- [ ] 黑白打印仍能认出。
- [ ] 缩到 50% 仍能认出。

### 配色

- [ ] 角色清楚：ground/ink/accent/support/signal。
- [ ] 正文 ≥4.5:1；大字 ≥3:1。
- [ ] accent 不做小字。
- [ ] 语义色稳定（红=错误/风险，不是装饰）。
- [ ] 颜色承载型题材保色。
- [ ] 8+ 页有 value break。

### 排版

- [ ] 正文 45–75 字符/行（中文 24–40 字/行）。
- [ ] 标题/正文比例 ≥2.2×。
- [ ] 每 2–3 页换构图。
- [ ] 没有三栏等宽卡片墙。
- [ ] 图注/来源独立。
- [ ] 文字不压高细节区。

### 线条

- [ ] 每条线有 job。
- [ ] 结构线 ≥1.8pt 且 ≥82% 版心宽。
- [ ] 标题下划线不是默认。
- [ ] 表格线少于边框。
- [ ] 图表零基线/单位/来源齐全。

### 工艺

- [ ] 每个数字有来源/单位/日期。
- [ ] 每张图有用途/授权。
- [ ] 没有假档案/假手写/假纹理。
- [ ] 没有 stock 握手/齿轮/地球。
- [ ] 没有紫蓝渐变/玻璃拟态默认。
- [ ] 每一页都人工看过 full size。

## 附录 D：来源 URL（可逐条回查）

> 以下 URL 为调研时的公开链接；部分机构会改版/失效，引用时以标题与机构为准。图片/字体/商标不随本报告授权。

- **S01** · Cannes Lions · <https://www.canneslions.com/news/first-winners-announced-at-the-72nd-cannes-lions-international-festival>
- **S02** · Cannes Lions · <https://www.canneslions.com/news/cannes-lions-announces-2025-winners-across-entertainment-and-craft-tracks>
- **S03** · Cannes Lions · <https://www.canneslions.com/news/73rd-cannes-lions-international-festival-of-creativity-announces-first-winners>
- **S04** · Cannes Lions · <https://www.canneslions.com/news/cannes-lions-international-festival-of-creativity-announces-winners-across-the-entertainment-and-craft-track-lions>
- **S05** · D&AD / The Thought Partnership · <https://media.dandad.org/documents/d-ad-2025-trend-report-250929.pdf>
- **S06** · D&AD · <https://www.dandad.org/insights/awards/breaking-category-codes-why-brands-are-ditching-the-rules-of-their-sector>
- **S07** · D&AD · <https://www.dandad.org/work/annual-2026/trends-from-the-jury-rooms/maximalism-is-back-in-design-and-its-needed-more-than-ever>
- **S08** · D&AD · <https://www.dandad.org/work/annual-2026>
- **S09** · Media Update · <https://ww.mediaupdate.co.za/marketing/159104/the-one-show-announces-2025-special-awards-winners>
- **S10** · Ads of Brands · <https://www.adsofbrands.net/en/news/publicis-conseil-three-words-for-axa-wins-best-of-show-at-2026-one-show/10048>
- **S11** · Type Directors Club · <https://tdc.org/news/prestigious-tdc71-winners-announced/>
- **S12** · D&AD · <https://www.dandad.org/awards/professional/2025/239261/tameko/>
- **S13** · D&AD · <https://www.dandad.org/awards/professional/2025/239758/vigne-olive-oil/>
- **S14** · IBM · <https://carbondesignsystem.com/elements/color/overview/>
- **S15** · Google Material Design · <https://m3.material.io/styles/color/roles>
- **S16** · Apple · <https://developer.apple.com/design/human-interface-guidelines/layout>
- **S17** · GOV.UK Design System · <https://design-system.service.gov.uk/styles/colour/>
- **S18** · W3C WAI · <https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html>
- **S19** · U.S. Web Design System · <https://designsystem.digital.gov/design-tokens/color/overview/>
- **S20** · RIT Vignelli Center · <https://www.rit.edu/vignellicenter/>
- **S21** · Matthew Butterick · <https://practicaltypography.com/line-length.html>
- **S22** · Nielsen Norman Group · <https://www.nngroup.com/articles/visual-hierarchy-ux-definition/>
- **S23** · Interaction Design Foundation · <https://www.interaction-design.org/literature/topics/gestalt-principles>
- **S24** · Edward Tufte · <https://www.edwardtufte.com/tufte/books_vdqi>
- **S25** · Financial Times Chart Doctor · <https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary>
- **S26** · Bauhaus-Archiv / Museum für Gestaltung · <https://www.bauhaus.de/en/research/publications/bauhaus-typography/>
- **S27** · The Museum of Modern Art · <https://www.moma.org/documents/moma_press-release_327503.pdf>
- **S28** · The Design Museum · <https://designmuseum.org/memphis>
- **S29** · The Metropolitan Museum of Art · <https://www.metmuseum.org/perspectives/art-deco-textile-and-fashion-design>
- **S30** · RISO · <https://us.riso.com/wp-content/uploads/assets/manuals/a0LA0000001gAtvMAE.PDF>
- **S31** · Adobe Express · <https://www.adobe.com/express/learn/blog/design-trends-2026>
- **S32** · D&AD / The Thought Partnership · <https://www.dandad.org/work/annual-2026>
- **S33** · Oatly · <https://www.oatly.com/>
- **S34** · Liquid Death · <https://liquiddeath.com/>
- **S35** · Aesop · <https://www.aesop.com/>
- **S36** · IKEA · <https://www.ikea.com/my/en/this-is-ikea/about-us/the-ikea-logo-history-and-design-pub55d85f50/>
- **S37** · Nike · <https://www.nike.com/>
- **S38** · Apple · <https://www.apple.com/>
- **S39** · Airbnb · <https://news.airbnb.com/>
- **S40** · Duolingo · <https://design.duolingo.com/>
- **S41** · Polestar · <https://www.polestar.com/uk/news/journal-1>
- **S42** · Patagonia · <https://www.patagonia.com/>
- **S43** · Whitney Museum of American Art · <https://whitney.org/>
- **S44** · MIT Media Lab · <http://www.media.mit.edu/posts/MLBrandPortal/>
- **S45** · Stripe · <https://stripe.com/newsroom/brand-assets>
- **S46** · Monzo · <https://monzo.com/blog/weve-had-a-little-makeover>
- **S47** · NHS England · <https://www.england.nhs.uk/nhsidentity/identity-guidelines/colours/>
- **S48** · Curio / HEYTEA · <https://designbycurio.com/heytea-line-drawing-tea-2012>
- **S49** · 观夏 To Summer · <https://tosummer.cn/cn/about-brand>
- **S50** · Florasis · <https://florasis.com/pages/about-us>
- **S51** · 36Kr · <https://www.36kr.com/p/1722799751169>

---

---

*本报告为 `ppt-aesthetic` v2.5.0 的广告审美层文档。所有外部来源仅作引用；第三方图片/字体/商标不随本 skill 授权。*
