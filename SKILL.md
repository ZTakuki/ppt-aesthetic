---
name: ppt-aesthetic
description: Create, redesign, and audit presentation decks with a design-system approach, 12 native-document layout frameworks (consulting issue, investment memo, clinical pathway, academic poster, agency case, editorial feature, photo essay, product launch, data story, policy brief, architecture review, workshop), a 24-industry advertising-aesthetic atlas (20 style archetypes, 14 layouts, 12 line systems, 7 media), a switchable 10-family style system (Swiss, acid, Y2K, riso, collage, electric, nocturnal, quiet-luxe, editorial, archive), an explicit anti-AI-flavor pass, a layout programme that keeps a multi-deck series from collapsing into one skeleton, a seed-driven variation layer (composition / detail / ground) with narrative arcs and an asset-recipe audit, composition/colour/layout/asset audits, cross-deck homogeneity audits (including rigid-template detection), seven typographic voices, a build-time text-fit audit, image-led and motion variants, type-led covers, memo pages, food/local-cuisine colour rules, cross-industry subject/colour routing, duotone image treatment, native linework, and editable charts. Use when the user asks for a PPT, deck, slides, 汇报, 答辩, 提案, 路演, 课程展示, 开题, 简历, 美化/改版 existing slides, or says a deck looks ugly, generic, flat, old-fashioned, or "AI-made". Produces native editable PPTX, a rendered preview, geometry/AI-flavor/composition/colour/layout/chart/render audits, and a one-command pipeline (validate → build → render → audit).
license: MIT (code) / CC BY 4.0 (documentation)
version: 2.6.1
---

# PPT Aesthetic

A design-system workflow for decks that look intentional rather than generated.

**Separate five things that most AI PPT tools mix together:** content structure, design system, composition, rendering, and evaluation. You make the aesthetic calls; the scripts make geometry, text fitting, contrast, chart structure, and file generation deterministic — and the audits tell you when a rule was broken.

- Version history and rationale: `CHANGELOG.md`
- Why each rule exists and how much to trust it: `references/evidence-base.md`

---

## v2.6.1：渲染审计修归属，Windows 补上解释器，第三方声明对齐包内容（2026-12-08）

补丁版，不改版式能力。三处：两处在"审计会不会说错话"，一处在"Windows 上建出来的 deck 会不会悄悄丢配色"。

- **`audit_render.py` 的溢出归属**。窗口是"形状框 ±6 px"，而堆叠文本块之间只有 0.02 in（≈2.4 px），相邻块的抗锯齿边缘、与文字同色的发丝线/路线都会落进窗口被算成本形状的溢出。现在按三条规则归属：装饰线（宽或高 ≤3 px 的非文本形状）先遮掉；再按 8-邻接连通域判断，只有 ≥20% 像素落在框内才算本形状；若某连通域 ≥80% 落在另一个文本框内，判给那个形状。真实溢出的字形与框内墨迹相连，所以仍会报。正对照（故意溢出 7 px、溢进邻居框）补丁前后同点同值；6 份 v2.6 验证 deck 逐项一致；回归 135/135。
- **仍然存在的两个缺口**（写在这里，免得以后误以为全绿）：对角线路线段穿过文本框时仍会被算作文本溢出（需线段栅格化，不是 bbox）；单行文字的小幅垂直越界会被"细直线视为引线"的启发式降级成 `TEXT_TIGHT`(info)，报级偏低。
- **`THIRD_PARTY_NOTICES.md` 与包内容矛盾**。原文说"不捆绑任何字体文件"，但包内带 `fonts/ArchivoBlack-Regular.ttf`（OFL 1.1，`fonts/OFL.txt` 随包）。已改为"恰好捆绑 1 个 OFL 字体"并单列义务。`LICENSES.md` §2.1 原本是对的。
- **Windows 上 `build_deck.js` 写死 `python3`**。主题补丁 `patch_theme.py` 与图像处理两处 spawn 用的是硬编码 `"python3"`，而 Windows 只有 `python`／`py`；失败只打一句 warning，PPTX 照常写出但**配色退回默认主题**。2.5.2 修过 `npm run` 的那批，build 里这两处是漏网的。现在统一走 `PY = process.env.PYTHON || (win32 ? "python" : "python3")`，失败提示点名脚本与解法。

---

## v2.6.0：变化层（同质化是结构问题，不是配色问题）（2026-12-05）

v2.5.2 的 7 份跨行业 deck 用新量具重测：唯一粗骨架 25（60%）、细粒度 29（69%）、**刚性页面组 3/19 = 16% → FAIL**。原因在代码里：每个页型的 x / w / colW / lineY 都是常量，`theme.voice` 只改页边距和字体；Tier 2 写了"别默认 50/50"，但 spec 里没有字段能表达比例。这一版加了一层**与页型无关**的变化轴，并把量具补到能看见"同骨架且几何完全相同"。

- **三条独立轴**（`scripts/lib/variation.js`）：`composition`（ratio / align / titleZone / gutter / anchor）、`detail`（numbering / divider / ornament）、`ground`（plain / tint-band / field-left / field-right / split-band / dot-field）。解析优先级 = 页面显式 > `meta.variation` deck 默认 > 由 deck seed 决定的确定性循环（同一 spec 永远同结果，相邻页不重复）。`meta.variation: false | "off"` 冻结整层，退回 v2.5.2 几何。
- **叙事弧**（`plan_sequence.py`）：`meta.arc` 六条弧（problem-solution / chronicle / thesis-evidence / contrast / zoom-in / catalogue）各带 beats / prefer / must / forbid；`arc_violations()` 校验声明的弧在页序里读得出来，batch 检查"过半 deck 同弧"即 FAIL。
- **素材策略**（`scripts/audit_assets.py`，新）：按页型映射素材类，跨 deck 查配方撞车；检查 `imageBrief` 的 sourceType / license / credit / disclosure / alt。
- **量具**：`page_signature.py` 新增 `fine()` / `geometry_vector()`；`audit_diversity.py` 新增 `rigidity()` 与 `RIGID_TEMPLATE`（high）；`audit_composition.py` 新增 `occupied_cells()` / `effective_regions()` / `ink_ratio`，deck 级 `SINGLE_BLOCK_DECK` / `FRAGMENTED_DECK` **只报不罚**——AeSlides 的 KL 消融显示，只优化可验证的安全指标会让策略熵塌缩成"模板式生成"。
- **结果**：既有 7 份 deck 唯一粗骨架 28（67%）、细粒度 36（86%）、刚性 0/14 = 0% → PASS；新 6 份主题 deck（36 页）细粒度 32（89%）、刚性 1/18 = 6% → PASS。回归 **135/135**。
- 来源、许可分级与可信度判断见 `references/variation.md`；只用公开来源的**结论与机制**，没有复制或改写任何受版权保护的模板、主题、提示词或代码。

---

## v2.5.2：门禁不再假绿（2026-12-05）

外部评估（2026-12-05）逐条比对代码后指出：汇总层会把崩溃的审计当成“-”放过，颜色/版式/图表审计的 verdict 被 CLI 用分数重算覆盖，依赖清单缺 numpy/scipy，Windows 上 `npm run` 仍写死 `python3`。这一版只修收口，不改版式能力。

- **verdict 归还给脚本**：`bin all` 现在对每项审计都写 `--json` 并读回结构化结果，脚本说 PASS/WARN/FAIL 就是结果；CLI 不再用 85/70 重算。`audit.py`、`audit_composition.py` 补上 `verdict` 字段（按 SKILL 门禁：geometry ≥85 且无 high；composition ≥80 且 10 页以上 ≥4 fingerprints）。`audit_style.py` 的 `verdict` 改为机器值并保留 `label` 中文。
- **崩溃 = ERROR，不再放行**：脚本非零退出且没有 payload 时记 `ERROR`，`all` 与 `audit` 都以退出码 4 结束；表格下方打印最后两行原因。
- **依赖写全**：`requirements.txt` 补 `numpy` / `scipy`（`audit_render.py` 的图像比对要用），60 秒上手改为 `pip install -r requirements.txt`。
- **`bin doctor`**：逐项检查 node / python / pptx / PIL / jsonschema / numpy / scipy / soffice / pdftoppm，缺什么、属于哪一层（core / render）一次说清。
- **Windows 一致**：`package.json` 的 22 条 npm script 改走 `bin/runpy.js`，不再硬编码 `python3`。
- 回归见 CHANGELOG 2.5.2；本版不再声称“7 套 voice”，`VOICES` 是 7 套 + `studio` 默认，共 8 个枚举值。

---

## v2.5.1：stage 页跟随 voice 页边距（2026-12-04）

单份真实 deck（`putian-lumian_20261204`）目检发现的硬编码：`renderStage` 把大字放在 `x=0.55`，不读 voice 的 `M`。`grocery`（1.02 in）下 300pt 大字的左缘落到 0.67 in，比页边距少 0.35 in；`audit.py` / `audit_layout.py` 对字号 ≥100 的 `stage` 大字按图形元素跳过，所以审计全绿也报不出来。这一版把大字、物件说明、注解列全部改为跟随 `M` 与 `W - M`，并保留 `stage` 的“大字即图形”豁免——它只能靠看图，不能靠门禁。

同一版修了 Windows 上的启动问题：`bin/pptx-aesthetic.js` 原先把 `python3` 写死，Windows 只有 `python`，`spawnSync` 静默 ENOENT、退出码 1、零输出。现在按平台选解释器（仍可用 `PYTHON=` 覆盖），缺命令时打印明确提示并以 127 退出。

---

## v2.5.0：排版语气与溢出防线（两条都修在 skill）

v2.4.0 把骨架从 8 个加到 24 个，单页审计全绿，用户仍然说“同质化还是太严重”。量化后发现 residue 不在结构，在**语气**：7 份 deck 只有 serif / sans 两种标题族、两种页边距，页码全在右下，页脚全是同一条“细线 + 标题 + 页码”。同时用户指出“图表内容溢出”——渲染预览里没有肉眼可见的溢出，但 deck 用 Noto 三族，用户机器没有这些字体，替换后字宽变化，表格自动涨行高，takeaway 被挤掉。

v2.5.0 修两条，都不靠改单份 spec：

- **七套排版语气**：`VOICES` 定义 margin（0.68–1.24 in）、heading 族（serif / sans / mono）、kicker（mono / sans / none）、页码位（右下 / 下中 / 左下 / 右上 / 竖排 / 大号）、页脚（none / rule / double / inset / tick / bar）、`titleScale`（0.90–1.18）与 `leading`（1.28–1.58）。`theme.voice` 声明；一份 deck 一套语法，七份放在一起不再像同一个模板。
- **溢出防线**：`fitFontSize` 重写为“字符分类宽度 + 贪心断行 + 行首禁则 + 6% 字体替换余量”；单行按 1.15 em 而不是整段行距；到该 density 的下限仍放不下就记 `TEXT_OVERFLOW`，不再静默缩字。新增 `scripts/audit_fit.py`，检查溢出、字号下限、表格 6–8 行 / 4–5 列、图表 ≤9 类目、标题 ≤2 行、安全区、来源重复，并接入 `bin all`。
- **表格**：三线表（无竖线、无外框；顶线 + 表头线 + 底线），行高按真实换行行数计算，数字列右对齐，`来源：` 前缀去重，takeaway 跟着真实表底走。
- **图表**：类目轴 / 数值轴 / 图例 / 数据标签按 density 取 10–14pt；类目 >5 隔位显示、>9 拒绝；标签不旋转；图例只在 3 条以上系列时出现。
- **密度档** `meta.density`：`live` 正文 20pt / 表格 16–20pt / 图表 14pt；`dual` 16 / 14–16 / 12；`document` 12 / 11–12 / 10。

同口径验收（7 份 6 页，42 页）：唯一骨架 **25（60%）**，最大骨架份额 **7%**，第 2 页主导率 **14%**，第 6 页 **29%**，两两最高重合 **50%**，7 种 voice 互不相同；7 份 `bin all` 全过（fit / geometry / ai-flavor / composition / colour / layout / render / ip）。理论依据见 `references/slide-layout-research.md` 与 S58–S83。

---

## v2.4.0：版式节目单（同质化是结构问题）

v2.3.1 的 7 份 deck **每一项单页审计都通过**，但第二页在 3 份里是同一个 `editorial` 骨架，第三页 6 份是表格，第四页 7 份是 statement/closing。28 页只压出 8 个骨架，三对 deck 的骨架重合 100%。这不是审美失误，是**审计只看得见单页、看不见系列**。

v2.4.0 把它修在四层：

- **页型层**：新增 5 个结构差异页型 —— `matrix`（两条命名轴 + 四象限）、`ledger`（密排台账，无表头带）、`stage`（一个字/数字放大到 220–320pt 当物件）、`panel`（单侧满高边场，标题进边场）、`zine`（三层错位，±2°）。页型总数 19 → 24。
- **度量层**：新增 `scripts/page_signature.py`（标题区位 / 栏数 / 阅读方向 / 装置集合）与三个装置 `cross` / `sidepanel` / `rot2`，让矩阵、边场、错位带不再和 editorial 同签名。
- **审计层**：`audit.py` 的标题一致性改为**同骨架内比较**（不同骨架允许不同标题区位，这正是 v2.3 被误判的地方）；新增 `SAME_SKELETON` / `DUPLICATE_SKELETON`；新增 `scripts/audit_diversity.py`，对一批 deck 统计骨架份额、逐位主导率与两两重合。
- **规划层**：`scripts/plan_sequence.py` 先出节目单再写内容；硬约束是「三页窗口内不重复页型、网格页 ≤2、表格 ≤1、至少 1 个色场/物件页、第 2 页跨 deck 不重复」。

理论依据不是“多换模板”，而是 Gerstner 的 **grid as programme**：网格是“最大程度服从规则、同时最大程度可变”的比例调节器，同一系统应生成多种页面，而不是一张页面重复。[S52] 复合网格用模块大小控制阅读速度，[S54] 每种网格都有自己的失效模式（栏网格→单调栏，模块网格→等分盒子）。[S55]

```bash
node bin/pptx-aesthetic.js plan --pages 6 --subject finance
node bin/pptx-aesthetic.js plan --pages 6 --subject culture --json
python3 scripts/plan_sequence.py check specs/*.json      # 单份页序
python3 scripts/plan_sequence.py batch specs/*.json      # 第 2 页是否撞车
node bin/pptx-aesthetic.js diversity decks/*.pptx        # 跨 deck 同质化
```

验收：同口径 4 页（7 × 4 = 28 页）唯一骨架 **8 → 14（29% → 50%）**，第 2 页主导率 43% → **14%**，第 3 页 71% → **29%**，第 4 页 100% → **29%**，两两最高重合 **100% → 50%**；6 页全批 42 页 **17 个骨架（40%）**，每份 6 页 6 骨架，`audit_diversity` PASS。回归 111/111。

---

## v2.3.0：全行业广告审美层

v2.3.0 不是再改一次 deck，而是把“广告审美”做成可查询、可审计、可复用的知识层。

- **20 个风格原型 → 10 个现有 `style.family`**：不新增 builder 家族，避免 schema/字体/审计链膨胀；每个原型给出 family、palette、layout、line system、type voice、image policy、适用与避免。
- **24 个行业簇**：食品饮料、酒、美妆、时装、科技、消费电子、游戏、媒体、体育、汽车、金融、医疗、教育、政务、地产、旅游、零售、制造、能源、电信、公益、文化、专业服务、农业。每个行业给默认气候、2–3 个风格种子、色板、版式、线条与品类禁忌。
- **14 种版式 / 12 种线条语法 / 7 种媒介**：从 Swiss grid、editorial spread、poster claim、memo、dashboard、comparison table，到 hairline、structural、column rule、frame、connector、axis grid、misregistration、motion vector。
- **配色从“行业色”改为角色系统**：ground / ink / accent / support / signal；60/30/10 只作预算；WCAG 4.5:1 / 3:1 是硬门槛；不新增 palette，先把现有 20 套用对。
- **方向解析器**：`scripts/aesthetic_router.py`；CLI `node bin/pptx-aesthetic.js direction --industry finance-insurance --medium deck --tone restrained`。输出 family/palette/layout/line + 证据 URL，可 `--json`、`--validate`、`--all`。
- **来源库**：`references/aesthetic-sources-2026.json`，51 条 A/B/C 分级来源（v2.5 扩到 83 条）；报告 `references/advertising-aesthetics.md`；机器可读图谱 `references/aesthetic-atlas.json`。
- **边界**：curated sample，不是随机抽样；奖项偏向 craft/欧美；品牌案例是存在证明，不是因果证明；第三方图片/字体/商标不随包授权。

快速用法：

```bash
node bin/pptx-aesthetic.js direction --industry finance-insurance --medium deck --tone restrained
node bin/pptx-aesthetic.js direction --industry food-beverage --medium ooh --json
node bin/pptx-aesthetic.js direction --validate
```

回归：见 README 的版本表（v2.3.1 = 98/98，v2.4.0 = 111/111；本段不再重复引用 111 这个数字）。

---

## v2.3.1：跨行业验收后的三个修复

7 个行业 × 4 页实测（食品/美妆/金融/科技/文化/工业/零售），全部 `bin all` 通过。验收不是纸面复核，逼出了三个通用缺陷和一条内容规则：

- **accent 小字必须有对比度回退**：`atelier-rose` 3.57:1、`market-pop` 3.05:1，9pt 编号和 13pt kicker 都会中招。builder 现在用 `pickInk` + `shadeToContrast`，保留色相并逐步加深/提亮到 4.5:1。
- **色场方向按测量对比度决定**：饱和琥珀的亮度接近 0.47，旧的亮度阈值会误判成深底并把字提亮成白色（1.89:1）；现在比较黑/白对底的实测对比度。
- **中英文字体折叠**：`Noto Serif` 与 `Noto Serif CJK SC` 不再算两个族，双语 deck 不再误报 `FONT_SPRAWL`。
- **版式执行状态写进 atlas**：14 种版式标注 `execution`（direct/approximate/conditional/missing）与 `builder_pages`；`direction` 会打印，校验会拒绝“声称 direct 却没有页型”。
- **carry 规则**：`colorPolicy=carry` 的 type-only deck 至少要有 1 页真色场或照片；没有就声明 `balanced`。纸面-only 的 carry 会被 `COLOUR_CARRY_NEUTRAL` 扣到 65。

该版回归 **98/98**；验收报告见 `reports/advertising-aesthetics/validation/validation-report.pdf`。

---

## v2.2.1：真实 deck 回归后的通用修复

v2.2.0 的 8 页 `investment-memo` 实测暴露了 4 个构建/审计缺陷；随后的输入链复核又发现 2 个（ragged table、图片审计路径）。v2.2.1 全部修在通用层，不靠改单份 spec 绕过。

- **memo 小标签对比度**：9.5pt 标签不再只看 accent；按 accent → borderStrong → textMuted → text 的顺序选择第一个 ≥4.5:1 的墨色。铜金仍可用于大字号，但不会把 9.5pt 标签留在 3.34:1。
- **editorial table 动态行高**：按是否含 `source` / `takeaway` 反算最大 `rowH`；5–6 行表不再把 takeaway 压进最后一行。
- **结构横规不再误判**：`TITLE_UNDERLINE` 读取真实 `shape.line.width`，只有 **≥1.8pt 且 ≥82% 版心宽** 的线才视为结构分隔；0.75pt 装饰线仍会报。
- **表格不再吞列**：`rows[j]` 的单元格数必须等于 `headers` 数；校验层和 builder 都拒绝 ragged table。
- **图片审计路径对齐**：`audit_image.py` 与 builder 使用同一套 asset 解析顺序（spec dir → skill root → cwd）。
- **memo 标题基线统一**：kicker 移到结构横规右上，标题回到 0.55in 内容页基线；消除 0.18in `TITLE_DRIFT`。
- **`bin all` 真的会失败**：汇总表出现 `FAIL` 时退出码为 4，适合 CI；`audit` 子命令仍只输出报告。

测试：**64/64**。完整报告：`references/skill-audit-v2.2.1.md`。

---

## v2.2：输入契约与审计闭包

v2.1 解决“页序不该撞”，v2.2 解决“错了不该悄悄过”。

- **schema 收紧**：`additionalProperties:false`；每个页型有必填字段；`canvas` 只允许 `16:9`；`framework` / `subject` / `colorPolicy` 用枚举；`meta.date` 校验日期格式。
- **不再静默截断**：`bullets` >5、`memo` >5 行、`metrics` >4、`table` >6 行、`editorial.points` >3，都在 build 前报错，要求拆页或删内容。
- **图片是硬输入**：`image` / `cover.variant=image` 的文件必须存在；所有 `image` 页必须有 `imageBrief`；缺失文件不再画灰色占位块。
- **一条命令真的跑完**：`bin all` 现在包含 image / motion / IP 三项；不是只跑几何与构图。
- **portfolio 修复**：同目录 spec 不再互相覆盖；`--strict` 对完全同序、3 页以上 ≥50% 同位置、未知 framework 都返回非零。
- **测试**：v2.2 当时 56/56；v2.2.1 增补回归后为 64/64。审计报告：`references/skill-audit-v2.2.md`；本版报告：`references/skill-audit-v2.2.1.md`；字体边界：`references/font-portability.md`。

---

## When to use

New deck from a topic/outline, redesign of an existing PPTX, or an audit before sending. Not for Word/PDF documents, web pages, or a single slide image.

---

## 前置环境

| 需要 | 版本 / 说明 | 不装的后果 |
|---|---|---|
| Node | ≥ 18 | `build` 直接不跑 |
| Python | ≥ 3.9 | 所有审计不跑 |
| `python-pptx` / `Pillow` / `jsonschema` | `pip install -r requirements.txt` | validate / 审计不跑 |
| `numpy` / `scipy` | 同上（`audit_render.py` 比对渲染像素） | `bin all` 的 render 审计 ImportError |
| LibreOffice | `soffice` 在 PATH（Windows 默认 `C:\Program Files\LibreOffice\program\soffice.exe`） | 不能出 PNG 预览，`render` / `all` 中断 |
| poppler | `pdftoppm` 在 PATH（Windows 用 poppler-windows 或 scoop） | 同上 |

不确定就先跑 `node bin/pptx-aesthetic.js doctor`；它按 core / render 两层报缺，缺 core 退出 1。

---

## 60-second start

```bash
npm install && pip install -r requirements.txt
node bin/pptx-aesthetic.js doctor        # 缺什么、哪一层，一次说清
node bin/pptx-aesthetic.js all examples/all-pages.example.json out/deck.pptx out/preview
```

That runs schema validation, build, render, and every applicable audit, then prints a summary table. `all` exits **4** if any row says `FAIL`; `audit` still prints the table without changing your shell status. Individual steps:

```bash
node bin/pptx-aesthetic.js direction --industry finance-insurance --medium deck --tone restrained
node bin/pptx-aesthetic.js validate spec.json
node bin/pptx-aesthetic.js build    spec.json out/deck.pptx
node bin/pptx-aesthetic.js render   out/deck.pptx out/preview
node bin/pptx-aesthetic.js audit    out/deck.pptx spec.json out/preview
node bin/pptx-aesthetic.js ip       ip.json ip.md      # licence + trademark self-audit
python3 tests/run_tests.py          # regression checks
node bin/pptx-aesthetic.js clean    # drop .pptx-cache when done
```

Write the spec first. `references/deck-schemas.md` has every page type and field; `schemas/deck-spec.schema.json` is the machine-readable contract.

---

## 先选气候，再写 spec（v1.7）

一套 deck 只能有一种 **base climate**；允许 1–2 页 **counter-climate**（例如暖纸食物 deck 里的一页夜间灶火、冷白金融 deck 里的一页暖材料特写）。先定 `style.mode`，再定 `style.family`，最后才选色板。题材路由见 `references/subject-style-routing.md`。

| family | 一句话 | 色板 |
|---|---|---|
| `swiss-international` | 纸白 + 近黑 + 一个信号红，网格说话 | `swiss-red` |
| `acid-rave` | 荧光满版 + 深墨 + 一块电蓝/洋红 | `acid-lime` |
| `y2k-chrome` | 冷黑 + 铬蓝 + 霓虹粉 | `y2k-chrome` |
| `riso-zine` | 双油墨 + 纸色 + 套印不准 | `riso-pink-blue` |
| `hyper-collage` | 奶油纸 + 荧光粉/柠檬 + 满版拼贴 | `hyper-collage` |
| `electric-brights` | 玫红 + 钴蓝 + 橙，硬边拼接 | `electric-brights` |
| `ultraviolet-nocturne` | 紫黑 + 冷光 + 一处暖点 | `ultraviolet-ember` |
| `quiet-luxe` | 云舞白 + 羊绒灰 + 金属棕 | `quiet-luxe` |
| `editorial-mono` | 黑白 + 一个强调色，靠字号与栏宽 | `signal-cobalt` |
| `archive-warm` | 暖纸 + 宋体 + 细线（v1.6 默认，已非默认） | `archive-warm` |

```json
"style": { "mode": "expressive", "family": "acid-rave" }
```

`mode` 决定审计阈值（中性色下限、色相上限、满版色块比例、文本密度），`family` 决定版式装置与色板。
细节、证据与 58 条样本：`references/style-atlas.md`。

### 题材路由：带颜色的题材，先保色

选风格之前先判断题材是否“自带颜色”。**食物、地方美食、市场、生鲜、花卉、服饰、工艺品**属于颜色承载型题材：颜色本身就是内容，不是装饰。

| 判断 | 做法 |
|---|---|
| 地方美食 / 日常饮食 / 食材 / 市场 | 默认全彩；不做双色、黑白、重去色。底色优先暖纸/暖白/木色。`archive-warm` 可用，但图片必须保色 |
| 花卉 / 服饰 / 工艺品 / 鲜艳产品 | 默认全彩；允许一个食物/材料色做 accent，不要把整页压成单色 |
| 档案 / 纪念 / 匮乏 / 历史照片 | 可以去色或双色，但必须在 `direction` 写明叙事理由；不要用它处理“刚出锅”的食物 |
| 高端餐饮 / 夜间酒馆 | 可以用深底，但必须是照片暗部 + 强侧光；不要平涂纯黑 |

**硬规则**：颜色承载型题材不得默认套 `acid-rave` / `riso-zine` 的“图片必须双色化”；`archive-warm` 也不等于“暖褐双色”。去色是叙事选择，不是风格默认。样本与证据：`references/food-deck-patterns.md`。

### v2.0：从“行业色”转向“题材路由”

行业不是颜色依据。先回答三个问题：**颜色是不是证据？靠照片还是图表？读的还是讲的？**

| 色彩政策 | 用于 | 审计含义 |
|---|---|---|
| `carry` | 食物、地方、农业、酒店、文化、零售、时装、美妆、体育、游戏、汽车、地产、个人作品 | 颜色是内容；低彩度/单一底色会被 `COLOUR_CARRY_NEUTRAL` / `GROUND_MONOTONY` / `PALETTE_TIMID` 告警 |
| `balanced` | 科技、教育、咨询、公益、媒体、专业服务 | 颜色是调味；允许中性底 + 一个强调色 |
| `neutral` | 财务、法规、审计、学术论文、政务文件 | 颜色是层级；不因低彩度扣分，但仍检查可读性和语义色 |

在 `meta` 里声明：

```json
"meta": { "subject": "food", "colorPolicy": "carry" }
```

七种气候：`sensory-warm`、`trust-cool`、`signal-bright`、`quiet-luxe`、`editorial-paper`、`industrial-utility`、`night-stage`。二十条题材路由、设施子矩阵、美食玩法子矩阵、40 个样本与反单调协议：`references/subject-style-routing.md`。

**反单调三条**：

1. 8 页以上至少有一次 value break（深/浅切换、全出血图、色块/材料页）；不允许连续 4 页同一 ground。
2. 颜色承载型题材必须让颜色在**至少两个页面职能**里出现：封面/证据/转折/收尾，不能只在小标签上点一下。
3. 不允许“行业默认色”直接套：科技不是黑紫、医疗不是糖果蓝、金融不是深蓝、食品不是暖米色。颜色必须能说出材料/证据出处。

**先问一句**：这份 deck 应该"安静"还是"大声"？如果用户说"要有设计感/像广告公司做的"，默认 `expressive`，不要默认 archive-warm。

### v1.8：字体、告警与可复现性

**字体不再是"写个名字"**。`style.family` 决定字体栈；显式 `theme.headingFont` 仍可覆盖：

| family | 拉丁标题 | 拉丁正文 | 中文标题/正文 |
|---|---|---|---|
| `swiss-international` / `acid-rave` / `y2k-chrome` / `riso-zine` / `hyper-collage` / `electric-brights` / `ultraviolet-nocturne` | Archivo Black | Noto Sans | Noto Sans CJK SC |
| `quiet-luxe` / `editorial-mono` | Noto Serif | Noto Sans | Noto Serif CJK SC |
| `archive-warm`（无 family 的默认） | Noto Serif CJK SC | Noto Sans CJK SC | 同左 |

- 包内只捆绑 `fonts/ArchivoBlack-Regular.ttf`（OFL 1.1，`fonts/OFL.txt` 随包）。不要写 `Arial Black` / `Helvetica Neue`：Linux 上 `fc-match` 会把它们回落到文泉驿正黑，中英混排会一起变成同一款黑体。
- 中英混排按行判断：整行含 CJK 时切到 CJK 字体，避免一行里出现两套骨架。

**生成期告警**（不再是静默降级）：

| 告警 | 触发 | 处理 |
|---|---|---|
| `DISPLAY_SHRINK` | 自动缩字 < 请求字号的 60% | 改版式或减少行数，不要靠缩字硬塞 |
| `DISPLAY_OVERFLOW` | 缩到最小仍超宽 | 缩短文案或加宽 `w` |
| `TEXT_ON_BLOCK` | 文字压色块且对比度 < 3.0 | 换墨色或移开色块 |
| `LOW_GROUND_CONTRAST` | 所有候选墨色对底色都 < 4.5 | 底色本身有问题 |

`--strict` 让任一告警以退出码 3 结束，适合放进 CI；构建结束会打印 `Warnings: n`。

**模式写进文件**：`docProps/core.xml` 的 `keywords` 记录 `ppt-aesthetic v<版本> mode=<restrained|expressive> family=<family> subject=<subject> colorPolicy=<carry|balanced|neutral>`，所以 `bin audit deck.pptx` 不带 spec 也能用对阈值和题材检查。

**样式令牌**：`titleZone: top | upper | middle` 给标题一个具名纵向区（不给 `y` 时生效），配合 `audit_layout` 的标题漂移上限（expressive 6 区、restrained 4 区）；基线网格 0.06in，文本 y 自动吸附。

---

## Before you write the spec

Ask only what you cannot infer: audience and occasion, tone, brand assets, output format, hard constraints. If the user is unsure, propose **two** directions in one sentence each and pick one.

Then write a `direction` block — concept, material, signature, type voice, palette logic, rhythm, banned. If you cannot fill it, you are still choosing a template.

```json
{
  "meta": { "title": "…", "subtitle": "…", "author": "…", "date": "2026-12-04", "language": "zh-CN", "canvas": "16:9", "subject": "food", "colorPolicy": "carry", "framework": "photo-essay" },
  "theme": { "palette": "palettes/archive-warm.json", "headingFont": "Noto Serif CJK SC", "bodyFont": "Noto Sans CJK SC", "monoFont": "Noto Sans Mono" },
  "direction": { "concept": "…", "material": "…", "signature": "…", "typeVoice": "…", "paletteLogic": "…", "rhythm": "…", "banned": ["紫蓝渐变", "三栏图标卡"] },
  "slides": [ { "type": "cover", "kicker": "…", "title": "…", "subtitle": "…" } ]
}
```

---

## Decision tree — which page type

先选 `meta.framework`（这份 deck 是什么原生文件），再选页面类型。框架与页序见 `references/layout-frameworks.md`；`cover-type` / `memo` 是 v2.1 新增的两个反模板页型。

```
What is this page's job?
├─ make one claim with numbers ──────────────── chart   (bar / line / pie / histogram)
├─ show a path, route, contour, or boundary ─── linework (route / contour)
├─ compare two things ───────────────────────── memo (rows) or two-column (binary) or table
├─ explain a process or sequence ─────────────── timeline only when time is truly equal-interval
├─ make the reader stop ──────────────────────── poster (one sentence, 72–110 pt)
├─ make one sentence physically large ────────── display (1–5 lines, 54–220 pt, optional colour field)
├─ make a type-led cover ─────────────────────── cover-type (96–132 pt, one subtitle)
├─ write a decision memo ─────────────────────── memo (horizontal label + sentence rows)
├─ place four positions on two axes ─────────── matrix (named axes + 4 quadrants)
├─ scan many comparable rows ─────────────────── ledger (no header band, values right)
├─ make one object architectural ─────────────── stage (one glyph/number, 220–320 pt)
├─ give the title a whole edge ───────────────── panel (full-height side field)
├─ print two layers slightly off-register ────── zine (3 staggered bands, ±2°)
├─ open or close ─────────────────────────────── cover / statement
└– list many small facts ─────────────────────── 5×2 evidence grid, not a card wall
```

Chart choice: comparison of magnitudes → bar; change over time → line; composition of a small whole → pie (≤5 slices); distribution → histogram (pre-binned, zero gap).

---

## Rule tiers

Rules are graded so you know which ones may be broken and which may not.

### Tier 1 — hard constraints (never break)

| Rule | Why |
|---|---|
| Native editable objects; no screenshot of a chart or a text block | The client must be able to edit |
| Bars start at zero; histogram bins touch; pie has one series and ≤5 slices | Length encodes magnitude; a truncated axis lies |
| Every chart page has a unit and a real source | An unsourced number is not evidence |
| No fabricated data, no placeholder numbers, no "lorem ipsum" | Trust |
| Every number carries `source` + `sourceUrl` + `retrieved` + `sourceType`; "虚构/示例/示意" is rejected by the audit | A number without provenance is a liability, not decoration |
| Body text ≥ 4.5:1 contrast; body copy respects the density floor (live 20 / dual 16 / document 12 pt); sources and folios never below 8 pt | Readability |
| No text overflow, no overlap, ≥ 0.62 in text margin (5% of slide width is 0.67 in) | Geometry |
| One idea per slide; title is a claim, not a label | Cognitive load |
| Titles are real title placeholders (`shapes.title` is readable) | Outline view and screen readers |
| Only licensed assets; no unverified template or font | Commercial use |
| Text contrast never drops below 4.5:1 (3:1 for ≥24 pt), in **either** mode | Readability; style never licenses illegibility |
| Food, produce, markets and other colour-carrying subjects keep their colour; no duotone/desaturation unless the deck is explicitly an archive/absence narrative and the reason is recorded | Colour is sensory evidence: dull food reads as stale or processed |
| No flat black panel over 25% of a page in food/local-culture decks; dark pages max 1 per deck and not on cover/quote/closing by default | Large black fields fight the warmth of local food and swallow detail on projectors |
| Every colour-carrying deck declares `meta.subject` + `meta.colorPolicy`; it must pass `audit_color` without a high `COLOUR_CARRY_NEUTRAL`, `GROUND_MONOTONY` or `PALETTE_TIMID` | Colour is evidence; a neutral audit cannot tell "quiet" from "washed out" |
| 8+ page decks need at least one value break (dark/light, full-bleed image, or colour/material field); no 4 consecutive pages on one ground | Rhythm is a hard part of legibility, not a decoration |

### Tier 2 — strong recommendations (break only with a stated reason)

> 这些阈值的具体数值随 `style.mode` 变化，见 `references/style-atlas.md` §3 与 §5。

- Two font families maximum; one mono for data only.
- Ground 55–70 %, ink 15–25 %, material 8–15 %, signal 2–5 %.
- Two chromatic families per page; a third only as a tint or photo-derived colour.
- Don't default to 50/50: use 5:7, 4:8, 7:5 or 5:6. The variation layer does this for you — write `composition.ratio` only when a page must override the automatic value.
- Let the variation layer do its job: don't hand-write `composition` / `detail` / `ground` on every page. Override the one page that needs it and leave the rest to the deck seed.
- One annotation per chart; a reference line is dashed and labelled at its end.
- Lines have jobs (separator, route, group, leader, reference, grid, enclosure); no decorative grid.
- Vary composition every 2–3 slides; one motif repeated 3–5 times.
- Speaker notes carry the script; slides carry phrases.
- Declare `meta.framework` for every 3+ page deck; in a batch of 3+ decks, no two decks may share an exact page sequence. Run `scripts/audit_portfolio.py`.
- A cover is not a 48pt `statement`. Type-led covers use `cover-type` at 96–132pt; a 48pt title belongs on an inside page.

### Tier 3 — style preferences (defaults, override freely)

- Off-black on off-white rather than `#000` on `#FFF`.
- Serif heading + sans body for editorial work; sans + sans for corporate.
- One keyword in the signal colour, not the whole title.
- Dark pages as 1–2 moments per deck, not every section.

### Conflict table

When two rules disagree, the left column wins.

| Situation | Winning rule | What to relax |
|---|---|---|
| Brand palette is cream + terracotta | Client brand | The "cream + terracotta is an AI default" heuristic; document it in `direction.banned` as *not* banned |
| Client template mandates all-caps English kickers | Client template | The caps-kicker rule; keep it to ≤2 pages if possible |
| Data genuinely needs 8 categories in a pie | Hard constraint (≤5 slices) | The chart *type*: switch to a bar chart |
| A dense evidence table needs 12 pt | Hard constraint (density floor: 14 pt in dual, 16 pt in live) | Split the table across two slides, or move detail to the appendix |
| Logo must sit within 0.4 in of the edge | Brand requirement | The margin rule, for that element only |
| Dark deck is the brand | Client brand | The light/dark rhythm rule |
| The deck must show a decorative photo | Client brief | Add it, but record `purpose` in the image brief |

---

## Quality gates

`node bin/pptx-aesthetic.js audit` covers the automatable rows. You still have to look at every rendered page and open the PPTX once.

| Gate | Automated check | Pass |
|---|---|---|
| Spec | `validate_spec.py` | No schema errors |
| Direction | `aesthetic_router.py --validate` + `direction` | Atlas references valid; industry/medium resolves; layout declares `execution` and real `builder_pages` |
| Fit | `audit_fit.py` | No `FIT_OVERFLOW`; no role below its density floor; tables ≤8×5; charts ≤9 categories; titles ≤2 lines; no double `来源：` |
| Geometry | `audit.py` | No high findings; score ≥ 85 |
| AI-flavor | `audit_style.py` | Score ≤ 30; no critical（high 计入分数，脚本给 verdict） |
| Composition | `audit_composition.py` | Score ≥ 80; ≥4 fingerprints in 10 pages |
| Colour | `audit_color.py --mode <spec.style.mode>` | Score ≥ 85; no high findings; for `colorPolicy=carry`, no high `COLOUR_CARRY_NEUTRAL` / `GROUND_MONOTONY` / `PALETTE_TIMID`; carry needs a real colour field or photo, otherwise declare `balanced` |
| Layout | `audit_layout.py` | Score ≥ 85; no text outside margins |
| Assets | `audit_assets.py` (spec + pptx) | No high findings; no cross-deck recipe collision in a batch; every `imageBrief` declares sourceType / license / credit, and AI-generated material declares `disclosure` |
| Diversity (series) | `audit_diversity.py` over ≥3 decks | Global skeleton share ≤30%; page 2+ positional dominance ≤60%; pairwise overlap ≤50%; rigid page groups ≤10%; every deck declares a distinct `theme.voice` |
| Charts | `audit_chart.py --spec` | Score ≥ 85; source, unit, zero baseline, no gap in histograms |
| Render | `audit_render.py` | No text overflow or clipping in the PNGs |
| Images | `audit_image.py --strict` | Rights, resolution, text-over-image contrast |
| Motion | `audit_motion.py` | No high findings; builds ≤ 3.5 s |
| Licence/IP | `bin ip` | Score ≥ 85; no high findings (bundled fonts carry OFL, assets have provenance, no brand-endorsement claim) |
| Human | You | Every page inspected at full size; chart "Edit Data" works; narrative reads in order. Subject route declared; colour-carrying subject keeps colour; no flat black panel >25%; no duotone food without a stated archive reason; 8+ pages have a value break |

A 100/100 audit means *no known failure mode was detected*. It does not mean the deck is good.

---

## Delivery

Deliver **PPTX + contact sheet + audit report + spec JSON**. Image-led decks add a rights manifest; motion decks add the storyboard audit. Name files `<project>_<occasion>_<YYYYMMDD>.pptx`.

Do not present a generated image as a real photograph, and do not claim a deck is "award-winning" because it passes these checks.

Two reference decks ship with the skill and are the fastest way to calibrate the two ends of the range: `demo/acid-editorial.pptx` (expressive) and `demo/swiss-red.pptx` (restrained). Both pass all seven audits. Seven cross-industry 6-page specs live in `reports/advertising-aesthetics/validation/specs/`; each has a different page-2 skeleton and at most two grid pages. They are tested starting points, not templates to copy verbatim — copy the *programme*, not the page order.

---

## Reference index

Read on demand, not front to back.

| Need | File |
|---|---|
| **PPT layout research: grid, type floors, overflow, three-line tables, chart labels, density** | **`references/slide-layout-research.md`** |
| **Variation layer: why decks look alike, the five axes, sources and licence grading** | **`references/variation.md`** |
| Layout programme, cross-deck diversity, new page types | `references/advertising-aesthetics.md` §5.6 |
| Style families, evidence, 58 samples, mode thresholds | `references/style-atlas.md` |
| Food / local-cuisine decks: colour, ground, image, competition structure | `references/food-deck-patterns.md` |
| Cross-industry subject → colour → style routing (7 climates, 20 routes, 40 samples) | `references/subject-style-routing.md` |
| **Advertising aesthetics: 24 industries, 20 style archetypes, 14 layouts, 12 line systems, 7 media** | **`references/advertising-aesthetics.md`** |
| **Machine-readable atlas: styles / industries / layouts / lines / media / palette recipes** | **`references/aesthetic-atlas.json`** |
| **83-source evidence corpus (A/B/C tiers, URLs, claims)** | **`references/aesthetic-sources-2026.json`** |
| **Direction resolver CLI / Python API** | **`scripts/aesthetic_router.py`, `bin/pptx-aesthetic.js direction`** |
| **Validation: 7 industries × 6 pages, scores, overflow/voice fixes, layout executability** | **`reports/advertising-aesthetics/validation/validation-report.pdf`** |
| Layout frameworks, native-document page sequences, cover scale, portfolio audit | `references/layout-frameworks.md` |
| Scenario recipes (course report, proposal, defense, pitch, résumé) | `references/playbooks.md` |
| Evidence and confidence for every rule | `references/evidence-base.md` |
| Detecting your own house style | `references/house-style.md` |
| Page types and field constraints | `references/deck-schemas.md` |
| Numeric design rules | `references/design-principles.md` |
| Typography and CJK handling | `references/typography.md` |
| AI-flavor tells and the de-slop workflow | `references/anti-ai-flavor.md` |
| Anti-pattern catalogue | `references/anti-patterns.md` |
| Composition recipes and taste tests | `references/aesthetic-elevation.md` |
| Agency/award deck patterns | `references/agency-deck-patterns.md` |
| Award-deck colour and layout measurements | `references/award-visual-distillation.md` (thresholds marked provisional) |
| Lines and charts | `references/line-and-chart-craft.md` |
| Data provenance rules (hard) | `references/data-integrity.md` |
| Image-led decks and rights | `references/image-led-decks.md` |
| Motion | `references/motion-design.md` |
| Evaluation rubric | `references/evaluation-rubric.md` |
| Research survey and licenses | `references/research-notes.md`, `LICENSES.md` |
| 侵权/许可证自检报告（v1.8） | `references/ip-audit-v1.8.md` |
| v2.2 全面审计与剩余边界 | `references/skill-audit-v2.2.md` |
| v2.2.1 真实 deck 回归修复与验收 | `references/skill-audit-v2.2.1.md` |
| 字体可移植性 / 客户机回退 | `references/font-portability.md` |
| Asset sources | `references/asset-sources.md` |
