## 2.6.1 — 2026-12-08

### Fixed — 渲染审计把相邻块的墨迹算成本块的溢出

`audit_render.py` 用"形状框 ±6 px"窗口 + 颜色掩膜找墨迹，而渲染器在堆叠文本块之间只留 0.02 in（≈2.4 px），于是相邻块的抗锯齿边缘、以及与文字同色（`#1C1A17`）的发丝线/路线会落进窗口，被算成本形状的 `TEXT_OVERFLOW`。实测莆田卤面 8 页 deck 第 5 页的 4 条 medium 全属此类：`note` 框顶 453.6 px、上方标签墨迹底 447 px（差 5.6 px < 6 px 窗口）；"下面"标签被同色路线线条擦过框角。

- 新增三条归属规则：**装饰线遮罩**（非文本、且宽或高 ≤3 px 的极细形状建立遮罩，其墨迹不计入任何文本形状）；**连通域归属**（按 8-邻接连通域判断，只有 ≥20% 像素落在框内才算本形状的墨迹——真实溢出的字形与框内墨迹相连，仍会被报出）；**邻居框归属**（某连通域 ≥80% 落在另一个文本框内时判给那个形状）。
- 验证：正对照 deck（故意溢出 7 px、以及溢进邻居框）补丁前后同点同值报出；v2.6 验证集 6 份 deck（36 页）补丁前后 2 overflow / 40 tight 逐项一致；回归 135/135；本 deck 4 overflow → 0。
- 已知缺口（未修）：对角线路线段（`line` 形状，bbox 非零）穿过文本框时墨迹仍会被算作文本溢出——需按线段栅格化遮罩而非 bbox。v2.6 验证集 `01-night-run` p2「装备」、`06-park-solar` p3「12:00」各 1 条 medium 属此类。
- 既有盲区（未修，非本版引入）：单行文字的小幅垂直越界（约 6 行墨迹）会被"细直线视为引线/装饰线"的启发式降级成 `TEXT_TIGHT`(info)。以封面 146 pt 标题为例，墨迹底边比框底低 5.6 px，但被降级为 tight。渲染无裁切（文本框无填充、无裁剪），但报级偏低。

### Fixed — 第三方声明与包内容矛盾（字体）

`THIRD_PARTY_NOTICES.md` 原文写 "does not bundle any ... font file" 与 "No font files are included in this repository"，但包内实际带有 `fonts/ArchivoBlack-Regular.ttf`（OFL 1.1，全文 `fonts/OFL.txt`），且 `doctor` 把它视为 bundled fonts。`LICENSES.md` §2.1 的记载是对的，两份文件互相矛盾。已改为"恰好捆绑 1 个 OFL 字体"，并单列 Bundled font 表（保留 OFL 文本、不得单独售卖、修改版不得使用保留名 "Archivo"），其余字体仍标注为 referenced-not-bundled。

### Fixed — Windows 上主题补丁静默失效

`scripts/build_deck.js` 有两处 `spawnSync` 写死了 `"python3"`（主题补丁 `patch_theme.py`、图像处理），而 Windows 只提供 `python` / `py`。后果是 Windows 构建时补丁进程起不来，命令行只留一句 `Theme patch failed`，**PPTX 照样写出，但配色退回默认主题**——一份看起来"成功"的 deck 丢了整套色板。`bin/pptx-aesthetic.js` 与 `bin/runpy.js` 早已按平台选解释器，build 这两处是漏网的。

- 新增模块级常量 `PY = process.env.PYTHON || (win32 ? "python" : "python3")`，两处 spawn 全部走它；失败提示也改成点名 `PY` 与 `scripts/patch_theme.py`，并提示装 Python 或设 `PYTHON`。
- Linux 行为不变（仍解析到 `python3`）；回归 135/135，`examples/deck-spec` 重建后 `Patched theme` 正常。Windows 分支无法在本机构造，只做了静态路径核对。

### Changed — 版本与文档

- `SKILL.md` 增 v2.6.1 段；版本 2.6.0 → 2.6.1。

### 验证

- `bin doctor` 10/10 OK；`tests/run_tests.py` **135/135**；20 份 spec 全部 `validate_spec` 通过；`direction --validate` 20 styles / 24 industries / 14 layouts / 12 line systems / 83 sources；`ip` 100 PASS。
- 13 份已发布验证 deck 的跨 deck审计：无 `POSITION_DOMINANCE`、无 `PAIR_OVERLAP`；仍报 1 条 `VOICE_DUPLICATE`（见 2.6.1 审计报告的"未修"一节：7 种语气 + 13 份 deck 必然触发，属规则阈值问题，本版未改语义）。
- 干净安装：新 zip 解压到独立目录 → `npm ci` → `doctor` → `tests` → 单份 deck 全流程（validate → build → render → audit）通过。

## 2.6.0 — 2026-12-05

### Added — 变化层：把"每页一块刚性模板"改成三条独立轴

v2.5.2 的 7 份跨行业 deck 用新量具重测为 **FAIL**（刚性页面组 3/19 = 16%）。根因是页型内部几何全硬编码、`voice` 只改页边距与字体，以及 spec 里没有任何字段能表达 SKILL Tier 2 写的"别默认 50/50"。

- `scripts/lib/variation.js`（新）：`composition`（ratio / align / titleZone / gutter / anchor）、`detail`（numbering / divider / ornament）、`ground`（plain / tint-band / field-left / field-right / split-band / dot-field）。优先级 = 页面显式 > `meta.variation` deck 默认 > deck seed 的确定性循环（`cyclePick`，同一 spec 永远同结果，相邻页不重复）。自动集合刻意避开审计雷区：自动 ratio 只有 5:7 / 4:8 / 3:7 / 5:9，自动 numbering 去掉 `num`，自动 ornament 去掉 `edge-bar` 且约每三页才出现一次，ground 一律取 neutral ramp。`meta.variation: false | "off"` 冻结整层。
- `build_deck.js`：模块级 `L` / `PALETTE_CTX` / `VARIATION_LOG`；wrap `pres.addSlide` 让 ground / ornament 在建页瞬间绘制；新增 `applySurface` / `numLabel` / `addDivider` / `addDividerPlate` / `neutralTint` / `brandInk` / `variationMode` / `readableOn`；14 个 renderer 改造（bullets / two-column / memo / metrics / chart / table / matrix / ledger / timeline / contents / section / statement / quote / closing / cover-type）；主循环把解析结果写进 fit.json 的 `variation`。
- `schemas/deck-spec.schema.json`：slide 级 `composition` / `detail` / `ground`，meta 级 `variation`（string | boolean | object）。`meta.arc` 为既有字段，本版把 planner 的弧名对齐到它的六个枚举值。
- `scripts/plan_sequence.py`：六条叙事弧（problem-solution / chronicle / thesis-evidence / contrast / zoom-in / catalogue），各带 beats / prefer / must / forbid / fit；`arc_violations()` 校验声明的弧在页序里读得出来；`pick_arc()` 按 subject 字符和确定性轮转；`cmd_batch` 新增"过半 deck 同弧即 FAIL"；新增 `--arc`。
- `scripts/audit_assets.py`（新）：素材策略与授权审计。spec 与 pptx 按 stem 合并（matrix 用形状拼成，文件里看不出 diagram）；findings `ASSET_STARVED` / `ASSET_MONOTONY` / `ASSET_RECIPE_COLLISION` / `LICENCE_MISSING` / `AI_UNDISCLOSED` / `PLACEHOLDER_SHIPPED` / `ALT_MISSING`。已接入 CLI 的 `assets` 审计行。
- `scripts/page_signature.py`：`fine()` / `fine_key()` / `geometry_vector()` / `_page_size()` / `_column_widths()` 及比例、字号、对齐、节奏、装饰分桶。
- `scripts/audit_diversity.py`：`same_geometry()` / `rigidity()`（`RIGID_PAIR_MAX=0.10`、`GEOMETRY_TOLERANCE=0.02`）；findings `FINE_SKELETON_SHARE`（medium）、`RIGID_TEMPLATE`（high）。
- `scripts/audit_composition.py`：`occupied_cells()`（按墨迹框、跳过 <0.12in 细线、48×27 网格）、`effective_regions()`、slide 级 `regions` / `ink_ratio`、deck 级 `SINGLE_BLOCK_DECK` / `FRAGMENTED_DECK`——**只报不罚**（依据见 `references/variation.md` §2.1 的 AeSlides KL 消融）。
- `bin/pptx-aesthetic.js`：审计表新增 `assets` 行（spec 是位置参数）。

### Fixed — 新主题验证暴露的构建器几何缺陷

- cover-type：副标题框固定 8.2in，在宽边距 voice 下与右下 meta 框重叠 → subX / subW 与 metaX / metaW 互相夹紧。
- statement（plain）：标题框固定 7.5in 压正文列 → 按正文列位置夹紧，右侧锚点时标题右移。
- metrics（asymmetric）：次列越界到 12.85in、数值框底边低于标签顶边 0.03in → 次列统一 `innerX = q.x + 0.5` / `innerW = q.w - 0.5`，纵向改 0.82 / +0.88 / +1.24、行距 1.75，标签字号请求值提到 16。
- 页码与页脚重叠：只有 `big` / `tr` 做了避让 → 新增 `folioBox()`，在 `addTextSafe` 里对所有页码位置通用避让（条件含 `x < fb.x - 0.05`，避免把"页码在左、页脚在右"反向夹死）。
- linework：标题压右对齐 kicker → 标题宽度按 kicker 框夹紧；标签 / 注释框高度硬编码 0.30 导致溢出 → 改用 `fitFontSize` 测量并以 `densityFloor("body")` 作下限；route 分支新增 `routeLabelBoxes` + `segments` 作为 `placeBox` 障碍，残余重叠用 `clearOverlaps()` 垂直微移。
- 新增 `snapUp()`：堆叠后续框必须向上取整到基线，`snap()` 就近取整会把 0.03in 间隙吃掉变成重叠。
- **tint 分隔板画在文字之上**：`addDivider(..., "tint")` 在列文字之后画实心矩形，把整列盖住 → 拆成 `addDividerPlate()`（内容之前画）+ `addDivider()`（只画线），three call sites 全部改为先画板。
- **section 页角标被不存在的页码挤扁**：`big` voice 的页码预留位把 `SECTION` 夹到 0.30in → `addTextSafe` 新增 `noFolioReserve`，section 页角标不再避让一个并不存在的页码。
- display 页在 accent 底上的 kicker / caption 只有 3.70:1 → 新增 `readableOn()`，小字在彩色底上不足 4.5:1 时回退到该底色上最可读的墨色。

### Fixed — 配置：8 条 npm script 指向不存在的文件

`package.json` 的 `build:demo` / `build:award` / `build:image-led` / `build:real-cover` / `image:image-led` / `motion:image-led` / `transitions:image-led` / `image:real-cover` 引用的 example spec 在早前清理时被归档到 `demo/archive/examples/`，脚本全部跑不起来（`build_deck.js` 直接 ENOENT）。7 份归档 spec 在当前 schema 下全部 `spec OK`，已恢复回 `examples/`（含 `deck-spec` / `award-case` / `image-led` / `real-photo-cover` / `chart-types-proof` / `cool-direction` / `line-chart-craft`），四条 build 脚本实测可构建。

- 新增回归：`config: no npm script points at a missing file`——扫 `package.json` 里每条 script 引用的 `examples/ demo/ scripts/ bin/ reports/` 路径，缺一个就 FAIL。
- 恢复的 7 份 example 同时进入既有的 `schema: <name>` 循环，回归因此从 127 增至 **135/135**。

### Changed — 文档与版本

- `references/variation.md`（新）：同质化成因的量化取证、公开来源与许可分级（含可信度与可用性判断）、五条轴与实现、量具、验证数据、已知边界。**只用公开来源的结论与机制**，未复制或改写任何受版权保护的模板、主题、提示词或代码。
- `SKILL.md`：v2.6.0 段、Tier 2 两条（比例规则绑定到 `composition.ratio`、不要每页手写覆盖）、门禁表新增 `Assets` 行并在 Diversity 行加上"刚性页面组 ≤10%"、Reference index 加 `references/variation.md`。
- 版本 2.5.2 → 2.6.0。

### 验证

- 既有 7 份 deck（42 页）：唯一粗骨架 25（60%）→ 28（67%）；细粒度 29（69%）→ 36（86%）；刚性 3/19 = 16% **FAIL** → 0/14 = 0% **PASS**。旧包归档在 `reports/advertising-aesthetics/validation/decks-v2.5.2/`，用同一把尺重测仍 FAIL。八项审计全 PASS（03 一处 `ASSET_MONOTONY` WARN）。
- 新 6 份主题 deck（36 页，`reports/variation-validation/`）：唯一粗骨架 25（69%）、细粒度 32（89%）、刚性 1/18 = 6% → PASS；planner batch 第 2 页六种页型互不重复、六条叙事弧各用一次；素材配方无撞车；八项审计 01 assets WARN、其余全 PASS。
- 回归 **135/135**（新增 3 项：tint 分隔板必须在文字之下；section 角标不被不存在的页码挤扁；npm script 不指向缺失文件；另因恢复 7 份 example，schema 循环多 7 项）。

## 2.5.2 — 2026-12-05

### Fixed — 门禁假绿：崩溃的审计被当成通过

外部评估（2026-12-05）指出汇总层把“脚本崩溃”渲染成 `-`，`commandAudit` 只统计 `FAIL`，于是 `all` 可以带着一个没跑起来的审计正常退出 0。同时颜色/版式/图表的 `verdict` 被 CLI 用 85/70 重算，脚本判定的 high finding 被丢掉。两条都违背 v2.2 立的“错了不该悄悄过”。

- `bin/pptx-aesthetic.js`：每项审计都追加 `--json <tmp>` 并读回结构化结果，`verdict` 直接采用脚本值；只有脚本没给 verdict 时才按分数兜底。
- 无 payload + 非零退出 = `ERROR` 行；`all` 与 `audit` 都在存在 FAIL/ERROR 时退出 4，并在表下列出最后两行原因。
- `audit.py` 补 `verdict`（≥85 且 high=0 为 PASS）；`audit_composition.py` 补 `verdict`（≥80 且 10 页以上 ≥4 fingerprints）；`audit_style.py` 的 `verdict` 改机器值，中文判定移到 `label`。

### Fixed — 依赖与 Windows 一致性

- `requirements.txt` 补 `numpy>=1.26,<3`、`scipy>=1.11,<2`（`audit_render.py` 的像素比对依赖），60 秒上手改为 `pip install -r requirements.txt`。
- 新增 `bin doctor`：检查 node / python / pptx / PIL / jsonschema / numpy / scipy / soffice / pdftoppm，按 core / render 两层报缺，core 缺失退出 1。
- `package.json` 的 22 条 npm script 改走 `bin/runpy.js`（跨平台解释器探测），不再硬编码 `python3`。
- `deckMode()` 读不到记录模式时打印 warning，不再静默退回 restrained。
- README 两处坏引用（`assets/*.jpg` 通配符、`demo/tmp-ref/` 路径）改为实际文件名与文字说明。

### Added — 回归

- `tests/run_tests.py` 新增 3 项：stage 大字左缘等于 voice 的 `M`（ledger / grocery 两侧）；审计崩溃时 `audit` 退出 4；`doctor` 在缺 core 依赖时退出 1（用假 PATH 模拟）。
- 回归 **121/121**。

## 2.5.1 — 2026-12-04

### Fixed — stage 页不读 voice 页边距

`renderStage` 把大字硬编码在 `x = 0.55`、注解列硬编码在 `8.4`，不随 `theme.voice` 的 `M` / `W - M` 变化。默认 `studio`（0.7 in）看不出来；`grocery`（1.02 in）下 300pt 大字的左缘落到 0.67 in，比页边距少 0.35 in，跨页左对齐会漂移 0.32 in。

- 大字：`x: 0.55 → M`，宽度改为 `W - M - 4.2 - M - 0.4`；物件说明 `x: M + 0.1`；注解列与横规改为 `ax = W - M - 4.2`。
- 审计不变：`audit.py` / `audit_layout.py` 仍对字号 ≥100 或 ≤6 字的 `stage` 大字跳过（当作图形元素），越界只能靠渲染图目检。这条边界写进 `SKILL.md` v2.5.1。
- 来源：`putian-lumian_20261204` 6 页 deck 出片后目检发现，非模板问题。

### Fixed — Windows 上 `bin` 找不到解释器且静默退出

`bin/pptx-aesthetic.js` 把 `python3` 写死为默认解释器；Windows 只有 `python` / `py`，`spawnSync` ENOENT 时脚本不打印任何信息、直接退出 1。

- 平台探测：`process.env.PYTHON || (process.platform === "win32" ? "python" : "python3")`，仍可用 `PYTHON` 覆盖。
- `run()` 现在处理 `result.error`：缺命令时打印“找不到命令 \`python\`……”并以 127 退出，不再静默。
- 验收：Windows 11 + Node 22.23 + Python 3.13，解压后 `node bin/pptx-aesthetic.js validate examples/all-pages.example.json` 通过。

## 2.5.0 — 2026-12-04

### Fixed — 溢出：预览没溢出，用户机器上溢出了

v2.4.0 的 42 页在本地渲染里没有肉眼溢出，`audit_render` 也一直 100。真实根因是**字体替换**：deck 声明 `Noto Serif CJK SC` / `Noto Sans CJK SC` / `Noto Sans Mono`，用户 Windows 上没有这些字体，PowerPoint 替换后字宽与行高变化；旧 `fitFontSize` 用 `floor(width/em)` 假设字符等宽，到下限仍放不下就静默溢出；`renderTable` 的 `Math.min(5.75, tableBottom+0.42)` 又把 takeaway 硬夹在表底，表格一涨高就压字。网络调研确认 PowerPoint AutoFit 只对占位符生效、对手绘文本框无效，导出也不嵌字体（S61–S64）。

- **`fitFontSize` 重写**：按字符分类取宽（CJK 1.0、大写/数字 0.62、小写 0.52、空格 0.28、标点 0.30），贪心断行 + 行首禁则，按 94% 可用宽度留 6% 字体替换余量；单行按 1.15 em（不再整段行距），多行 1.06 倍余量；到该 density 下限仍放不下记 `TEXT_OVERFLOW`，不再静默缩字。
- **新增 `scripts/audit_fit.py`**：读 builder 写出的 `<deck>.fit.json`，检查 `FIT_OVERFLOW`、`TYPE_TOO_SMALL`、`TITLE_WRAP`（>2 行）、`TABLE_ROWS/COLS/LOW`（>8 行 / >5 列 / 低于下限）、`CHART_DENSE`（>9 类目）、`PAGE_TOO_WORDY`、`SAFE_AREA`、`SOURCE_DOUBLE_PREFIX`；缺 sidecar 直接 FAIL。列为 `bin all` 第一项。
- **`renderTable` 重写**：三线表（`border:none` + 顶线/表头线/底线），行高取 `max(0.46 / 0.44, 行数 * pt/72 * 1.26 + 0.16)`；数字列右对齐 + mono；takeaway 跟真实表底；`来源：来源：` 去重；总高超过可用区先降字号到 floor，再记 `TABLE_OVERFLOW`。
- **`renderChart`**：类目轴/数值轴/图例/数据标签按 density 取 10–14 pt；类目 >5 用 `catAxisLabelFrequency` 隔位显示，>9 记 `CHART_CATEGORIES`；标签不旋转；图例只在 >2 系列时出现；来源去重。
- **字号下限**：`DENSITY` 三档（live 20 / dual 16 / document 12 pt 正文），表格 16–20 / 14–16 / 11–12，图表 14 / 12 / 10；`addTextSafe` 按角色查 floor，`display` 角色固定字号不参与缩放。

### Added — 七套排版语气（治“还是太严重”）

v2.4.0 的 residue 不在结构，在语气：7 份 deck 只有 serif / sans 两种标题族、两种页边距，页码全右下，页脚全是“细线 + 标题 + 页码”。

- `VOICES` 七套 + `studio` 默认：`grocery`（1.02 in / serif / 下中页码 / 无页脚）、`atelier`（1.16 / sans / 竖排页码 / inset 页脚）、`ledger`（0.72 / mono 标题 / 右上 / 双线）、`terminal`（0.68 / sans / 左下 / tick）、`museum`（1.24 / serif 正文 / 右下 / rule）、`workshop`（0.86 / sans / 大号 / bar）、`poster`（0.68 / sans / 大号 / 无页脚）。
- schema 新增 `theme.voice`（8 项枚举）与 `meta.density`（live/dual/document）；`resolveVoice()` 重设正文区 `M` / `CONTENT_W`；页码六种位置、页脚六种语法、`titleScale` 与 `leading` 随 voice 变。
- `audit_diversity.py` 读 sidecar 的 voice / margin / density，新增 `VOICE_DUPLICATE`（高）与 `VOICE_DEFAULT`（中），报告增加“排版语气”表。

### Changed — 验收

- 7 份 6 页 deck 全部重做：唯一骨架 17→**25**（40%→**60%**），最大骨架份额 **7%**，第 2/3/5 页各 7 种骨架（主导率 14%），两两最高重合 **50%**，7 种 voice 互不相同。
- 7 份 `bin all` 全过：fit 全 100；geometry 88–100；ai-flavor 0–25；composition 96–99；colour 88–100；layout 100；render 88–100；ip 100。
- 研究：5 批 26 条中英查询，来源库 57→**83**（S58–S83），新建 `references/slide-layout-research.md`（网格 / 字号下限 / 溢出 / 三线表 / 图表标签 / 版面率 / 字阶，含 12 条规则→代码映射）。
- 回归 111→**117**：新增 voice sidecar、未知 voice 拒绝、fit 溢出拦截、表格+图表 fit 通过。

## 2.4.0 — 2026-12-04

### Fixed — 同质化：审计只看得见单页，看不见系列

v2.3.1 的 7 份 deck 每页都过审计，但 28 页只压出 8 个骨架：第 2 页 3/7 是同一个 editorial，第 3 页 6/7 是表格，第 4 页 7/7 是 statement/closing，三对 deck 骨架重合 100%。根因是 `audit.py` 的 `TITLE_DRIFT` / `TITLE_SIZE` 要求所有内容页标题同位同号，**把版式多样性本身判成缺陷**；`audit_composition` 只在单份 deck 内比指纹；`audit_portfolio` 只比前 3 个位置。

- **`audit.py` 标题一致性改为同骨架内比较**：按结构签名分组，同骨架必须同位同号，不同骨架允许不同标题区位与字号。新增 `SAME_SKELETON`（单一骨架占内容页 ≥60%）与 `DUPLICATE_SKELETON`（两页骨架完全相同）。
- **新增 `scripts/page_signature.py`**：从几何提取结构签名（标题区位 / 文本栏数 / 阅读方向 / 装置集合），不看颜色与文案，能抓出“换字不换骨”。
- **新增 `scripts/audit_diversity.py`**：跨 deck 复核骨架份额（≤30%）、第 2 页起逐位主导率（≤60%）、两两重合（≤50%）；不达标即失败。
- **新增 `scripts/plan_sequence.py`**：节目单规划器。硬约束：三页窗口内不重复页型、网格页 ≤2、表格 ≤1、至少 1 个色场/物件页；`batch` 检查第 2 页跨 deck 不重复。

### Added — 5 个结构差异页型（19 → 24）

- `matrix`：两条命名轴 + 四象限 + 一个高亮格；无轴标签直接报错。
- `ledger`：3–10 行密排台账，无表头带，数值右对齐，发丝线分层。
- `stage`：1–4 个字符放大到 220–320pt 作为物件，边缘最多 3 条注解。
- `panel`：4.5in 满高单侧色场，标题与正文进边场，另一侧只放证据。
- `zine`：三条错位带，±2°；不做假手工质感。
- schema / `deck-schemas.md` / `validate_spec.py` / `PAGE_RENDERERS` 同步；atlas 的 `modular-matrix` / `zine-overlay` / `object-stage` 由 `missing` 升为 `direct`，`split-field` 增加 `panel`。

### Changed — 验收样本与指标

- 7 份 deck 从 4 页扩到 6 页，页序全部不同、第 2 页页型全部不同、每份最多 2 个网格页。
- 唯一骨架 8→17（29%→40%），第 2 页主导率 43%→14%，第 3 页 71%→29%，两两最高重合 100%→50%，`audit_diversity` PASS。
- 来源库 51→57：新增 Gerstner《Designing Programmes》、Müller-Brockmann 网格哲学、Smashing 复合网格、Imprint 栏网格 vs 模块网格、Baumann 节奏、DeVry 功能排版 PDF。
- 回归测试扩到 111 项。

### Fixed — 看图才发现的三个视觉缺陷（审计全绿也看不出来）

- **色场与纸底同值**：`panel` 用 `palette.light[3]`、`zine` 用 `light[4]`，在浅色板上与纸底相对亮度差只有 0.03，色块“像没画”。新增 `fieldColor(palette, from, minDelta)`：从指定档位起沿 light 梯逐步加深，直到与 `roles.light.bg` 的亮度差 ≥ `minDelta`（panel 0.05，zine 0.12/0.07）。
- **zine 的斜带被水平规线打断**：−2° 色带上压一条 0° accent 线，读起来像杂线。删线，用色带边缘充当规线（AI 味 5 → 0）。
- **签名漏检矩阵**：`matrix` 与 `editorial` 得到同一签名 `T-l|3|lr|hrule+vrule`，同质化审计会静默通过。新增 `cross`（横竖结构线相交）、`sidepanel`（单侧满高色块）、`rot2`（≥2 旋转形状）三个装置，并用测试断言锁住。

## 2.3.1 — 2026-12-04

### Fixed — 跨行业验收逼出的通用缺陷

- **accent 小字对比度**：`atelier-rose` `#B76E79` on paper 仅 3.57:1，`market-pop` `#CC8200` 仅 3.05:1；editorial 9pt 编号、cover 13pt kicker、contents 9pt 编号都在直接用 accent。builder 新增 `shadeToContrast`，按色相逐步加深/提亮到 4.5:1；`pickInk` 用于 accent 标签。
- **色场方向判定**：旧逻辑用亮度 <0.5 判“深底”，饱和琥珀 `#FCA311` 亮度 0.469 被误判，文字被提亮成白色，实测 1.89:1。改为比较黑/白对底的实测对比度（黑 10.4:1）。
- **CJK 字体族折叠**：`audit_style.py` 的 `font_family()` 把 `Noto Serif CJK SC` 折叠回 `Noto Serif`；双语 deck 不再被 `FONT_SPRAWL` 误报（科技 deck AI 味 5 → 0）。
- **版式执行状态**：`aesthetic-atlas.json` 的 14 个 layout 新增 `execution` / `builder_pages` / `execution_note`；校验拒绝“direct 但没有页型”；`direction` 文本输出打印执行状态与页型。

### Added — 验收证据

- **7 份 4 页 deck**：食品、美妆、金融、科技、文化、工业、零售；全部 `bin all` 通过（最低 88，6 份 ≥95）。
- **验收报告**：`reports/advertising-aesthetics/validation/validation-report.pdf`，含方法、7 份成绩、三个缺陷、carry 规则、14 版式可执行性矩阵、未覆盖边界。
- **验收 spec**：`reports/advertising-aesthetics/validation/specs/`，可作为跨行业起手式。
- **回归**：新增 accent 对比度 / CJK 折叠 / 版式执行状态 5 项，`98/98`。

### Changed — 文档

- `SKILL.md` 新增 v2.3.1 段、carry 规则、Direction/Colour 质量门更新；`README.md` 升版；报告源文新增 11.5 与 5.2 执行状态段。

## 2.3.0 — 2026-12-04

### Added — 全行业广告审美层

- **`references/advertising-aesthetics.md`**：2025–2026 奖项/设计系统/品牌/中文品牌调研；20 个风格原型、24 个行业簇、14 种版式、12 种线条语法、7 种媒介、12 套配色配方、反 AI 味与 30 条交付检查。
- **`references/aesthetic-atlas.json`**：机器可读图谱；20 styles × 24 industries × 14 layouts × 12 line systems × 7 media × 12 palette recipes。每个 style 映射到现有 10 个 `style.family`，不新增 builder 家族。
- **`references/aesthetic-sources-2026.json`**：51 条 A/B/C 分级来源，含 publisher/date/url/supports；报告中的 `[Sxx]` 可逐条回查。
- **`scripts/aesthetic_router.py`**：`resolve(industry, medium, tone, style)`；校验 family/palette/layout/line/source 引用；支持 `--list-industries`、`--list-styles`、`--validate`、`--all`、`--json`。
- **`bin/pptx-aesthetic.js direction`**：CLI 入口；输出 family/palette/layout/line/type voice/image policy/avoid/evidence。

### Changed — 规则边界

- **配色从“行业色”改为角色系统**：ground / ink / accent / support / signal；60/30/10 只作预算；WCAG 4.5:1 / 3:1 是硬门槛；不新增 palette，先复用现有 20 套。
- **风格分层**：20 个广告原型 → 10 个可执行 family；保留辨识，不膨胀 schema/字体/审计。
- **SKILL.md / README.md / package.json** 升级到 2.3.0，并新增 direction 命令与参考索引。

### Validated

- `python3 scripts/aesthetic_router.py --validate`：20 styles / 24 industries / 14 layouts / 12 line systems / 51 sources。
- `python3 tests/run_tests.py`：**93/93**；新增 9 项 atlas 数量/引用/解析器/CLI + 20 项全风格可执行性回归，既有 64 项保持通过。
- 已知边界：curated sample，不做因果推断；奖项偏向 craft/欧美；第三方图片/字体/商标不随包授权。

## 2.2.1 — 2026-12-04

### Fixed — 真实 deck 回归（8 页 investment-memo）

- **memo 9.5pt 标签可读性**：不再把 accent 直接用于小标签；按 accent → borderStrong → textMuted → text 选择第一个 ≥4.5:1 的墨色。`quiet-luxe` 从 3.34:1 回退到 `#7B6145`（4.98:1），大字号铜金不被牺牲；`market-pop` 继续回退到 `#717486`（4.54:1）。
- **editorial table 动态行高**：按 `source` / `takeaway` 预留空间反算 `rowH`；5–6 行表不再把 takeaway 压进最后一行。新增位置回归断言。
- **`TITLE_UNDERLINE` 误判**：读取 `shape.line.width`；只有 ≥1.8pt 且 ≥82% 版心宽的线才视为结构分隔。2pt memo 横规通过，0.75pt 装饰线仍被准确报出。
- **ragged table 不再吞列**：`rows[j]` 必须与 `headers` 等长；`validate_spec.py` 与 builder 双重拒绝，避免空列被当成真实数据。
- **图片审计路径对齐**：`audit_image.py` 增加 skill root 候选，与 `build_deck.js` 的 asset 解析顺序一致；从任意 cwd 调用不再误报缺图。
- **memo 标题基线统一**：kicker 移到结构横规右上，标题回到 0.55in 内容页基线；8 页 deck 的 `TITLE_DRIFT` medium 从 0.18in 降到 0，geometry 100。

### Changed — 命令与验收

- **`bin all` 失败退出码**：汇总表出现 `FAIL` 时退出 4，可直接放进 CI；`audit` 子命令仍只输出报告，不改既有工作流。
- **测试 64/64**：新增 quiet-luxe / market-pop 标签回退、5 行表几何、ragged table 双拒绝、2pt/0.75pt 横规区分、跨 cwd 图片解析回归。
- **新增 `references/skill-audit-v2.2.1.md`**：记录本轮真实 deck 的证据、修复边界与复现命令。

## 2.2.0 — 2026-12-04

### Fixed — 输入契约（P0）

- **schema 不再接受未知字段**：`slides.items.additionalProperties:false`，补齐 19 个页型实际读取的 71 个字段；拼错字段会直接报错，不再被静默忽略。
- **每个页型有必填字段**：`cover` / `cover-type` / `memo` / `table` / `image` / `display` 等都有条件必填；`cover-type` / `memo` 缺 `title` 不再生成无标题页。
- **只支持 16:9**：schema 删除 `4:3`，builder 对 `meta.canvas` 显式报错，避免 16:9 绝对坐标被硬塞进 4:3。
- **枚举收紧**：`meta.framework` / `meta.subject` / `meta.colorPolicy` / `style.family` 都有明确取值；写错不再静默回退。
- **列表超限不再截断**：`bullets` >5、`memo` >5 行、`metrics` >4、`table` >6 行、`editorial.points` >3 都在 build 前失败。
- **图片文件必须存在**：`image` / `cover.variant=image` / `diptych` 的路径在 build 前校验；缺图不再画灰色占位块。
- **所有 `image` 页要求 `imageBrief`**：plain image 也纳入授权/alt/用途检查；`audit_image.py` 新增 `image-content` 分支。

### Fixed — 审计链（P0/P1）

- **`bin all` 补齐 image / motion / IP**：一条命令现在真的跑完质量门，不再只跑 geometry/ai/composition/colour/layout/charts/render。
- **`audit_portfolio.py` 重写输入层**：同目录 spec 用 stem 作唯一 label，不再互相覆盖；空/错误 spec 不再判成 DUPLICATE；新增 `same_position_ratio`、`high_overlap`。
- **`--strict` 更严格**：完全同序、3 页以上 ≥50% 同位置、未知 framework 都返回非零。
- **`audit_image.py`**：`procedural` 进入允许来源；procedural 也要求 license；plain image 计入图片清单。

### Added — 文档与测试

- **`references/skill-audit-v2.2.md`**：P0/P1 表、复现命令、仍不能自动解决的 10 类边界、尚未实现的页型清单。
- **`references/font-portability.md`**：PPTX 不嵌入 Noto CJK 的现实、字体回退矩阵、客户机验收清单。
- **12 个框架全部有页面配方**：补齐 consulting-issue / product-launch / data-story / policy-brief / architecture-review / workshop。
- **测试 56/56**：新增 canvas 4:3 拒绝、未知字段拒绝、cover-type 缺标题拒绝、memo 行形状拒绝、缺图拒绝、memo 超限拒绝、portfolio 同目录 label、plain image 覆盖。

### Changed — 文档

- 页型数量统一为 **19 种**（此前 README 写 18，漏计 `display`）。
- 60 秒命令改用随包示例 `examples/all-pages.example.json`，不再指向不随包分发的 `demo/archive/...`。
- 删除 10 条指向不随包 `demo/archive` 示例的死 npm script；测试 fixture 移到 `tests/fixtures/examples/`，安装包与源码包均为 **56/56**。
- `deck-schemas.md` 写明 strict schema、所有 image 页的 `imageBrief`、`meta.subject` 新枚举、表格 `source` / 图表 `unit+source` 必填。

## 2.1.0 — 2026-12-04

### Added

- **`references/layout-frameworks.md`**：12 个框架（consulting-issue / investment-memo / clinical-pathway / academic-poster / agency-case / editorial-feature / photo-essay / product-launch / data-story / policy-brief / architecture-review / workshop），每个给原生文件、页序、构图装置、适用与禁用；含封面尺度研究与批量页序检查。
- **`cover-type`**：字体封面页型，标题 96–132pt，只留一句副标题；解决“用 48pt statement 冒充封面”的问题。
- **`memo`**：横向备忘录页型，`label + text` 行 + 横规；替代“三栏/两张表”作为金融、政策、投资备忘录的主页型。
- **`meta.framework`**：声明原生文件/框架；metadata stamp 可回读；`scripts/audit_portfolio.py` 做跨 deck 页序检查，页序完全相同返回非零。
- **测试**：新增 cover-type / memo 构建、title placeholder、132pt 字号、行校验；47/47 通过。

### Changed

- **`SKILL.md`**：决策树加入 `cover-type` / `memo`；Tier 2 增加“3+ 页声明 framework、批量不得同页序、封面不得用 48pt statement”。
- **`references/deck-schemas.md`**：新增 `cover-type` / `memo` / `meta.framework` 字段与示例；`rows` 兼容表格数组与 memo 对象。
- **`references/subject-style-routing.md`**：第四条硬边界“色彩路由不等于构图路由”。
- **`schemas/deck-spec.schema.json`**：新增两个页型、`framework`、`rows` 双形态。
- **`scripts/build_deck.js`**：新渲染器、validation、framework stamp。


## 2.0.0 — 2026-12-04

把“行业配色”升级为**题材路由**：同一个行业可以有两种气候；同一个气候可以服务多个行业。重点是让颜色有证据、有角色、有节奏，而不是给每个行业发一套制服。

### Added — 题材路由与证据库

- **`references/subject-style-routing.md`**：7 种色彩气候（sensory-warm / trust-cool / signal-bright / quiet-luxe / editorial-paper / industrial-utility / night-stage）、20 条题材路由、9 类设施子矩阵、8 种美食玩法子矩阵、10 条反单调协议、决策树、40 个跨行业样本（A/B 证据分级）。
- **5 套行业起点色板**：`clinic-mint`（医疗）、`campus-ink`（教育/研究）、`steel-amber`（制造/能源）、`atelier-rose`（美妆/时装）、`market-pop`（零售/食品品牌）；全部通过 WCAG 逐对校验，写入 `palettes/_specs.json` 与 `palettes/README.md`。
- **`meta.subject` / `meta.colorPolicy`**：`carry`（颜色是证据）/ `balanced`（颜色是调味）/ `neutral`（颜色是层级）。builder 把两者写进 `docProps/core.xml`，审计不带 spec 也能读。

### Changed — 审计与规则

- **`audit_color.py`**：新增照片色度 `picture_chroma` 与 `PHOTO_COLOUR_CARRY`，让全彩照片承担颜色的 image-led deck 不再被误判成 `MONOCHROME`；新增 `COLOUR_CARRY_NEUTRAL`、`GROUND_MONOTONY`、`PALETTE_TIMID` 三个题材感知检查，只在 `colorPolicy=carry` 时触发。
- **`SKILL.md` 2.0.0**：把“一套 deck 只能有一种气候”改为“一种 base climate + 1–2 页 counter-climate”；新增 v2.0 题材路由、反单调三条、Tier 1 两条（颜色承载型必须声明 policy 并通过审计；8+ 页至少一次 value break）。
- **`schemas/deck-spec.schema.json`**：`meta` 新增 `subject` 与 `colorPolicy`，老 spec 不填仍兼容。
- **`build_deck.js`**：metadata stamp 增加 `subject=` / `colorPolicy=`；版本随 `package.json` 升到 2.0.0。

### Fixed — 误判

- 旧 `audit_color` 把“彩点只在照片里”的 deck 判成 100% neutral / `MONOCHROME`。新逻辑把照片色度单独计量：照片承担颜色时输出 info `PHOTO_COLOUR_CARRY`，不再要求给照片染色来“修”配色。
- 新增 2 条回归测试：食物题材 + 灰色彩板必须报 `COLOUR_CARRY_NEUTRAL`；subject/colorPolicy 必须能从 PPTX 读回。**39/39 通过**。

## 1.9.1 — 2026-12-04

修正“食物被默认去色”和“深色面板被当默认”的方向错误，并把美食/地方题材的规则写进硬约束。

### Added — 美食 deck 证据库

- **`references/food-deck-patterns.md`**：16 个样本、A/B/C 证据分级；把“食物默认全彩”“大面积黑不作默认”“一道菜一个 claim”“过程比成品更有说服力”“参赛结构：洞察→地方→手艺→证据→人→行动”写成可执行规则。
- **样本覆盖**：大广赛（娃哈哈《东选西择》、南开《定格万千美好生活》、深大《美食与痛感》、海南大学披萨互动）、金犊奖企划案、学院奖全场大奖、高雄科大家乡味、Food Film Menu、Pentawards 2026、Eater/FOOD MOOD、站酷/秋叶/新浪教程、地方餐饮海报。模板站只作 C 级反例。

### Changed — 题材路由与硬约束

- **`SKILL.md`**：新增“题材路由：带颜色的题材，先保色”；食物/地方美食/市场/生鲜/花卉/服饰/工艺品默认全彩，不得默认套 acid/riso 的双色化，archive-warm 也不等于暖褐双色。
- **Tier 1 新增两条**：颜色承载型题材不得无理由去色；地方美食 deck 不得用超过页面 25% 的平涂纯黑，深色页最多 1 页，且默认不占封面/引语/结尾。
- **`style-atlas.md` 1.10**：archive-warm 的图片改为“默认全彩”，新增两条禁忌（食物双色、关键页大面积纯黑）。
- **`image-led-decks.md`**：split 面板默认纸色；新增 3.7 食物与地方题材；规则从 10 条扩到 13 条。
- **`anti-patterns.md`**：新增 F1–F5（食物去色、关键页纯黑、地方小吃拍成 fine dining、蓝紫霓虹压食物、每页都放食物图）。
- **`deck-schemas.md` / schema**：`cover.panel: "paper" | "dark"`、`quote.surface: "paper" | "dark"`、`closing.surface: "paper" | "dark"`；`treatment` 增加“食物默认不用双色”的警示。

### Fixed — 构建器

- **`scripts/build_deck.js`**：封面 split 支持 `panel: "paper"`（暖纸面板 + 墨字，不再强制深色）；引语页/结尾页支持 `surface: "paper"`（纸底墨字），不再强制深色 master。
- 版本号从 `1.7.0` 对齐到 `1.9.1`，修复 SKILL.md 与 CHANGELOG 长期不一致。

## 1.9.0 — 2026-12-04

把"示例数据"从产品里清出去：所有随包数字改为可核验来源，包内不再携带 demo 成片与第三方图片。

### Added — 数据完整性

- **`references/data-integrity.md`**：四类允许来源（open-data / official-statistics / academic / public-domain / self-measured / client-provided）、必填字段、换算披露、六个审计代码。
- **审计硬化**：`audit_chart.py` 新增 `CHART_FICTIONAL_DATA`（high）、`CHART_SOURCE_URL_MISSING`、`CHART_SOURCE_TYPE_INVALID`、`CHART_LICENSE_MISSING`、`CHART_RETRIEVED_MISSING`；"虚构/示例/示意/待补"不再能通过。
- **两份 demo 换成真实数据**：acid 的字数-可读比例来自 NN/g 2008 公开研究与原文拟合曲线；swiss 的 2005–2023 互联网使用率来自 World Bank / ITU（CC BY 4.0）。两页都带 `sourceUrl`、`retrieved`、`sourceType`、`license`。

### Changed — 交付边界

- **demo 成片与图片移出安装包**：zip 不再包含 `demo/*.pptx`、预览图、`demo/assets/*` 与任何第三方照片；demo 只作为独立参考链接交付，附 `demo/README.md` 说明其素材条款。
- **示例瘦身**：仅保留 `acid-editorial`、`swiss-red`、`all-pages`、`agency-deck`、`award-visual`、`brand-spec`；其余实验性示例移入 `demo/archive/examples/`（不入包）。`all-pages` 的表格改为三套色板的实测对比度。
- **图片页自带素材**：acid 的整版图页改用 `scripts/make_texture.py concrete` 程序生成纹理（`assets/demo-texture.jpg`，无第三方权利），双色处理后仍可演示 duotone 全流程。
- **图表页排版修正**：图表结论改用正文墨色（高饱和 accent 在荧光底上会振颤）；折线图关闭重复数值标签；图片页页码加 12% 透明底板，避免纹理被误判为文字溢出。

### Fixed

- 页码文本框 0.22→0.27 in，消除 9pt 页码的贴边告警；图片页页码使用 0.30 in 文本框 + 底板，渲染审计回到 100。

## 1.8.0 — 2026-12-04

不新增风格，只把 v1.7 自查出的 20 条缺陷逐条修掉，并补上许可证/商标自检。修复按"可复现性 → 视觉上限 → 工程契约 → 文档"排序。

### Fixed — 可复现性（P0）

- **色板源数据回写**：`palettes/_specs.json` 与成品脱节（`acid-lime` 仍是 `support #FF2E88`、无深色覆盖；`swiss-red` 的 accent 与色块混用）。生成器新增 `block / blockAlt / darkBlock / solid` 覆盖与 `--check` 漂移检测；`acid` 的 `#EE0077`、深紫 `#180A2E`，`swiss` 的 `accent #C2000F` / `solid #E30613` 全部回写源数据，`--batch` 不再覆盖修复。
- **对比度报告补全**：`contrast` 从 6 对增到 10 对（`supportInk/bg`、`signalInk/bg`、`onBlock/block`、`onBlockAlt/blockAlt`），`supportInk` 此前没有校验记录的问题消失。
- **依赖锁死**：`pptxgenjs` 从 `^4.0.1` 改为 `4.0.1`；补上未声明的 `jszip@3.10.2`（`build_deck.js` 与 CLI 直接 require 它，之前靠 pptxgenjs 的传递依赖"碰巧"能用，干净安装会直接报 `Cannot find module 'jszip'`）；新增 `requirements.txt`（python-pptx 1.0.2 / Pillow 10.4.0 / jsonschema 4.26.0）。审计依赖确定的 OOXML 输出，caret 范围会让不同机器产出不同结果。
- **静默缩字**：`display` 页请求 200pt、实际写入 50pt 时不再静默。新增 `DISPLAY_SHRINK`（< 请求 60%）与 `DISPLAY_OVERFLOW`（缩到最小仍超宽），构建结束打印 `Warnings: n`，`--strict` 以退出码 3 失败。实测 200pt→50pt 会报 `200pt -> 50pt (25%)`。
- **旋转字与渲染审计**：`audit_render.py` 之前把 8° 倾斜的干净页面判成 2 条溢出 + 1 条贴边（84 WARN）。现在从 `<a:xfrm rot>` 读角度，按包围盒扩展采样窗，把像素逆旋转回文字自身坐标系，并用连通域剔除相邻行的墨迹。同一页 84 → 100 PASS。

### Fixed — 视觉上限（P1）

- **字体栈**：`style.family` 绑定真实字体（Archivo Black / Noto Serif / Noto Sans + 对应 CJK）；含 CJK 的行自动切 CJK 字体。`Arial Black`、`Helvetica Neue` 在 Linux 上会回落到文泉驿正黑的问题被消除。包内捆绑 OFL 授权的 `fonts/ArchivoBlack-Regular.ttf` 与 `fonts/OFL.txt`。
- **基线网格与标题区**：文本 y 吸附 0.06in 网格；新增 `titleZone: top|upper|middle` 令牌；`audit_layout` 的 `TITLE_DRIFT` 从 expressive=9 收回 6、restrained=4（v1.7 的放宽是错的：应该约束版式，而不是放宽审计）。
- **expressive 色彩节奏**：删除"中性色下限"后没有替代规则，导致可以整本同底色。新增 `GROUND_REPEAT`：连续 4 页以上同一明度底色即 medium。
- **文字压色块**：`display` 页逐行计算与色块的交叠面积，>25% 且对比度 <3.0 报 `TEXT_ON_BLOCK`；页码/图注的底色选取在无合格墨色时报 `LOW_GROUND_CONTRAST`，不再静默选"最不坏"的颜色。
- **图片焦点裁切**：新增 `treatment.focus: "0.35,0.42"`，在双色处理前按目标画幅裁切，避免 `cover` 居中裁切切头；缓存键包含画幅比例。
- **双联图分图处理**：`image.treatments: [t1, t2]` 可为两张图分别指定处理。
- **riso 套印**：`duotone.py --offset "4,-3"` 真正实现双版错位（两张墨版分别成像后半透明套印），半调 + 错位会产出可见的玫瑰斑/色边；文档不再承诺一个没实现的效果。

### Fixed — 合规（图片与肖像）

- **可识别人像隔离**：`assets/flash-portrait.jpg` 是戴墨镜的年轻男性正面闪光人像，面部可识别且无来源记录。移入 `assets/_unverified/`，打包排除，示例不再引用；文档写明真人商用需 model release。
- **来源不明素材清零**：`concrete-spiral.jpg` 从 acid demo 换成有 provenance 的 `demo/assets/night-run-crosswalk.jpg`（双色压印页重建后七项审计仍 PASS）；`paper-tooth.jpg` 改为程序生成纸纹。新增 `scripts/make_texture.py`（固定种子，可复现、无第三方权利）。
- **扫描范围修正**：`audit_ip.py` 原先只扫 `demo/assets/`，现在根 `assets/` 也扫，并跳过 `_unverified`；新增 `assets/README.md` 与 `assets/_unverified/README.md` 记录每张图的权利状态。
- **主题字体表说明**：确认 PPTX 未嵌入字体（无 `.fntdata`），`theme1.xml` 的 `<a:font script>` 表只是回退名，不产生许可义务。

### Fixed — 工程与契约（P2）

- **页型注册表**：`PAGE_RENDERERS` 一张表同时驱动 `ALLOWED_TYPES` 与分发，新增页型不再需要改 allow-list + switch 两处（schema 与文档仍需同步）。
- **mode 写入文件**：构建时把 `ppt-aesthetic v<版本> mode=… family=…` 写进 `docProps/core.xml` 的 `keywords`；`bin audit deck.pptx` 不带 spec 也能识别 expressive。`audit.py` / `audit_render.py` 接受 `--mode` 并写进报告。
- **缓存治理**：`.pptx-cache` 最多保留 120 个处理结果（按 mtime），新增 `bin clean` 与 `.gitignore`。
- **测试**：33 → 35 项，新增"两次构建 slide XML 哈希一致"的确定性测试与"mode 元数据可读"测试；修正一条 v1.7 遗留的过期断言（双色图现在按设计输出 JPEG，测试却只数 PNG）。

### Docs

- `references/style-atlas.md`：新增 A/B/C 证据分级、"什么场景不该用表现型"排除表、品牌 hex 的适配约束；把"某机构年度色"改成趋势近似值并加商标说明。
- `LICENSES.md` / `README.md`：修正"不打包任何第三方字体"的过期声明，新增 §2.1 捆绑字体表（OFL 义务、保留字体名）。
- 新增 `references/ip-audit-v1.8.md`、`scripts/audit_ip.py`、`bin ip`：依赖/字体/素材/商标四类自检，可复现。

### Changed

- `swiss-red`：`accent #C2000F`（文字，5.77:1）与 `solid/block #E30613`（色块）分离；`acid-lime`：`support #EE0077`、`darkGround #180A2E` 由生成器产出。
- 构建产物的 `keywords` 带版本与模式，便于追溯；`package.json` 升到 1.8.0。

### Known limits

- `audit_ip.py` 只做"包内可核对"的许可与商标检查，不做实质性相似比对，也不覆盖 AI 模型服务条款。
- 风格图谱的 58 条样本仍以 B 级证据为主；关键参数商用前需一手材料复核。

## 1.7.0 — 2026-12-04

本版解决 v1.6 的方向性问题：规则只承认"安静、低饱和、双色相"一种正确答案，把 Acid、拼贴、新丑风、Y2K 系统性判为缺陷。v1.7 把审美从"一套标准"改成"一组可切换的约束"。

### Added

- **`style` 开关**：`style.mode`（`restrained` / `expressive`）与 `style.family`（10 个家族）。`audit_color` / `audit_style` / `audit_composition` / `audit_layout` 读取模式切换阈值，CLI 自动从 spec 透传。
- **`display` 页型**：1–5 行超大主张，共用一个字号并按最长行自动收缩；支持语义色 token、硬边色块、满版 `field`、旋转、逐行错位、描边字（PowerPoint-only）、图注与页码自动选可读墨色。第一行自动成为真正的 title 占位符。
- **`treatment` 图像处理**：`scripts/duotone.py` 双色映射（线性光插值）、网点半调、posterize、颗粒、纸上墨量（`paper`/`ink`）、gamma；`image` 页三种 variant 全部接入，按（源图, 参数, mtime）哈希缓存到 `.pptx-cache/`。
- **8 套高辨识度色板**：`acid-lime`、`y2k-chrome`、`swiss-red`、`riso-pink-blue`、`electric-brights`、`hyper-collage`、`ultraviolet-ember`、`quiet-luxe`。由 `scripts/make_palette.py` 生成：Lab 插值 12 级、角色派生、WCAG 逐对校验、自动微调并记录。
- **块面色与文字墨色分离**：角色新增 `block / blockAlt / blockThird / onBlock / supportInk / signalInk`。纯荧光色可以做满版色块（不要求对 ground 有对比度），但必须有独立的可读墨色。这解决"荧光只能当点缀"的错误约束。
- **`references/style-atlas.md`**：10 个家族的气候、证据、色板、字体、装置、图片、适用/禁忌；58 条样本表（25 条本轮联网核验 + 33 条行业定位样本）；蒸馏矩阵（观察 → 参数）；高饱和变廉价的反模式表；审计阈值对照表。
- **两份校准 demo**：`demo/acid-editorial.pptx`（expressive，6 页）与 `demo/swiss-red.pptx`（restrained，5 页），均通过全部七项审计。
- 回归测试增至 33 项（display 构建 / 超大字号写入 / title 占位符 / 空行拒绝 / 双色图嵌入 / 审计模式参数）。

### Fixed

- **`audit.py` 有效背景**：新增"满版实色矩形即 ground"识别。此前 `display` 页文字压在 `field` 上时，对比度按 layout 白底计算，产生假报警（1.0:1）。
- **页码/图注压色块不可读**：`display` 页按背后实际 ground（field 或与页码区相交的 block）自动选 `#0A0A0A` / `#FFFFFF` / 主题墨色中对比度最高者。
- **`display` 行盒重叠**：行盒高度从 `1.18×行高` 改为 `行高 + 0.02`，消灭 15% 假重叠，同时保持紧行距。
- **`editorial` 注释被误判为正文**：注释移到 y=6.3 的页脚带并升到 11pt，几何审计恢复 100。
- **Acid 色板深色态发橄榄绿**：手工指定 `dark.bg #180A2E` 等一组深夜紫角色，替换由柠檬色相推导出的橄榄黑。

### Changed

- `swiss-red` 文字红从 `#E30613` 改为 `#C2000F`（对纸白 5.77:1），`#E30613` 保留为色块填充；瑞士红仍是瑞士红，但小字不再踩 4.43:1 的线。
- `acid-lime` 洋红从 `#FF2E88` 改为 `#EE0077`（对柠檬 3.32:1），满足大字 3:1，同时保持荧光感；`#FF2E88` 仅作参考色留在文档里。
- `expressive` 模式下不再检查"中性色下限"与"满版色块页比例"——海报可以 100% 彩色；`HUE_SPRAWL` 上限放宽到 8，`SWATCH` 上限 26，非色块页彩色数上限 7。
- `expressive` 模式下 `TOP_BAR` / `ACCENT_STRIPE` 不报（视为版式装置），`TITLE_UNDERLINE` 降为 low，`ACID_GREEN` 从 high 降为 low 并改写建议（要求整体气候支撑）。
- `references/deck-schemas.md` 增加 v1.7 字段表与两个可直接粘贴的示例。
- README 增加"两种气候"的对照与色板清单。

---

## 1.6.0 — 2026-12-04

本版目标是把 v1.5 评审里提出的六类问题全部落地，并把"能跑"变成"可交付"：修复正确性缺陷、让审计不再自我豁免、补上渲染级检查、加 Schema 与 CLI、重构文档。

### Fixed

- **标题不是 title placeholder**：PptxGenJS 的 `placeholder:'title'` 会忽略自定义坐标（实测写入母版 914400 EMU），因此改为"普通文本框 + 后处理"：`addTitle()` 把标题命名为 `TITLE`，`postProcess()` 注入 `<p:ph type="title"/>` 并为每个 layout 补一个 idx=0 的 title placeholder。结果：`slide.shapes.title` 可读（大纲视图与读屏器可用），坐标与 v1.5 完全一致。
- **图表绘图区靠估算**：覆盖层（参考线、标注）此前用 `chartPlotBox()` 估计绘图区。新增 `CHART_PLOT` 常量作为唯一真源，并在 `postProcess()` 里为柱图/折线图写入 `<c:manualLayout><c:layoutTarget val="inner"/>`，饼/环图跳过。XML 与覆盖层现在由同一组数字驱动。
- **`render_preview.py` 复用旧目录时报 `slide-01.png` 缺失**：根因是清理旧图时 `slide-*.png` 与 `slide*.png` 两个 glob 命中同一个文件，重复 `unlink()` 抛 `FileNotFoundError`。改为集合去重，并删除同目录旧 PDF。CLI 也会先清空预览目录。
- **`HISTOGRAM_GAP` 规则从未触发**：规则内部引用了未定义的 `chart` 变量，异常被 `except: pass` 吞掉，于是直方图间隙永远不报。改为读取 `shape.chart.part.blob`，失败时打印警告而不是静默。该缺陷由新增回归测试发现。
- **`statement` 页的 `tone: "dark"` 被静默忽略**：现在按 tone 选择母版与角色色，深色结尾页不再渲染成浅色。

### Changed

- **审计不再自我豁免**：`audit_color.py` 的 MONOCHROME 不会因为"图表里有两个色相家族"就静默通过；只有"中性 >88% 且数据层 <2 个色相家族"才扣分，其余情况输出 `GROUND_ONLY_NEUTRAL`（info，不计分），把"安静 ground + 数据着色"显式记录下来。`audit_chart.py` 的来源/单位改为"结构化字段优先 + 严格文本兜底"，`来源：待补/TODO/无` 不算来源。
- **新增图表规则**：`CHART_HUE_SPRAWL`（图表内 >3 个色相家族）、`PIE_SIMILAR_SLICES`（任意两片占比差 <3 个百分点）、`HISTOGRAM_GAP`、`CLAIM_NUMBER_UNSUPPORTED`（标题/takeaway/标注里的数字无法由数据推导）、`BAR_NON_ZERO_BASELINE`。
- **环图中心标签盒**：value `y: cy-0.54, h: 0.80`；label `y: cy+0.34, h: 0.32`，消除与"一次改造"标签 29% 的重叠。

### Added

- `scripts/audit_render.py`：渲染级文字审计。按形状自身文字颜色建掩膜（阈值 18/45），用 6 px 细线过滤排除引线误报，区分 `TEXT_OVERFLOW`（>12 px high / >4 px medium）、`TEXT_WIDE`、`TEXT_TIGHT`、`INK_NEAR_EDGE`。
- `scripts/lib/label-place.js`：标签碰撞避让（四方向 + 两个远距候选，按重叠面积/线段相交/越界距离打分），接入 linework contour 标签，取代 0.72 in 魔数。
- `scripts/histogram_bins.py`：Freedman–Diaconis / Sturges / square-root / 固定宽分箱，宽度吸附 1/2/2.5/5/10×10^k，输出可直接粘进 spec 的块；也接受纯数字输入。
- `schemas/deck-spec.schema.json` + `scripts/validate_spec.py`：页面类型、图表 categories 1–8 / series 1–3、pie ≤5 类且单系列、histogram `barGapWidthPct` 恒 0、linework 坐标 0–1、route 需 points / contour 需 paths。
- `bin/pptx-aesthetic.js`：`validate / build / render / audit / all` 一条命令跑完并输出审计汇总表；`package.json` 加 `bin`、`validate`、`all`、`test`。
- `tests/run_tests.py`：24 项回归检查（标题占位符、manualLayout、schema 正负例、直方图分箱、五条图表规则的负例、MONOCHROME 计分、标签避让、旧预览目录回归）。
- `scripts/audit_house_style.py`：跨 deck 检测"自家风格"——比较 ground 色（ΔE <10）与标题字体是否趋同。
- `references/evidence-base.md`：每条规则的证据来源、效应量与置信分级（A 测量 / B 一致建议 / C 小样本 / D 暂定）。
- `references/playbooks.md`：课程汇报 / 项目提案 / 开题答辩 / 路演 / 简历五套结构。
- `references/house-style.md`：如何发现并打破自己的默认风格。
- `palettes/signal-cobalt.json` + `examples/cool-direction.example.json` + `demo/cool-direction.pptx`（4 页）：冷灰 + 无衬线的反方向 demo，用来证明规则不等于暖纸皮肤。
- `references/award-visual-distillation.md` 的样本阈值标注为 D 级（暂定，5 张图）。

### Validation

- `python3 tests/run_tests.py` → 24/24 passed。
- `demo/line-chart-craft.pptx`（5 页）：geometry 100 / AI-flavor 0 / composition 100 / colour 100 / layout 100 / charts 100 / render 100。
- `demo/chart-types-proof.pptx`（2 页）：100 / 0 / 100 / 100 / 100 / 100 / 100。
- `demo/cool-direction.pptx`（4 页）：100 / 0 / 100 / 95 / 100 / 100 / 100（琥珀信号已按对比度改为浅底 `#9A6414`、深底 `#D9A24A`）。
- 回归：`award-visual` 100/0/99/100/100、`award-case` 100/0/100/90/100/100、`agency-deck` 100/0/100/95/100、`all-pages` 100/22/98/95/100，render 均 100。
- `audit_house_style.py` 在四份旧 demo 上检出 ground 与标题字体趋同（三份 `#F3EEE4` + Noto Serif CJK SC），这正是新增 `signal-cobalt` 与 house-style 文档的原因。

## 1.4.0 — 2026-12-04

### Added

- `references/award-visual-distillation.md`: v1.4 award-deck colour/layout distillation. Five public cases (Magnolia, Liégeois, Stork, Genie IPA, Orlagh), measured colour roles/areas, 5:6 editorial split, 5×2 evidence grid, two-island + hinge, one-keyword title colour, 12+10 checklists, and a “what not to copy” boundary.
- `references/award-visual-data.json`: raw hex, area share, bbox and ratio measurements; explicitly labels portfolio renders vs original deck files.
- `palettes/archive-warm.json`: warm paper ground, oxblood material, sage support, brass signal; 12-step light/dark neutral scales; per-role contrast verified (text 15.0:1, muted 6.2:1, accent 5.8:1, support 5.1:1, on-accent 8.1:1).
- `scripts/audit_color.py`: area-based colour architecture audit — ground/neutral/chromatic shares, hue families, colour-field pages, pure black/white, monochrome warning; JSON + Markdown; `--strict`.
- `scripts/audit_layout.py`: layout geometry audit — safe margins, title zones, near-50/50 text columns, picture scale, 12-column fit; JSON + Markdown; `--strict`.
- `examples/award-visual.example.json` + `demo/award-visual.pptx`: 6-page original “Atelier North” study using `archive-warm`, 5:6 editorial split, 5×2 timeline, two-family colour, and one-keyword title highlights.
- `demo/award-visual-preview/`, `demo/award-visual-audit.md`, `demo/award-visual-style-audit.md`, `demo/award-visual-composition.md`, `demo/award-visual-color-audit.md`, `demo/award-visual-layout-audit.md`.

### Changed

- `build_deck.js`: optional `highlight` object on cover/statement/editorial/poster/metrics/timeline/closing titles — one run in a second colour, not the whole title; not a `**` markdown parser.
- `build_deck.js`: plain cover accepts optional `motif`/`motifY` (thin route line); plain closing accepts optional `bodyY`.
- `build_deck.js`: editorial point detail raised from 10.5 to 11 pt and its rule extended to the last point; `resolveTone()` accepts per-palette `onAccentMuted` and `support` (fallback preserves old palettes).
- `audit_style.py`: a real timeline (long horizontal rule + three labels) is no longer flagged as `THREE_EQUAL_COLUMNS`; card walls without the timeline rule still are.
- `references/design-principles.md`: colour section rewritten from 60–30–10 to the four-role area model; layout adds 5:7/4:8/7:5/5:6, 5×2 grid, two-island hinge, one off-grid break; quick table updated.
- `references/agency-deck-patterns.md`: added §12 quantitative patch and pointer to the new evidence file.
- `SKILL.md`: v1.4 summary, reading list, five audits, Gates 11–12, colour/layout hard rules, new commands.
- `README.md`: v1.4 overview, directory tree, quick start, audit results, boundaries, sources.
- `LICENSES.md` / `THIRD_PARTY_NOTICES.md`: reference images are analysis-only and not packaged; `archive-warm` is an original palette, not an extracted brand palette.

### Validation

- `demo/award-visual.pptx`: 6 pages; geometry 100/100; AI-flavor 0/100; composition 99/100 (0 warnings, 5 fingerprints / 6 pages, diversity 83%); colour 100/100 (average neutral 83.0%, chromatic 17.0%, max 2 families/page, 1 colour-field page); layout 100/100 (4 title zones, 0 margin violations, 0 small-image pages, 0 loose-grid pages).
- `audit_color.py` on v1.3 decks surfaces the intended weakness: `award-case` 90/100 with `MONOCHROME` (neutral 90.9%) and `PURE_BW`; `agency-deck` 95/100 (`MONOCHROME`, 88.5%); `image-led` 100/100; `real-photo-cover` 95/100 (`MONOCHROME`, 98.9%).
- `audit_layout.py` on v1.3 decks: award-case 100, agency 100, image-led 100, real-photo-cover 100.
- Regression builds with current code: award-case 12 pages 100/0/100; agency-deck 9 pages 100/0/100; image-led 8 pages 100/0/100; real-photo-cover 1 page 100/0/100.
- Negative calibration: `audit_color.py` flags one hue + grey and pure black/white; `audit_layout.py` flags text outside 0.55 in and >5 title zones; both are advisory except the safe-margin high finding.

### Fixed

- v1.4 cover: removed the cover title highlight that pushed “呼吸” onto a third line and shrank the 62 pt title; cover stays two lines, with a brass route line instead.
- v1.4 poster: body shortened to one line so “光。” no longer orphans on its own line.
- v1.4 timeline: second body shortened so “一遍。” no longer orphans.
- v1.4 closing: body moved from 3.05 to 3.6 in to remove a 33% text-box overlap with the 54 pt title, while staying closer than the old 3.72 default.
- v1.4 editorial: detail text shortened to <25 CJK characters so the 11 pt note is not misread as body text by `audit.py`.
- `audit_layout.py`: `GRID_LOOSE` now counts distinct off-grid x anchors, not every text block; a cover with five text blocks sharing one 0.9 in edge is one decision, not five mistakes.

### Not claimed

- `audit_color.py` is an area-based heuristic over shape fills + weighted text; it does not read the brand guideline, does not measure rendered pixels, and does not judge whether a monochrome deck is artistically right. `MONOCHROME` is low severity, not a failure.
- `audit_layout.py` measures text boxes, not optical margins; centred/full-bleed/intentional off-grid blocks are reported, not forbidden. A 100 does not mean the composition is good — `audit_composition.py` + human review still decide.
- The five reference decks are read-only evidence. Their images are downloaded to `demo/tmp-ref` for local colour analysis only; they are not packaged, not uploaded as a gallery, and not reused in the demo.
- `archive-warm` is an original palette built from the *relationships* observed (warm ground / material / support / signal), not a copy of Stork’s exact hex set.

# Changelog

## 1.5.0 — 2026-12-04

### Added

- `linework` page type: native route/contour drawing with `addLine`, `addCurve` (custGeom + cubic Bézier), `addDot`, dashed projections, arrowheads, endpoint rings, point labels and up to three leader annotations. Coordinates are 0–1 relative to the page field; `accentFrom` / `dashedFrom` control the shift from past to projection.
- `references/line-and-chart-craft.md`: seven line functions (rule, route, bracket, leader, reference, grid, enclosure), line weights/dash/arrow grammar, route/contour recipes, chart selection matrix, pie/bar/histogram/line rules, annotation grammar, PptxGenJS/python-pptx mapping, schema summary, 12 manual checks, and commercial boundaries.
- `scripts/audit_chart.py`: native-chart XML audit — chart type, series/category counts, pie/doughnut single-series and ≤5 categories, positive values, 3D, data labels (including PptxGenJS per-point `<c:dLbl>` blocks), legend, source/unit on the page, length mismatch, non-numeric values, duplicate categories, chart area; JSON + Markdown; `--strict`.
- `examples/line-chart-craft.example.json` + `demo/line-chart-craft.pptx`: 5-page original “Atelier North / 动线观察 02” study — dark cover, route page, doughnut budget page, bar page with target line and one callout, line page with two series and endpoint callout.
- `examples/chart-types-proof.example.json` + `demo/chart-types-proof.pptx`: 2-page pie/histogram proof; histogram uses pre-binned equal categories, `barGapWidthPct: 0`, direct counts, unit/source.
- `demo/line-chart-craft-preview/`, `demo/chart-types-proof-preview/`, and five-audit + `audit_chart.py` reports for both demos.

### Changed

- `build_deck.js`: `ALLOWED_TYPES` adds `linework`; `renderLinework()` supports `route`/`contour`, 0–1 points, accent/dash segments, arrows, markers, labels, leader annotations, optional ruler grid and legend.
- `build_deck.js`: `renderChart()` rewritten around native PptxGenJS charts. Adds normalized `bar/column/histogram/horizontalBar/line/pie/doughnut/donut`, `layout: editorial|full`, single-series colour discipline, legend/label options, `majorUnit`, `minValue/maxValue`, `holeSize`, `lineSmooth`, `lineSize`, `lineDataSymbol`, `barGapWidthPct`, `referenceLine`, `annotations`, `centerLabel`; source/unit remain editable text.
- `build_deck.js`: `chartPlotBox()` calibrated to the rendered 16:9 chart plot (left 6%, right 90% for bar / 98% for line, top 1.5%, bottom 85.5%) so native overlay callouts land on data points; still an approximation that must be checked in PowerPoint.
- `build_deck.js`: chart validation — categories 1–8, series 1–3, equal values length, pie/doughnut 1 series and ≤5 categories, annotations ≤3; linework validation — route 2–8 points, contour 1–4 paths of 3–10 points, all coordinates 0–1.
- `audit_color.py`: native chart and deliberate line colours are reported as a separate data layer; the `MONOCHROME` warning is suppressed only when native charts occupy at least 30% of pages and carry at least two hue families. Old deck scores are preserved (`award-case` 90, `agency-deck` 95, `image-led` 100, `real-photo-cover` 95).
- `SKILL.md`, `README.md`, `references/deck-schemas.md`, `references/design-principles.md`, `references/evaluation-rubric.md`, `references/research-notes.md`: v1.5 linework/chart fields, Mode E, Gates 13–14, rubric dimension 15, commands, audit results, research sources.

### Validation

- `demo/line-chart-craft.pptx`: 5 pages; geometry 100/100; AI-flavor 0/100; composition 100/100 (5 fingerprints / 5 pages); colour 100/100 (data layer: 3 native-chart pages / 3 hue families; ground remains quiet); layout 100/100; native charts 100/100 (3 charts: doughnut 1 series × 4, column 1 × 5, line 2 × 6; source/unit complete).
- `demo/chart-types-proof.pptx`: 2 pages; geometry 100/100; AI-flavor 0/100; composition 100/100; colour 100/100; layout 100/100; native charts 100/100 (pie 1 × 4, histogram 1 × 5; source/unit complete).
- Regression builds: `deck-spec` / `award-case` / `agency-deck` / `image-led` / `award-visual` still build. `audit_color.py` old scores unchanged; `audit_chart.py` finds no high findings in the v1.5 demos.
- Visual inspection: linework page has no duplicate page number; bar page uses one sage colour, reference label sits left of the plot, annotation endpoint lands on the last bar; line page uses a 20–70 non-zero axis and 20-unit grid; pie/histogram proof has contiguous histogram bars.

### Fixed

- Chart single-series colour: `chartColors` now passes only the first colour for one-series bar/line charts; multi-colour is reserved for pie/doughnut and multi-series.
- Bar chart data labels moved inside the bar (`inEnd`) with off-white text so the callout leader no longer crosses the “61” label.
- Reference-line label for vertical bar charts moved to the left of the plot area; no longer sits on the tallest bar.
- Chart annotations clamped below the title zone (y ≥ 1.68 in) and text/note boxes separated by 0.02 in to pass `audit.py` overlap checks.
- Linework kicker moved to the top-right, title to y=0.55, removing the top-margin finding and duplicate index.
- Linework/chart label and note text boxes reduced to 0.30/0.28 in with 0.32 in offset; removes the 11% box overlap false positive.
- `barGapWidthPct: 0` is respected for histograms (previous `|| 48` fallback turned zero into 48).
- `render_preview.py` stale-preview failure was caused by an old output directory; clean rebuild produces all PNGs. The script still deletes stale `slide-*.png` before `pdftoppm`.

### Not claimed

- Chart overlay reference lines/annotations are native shapes with approximate plot coordinates, not chart-embedded objects. Re-check after changing legend position, axis label width, or canvas ratio.
- `audit_chart.py` does not judge whether the data is true, whether the chart is misleading, or whether a callout covers a data label; rendered pages and PowerPoint remain the final check.
- Histograms are not auto-binned; the caller must supply bins. PptxGenJS does not provide a native histogram binning API.
- `linework` is not a general diagram editor; it covers route/contour pages, not arbitrary flowcharts.
- No third-party templates, images, fonts, or code were copied. PptxGenJS and python-pptx are MIT dependencies.

## 1.3.0 — 2026-12-04

### Added

- `cover.variant="image"`: `full` (full-bleed + scrim) and `split` (image + solid text panel), with editable title/subtitle/note/credit.
- `image.variant="full"`: full-bleed photo page with overlay title, caption, credit.
- `image.variant="diptych"`: two-image page with per-image captions; two different evidence, not the same photo recropped.
- `imageBrief` schema: subject / purpose / sourceType / license / credit / alt / disclosure / notEvidence; required for image covers and full/diptych pages.
- `references/image-led-decks.md`: 4 routes, image brief, six cover recipes, text-over-image rules, rights ladder, 12 failure modes, 10 delivery questions.
- `references/motion-design.md`: motion verbs, timing table, transitions, Morph rules, storyboard schema, per-page recipes, 7 failure modes, 12 self-checks, native boundary.
- `scripts/audit_image.py`: preflight for brief/rights/resolution/aspect/file size/text-over-image contrast/reuse; JSON + Markdown; `--strict`.
- `scripts/audit_motion.py`: storyboard audit for build count/order/effects/duration/delay/hold/transition variety/Morph; static decks pass as `mode: static`.
- `scripts/add_transitions.py`: optional native transitions using `power-pptx` (MIT); fade/cut/wipe/push/cover/morph/none; readback verification.
- `requirements-motion.txt`: optional `power-pptx>=2.14,<3`.
- `examples/image-led.example.json` + `demo/image-led.pptx`: 8-page fictional image-led proposal.
- `examples/real-photo-cover.example.json` + `demo/real-photo-cover.pptx`: 1-page real-photo cover proof using a NASA public-domain satellite image (credit + sourceUrl + `public-domain` sourceType).
- `demo/assets/`: four AI-generated concept images (marked non-real) + one NASA public-domain satellite image for the real-photo cover proof.
- `demo/compare-v13.jpg`: v1.2 text/geometry vs v1.3 image/motion comparison.
- `demo/real-photo-cover-preview/`, `demo/real-photo-cover-audit.md`, `demo/real-photo-cover-image-audit.md`.
- `demo/image-led-preview/`, `demo/image-led-audit.md`, `demo/image-led-style-audit.md`, `demo/image-led-composition.md`, `demo/image-led-image-audit.md`, `demo/image-led-motion-audit.md`, `demo/image-led-motion.pptx`, `demo/image-led-motion-check.json`.

### Changed

- `build_deck.js`: `validateImageBrief()`; image cover and image page variants; `renderCover` accepts `specDir`/`skillRoot`; `renderImage` splits into content/full/diptych.
- `audit_composition.py`: counts full-bleed pictures as visual coverage and exempts image-led pages from the `VISUAL_DENSE` warning (a full-bleed cover is intentional, not clutter).
- `audit.py`: overflow estimate now reads the paragraph `line_spacing` instead of assuming 1.35, removing a false high on the 88 pt two-line poster (actual 1.02).
- `SKILL.md`: v1.3 description, Mode D, Gates 9–10, image/motion commands, optional native transition boundary.
- `README.md`: v1.3 overview, directory tree, image-led quick start, audit results, boundaries, sources.
- `references/deck-schemas.md`: image cover variants, image full/diptych variants, motion block schema.

### Validation

- `demo/image-led.pptx`: 8 pages; geometry 100/100, AI-flavor 0/100, composition 100/100 (8 fingerprints / 8 pages).
- Image audit: 100/100, 4 images, 0 findings; no reuse; text-over-image contrast passes; AI concept images have disclosure + `notEvidence`.
- Motion audit: 100/100, 4/8 pages with builds, no high/medium/low findings.
- `demo/image-led-motion.pptx`: 7 native fade transitions, readback verified; LibreOffice converts to PDF; shape count and speaker notes unchanged.
- Final rebuild used `night-run-crosswalk.jpg` on page 4 and `night-run-route.jpg` + `night-run-shoes.jpg` on page 7; previous build still reused the cover image.
- Real-photo cover proof: 1 page, NASA public-domain image, geometry 100/100, image audit 100/100, text-over-image contrast passes; subtitle moved up 0.1 in to remove a 10% box overlap with the credit/note line.
- Negative tests: `audit_image.py` on a spec with `purpose=装饰`, missing license/credit, `scrim=0`, and no brief → exit 1, score 40, 4 high; `audit_motion.py` on 6 bounce builds/page + missing hold → exit 1, score 0, 8 high + 13 medium. `build_deck.js` also rejects a `licensed` image without a license.
- Regression: v1.2 award-case 12 pages, v1.1 agency-deck 9 pages, v1.0 9-page demo still build; v1.2 remains 100/0/100.

### Fixed

- CJK cover title uses an explicit break (“把城市跑成 / 一条线。”), avoiding “一 / 条线” split.
- Image-page title/credit geometry: diptych credit moved above footer to remove 27% overlap; full-image title 38 pt, diptych 38 pt for consistent type scale.
- All-caps kickers removed from cover/closing (`Night Pace / 2027`, `下一步`), keeping AI-flavor at 0.
- Poster title split into two explicit lines (“今晚， / 跑亮一条街。”), removing the wide comma gap and filling the top half; closing body split after the semicolon to avoid “扩 / 城” orphan; poster body split after the semicolon to keep “把城市跑成” together.

### Not claimed

- Native entrance animations are **not** written. Upstream `power-pptx` marks the entrance API experimental; v1.3 ships a storyboard + audit, not a playback guarantee.
- Morph is available as a native transition but must be previewed in the target PowerPoint version; LibreOffice may not render it.
- `@ejsink/pptxgenjs`, `@jsamuel1/pptxgenjs`, `@bapunhansdah/pptxgenjs` were reviewed but not adopted or tested as animation backends.

## 1.2.0 — 2026-12-04

### Added

- `references/aesthetic-elevation.md`: 10 composition recipes (Monolith, Editorial split, Index, Ledger, Timeline, Specimen, Case triptych, Dialectic, Data portrait, Pause), 5 kinds of tension, 3-pass elevation workflow, 12 taste tests, 7 failure modes.
- `scripts/audit_composition.py`: heuristic composition audit — type roles, max/body scale jump, estimated text density, visual coverage, left-edge clusters, balance, 3×3 grid occupancy, fingerprint diversity.
- `contents` page type: 3–5 sections, real page references, left title + right index; no decorative numbering.
- `editorial` now accepts `tone: "light" | "dark" | "accent"`.
- `statement` plain accepts optional `bodyY`; `table` and `timeline` accept optional `takeaway`.
- `examples/award-case.example.json` + `demo/award-case.pptx`: 12-page fictional award/case-study deck.
- `demo/award-preview/`, `demo/award-audit.md`, `demo/award-style-audit.md`, `demo/award-composition.md`.

### Changed

- `renderContents` typography: title 40 pt, section 18 pt, detail 10.5 pt, page ref 10 pt.
- `renderMetrics` asymmetric: title 38 pt, first label 16 pt, so the page holds 4 role levels instead of 6.
- `renderTable`: optional takeaway line below the table, anchored above the source.
- `renderTimeline`: optional takeaway line, so the page does not end in a large empty band.
- `renderStatement` plain: optional `bodyY`, used on the problem page to create a diagonal rather than a top-heavy page.
- `audit_style.py`: title-underline check now requires horizontal overlap with the title; a line in a different column no longer false-positives.
- `build_deck.js`: `ALLOWED_TYPES` is now 15; page numbers receive the total page count on editorial/timeline/contents.

### Docs

- `README.md`: rewritten for v1.2 (five layers, 15 page types, 10-dimension rubric, 12-page flagship, license boundaries, sources).
- `demo/README.md`: v1.2 files, commands, comparisons, and “no third-party assets” note.
- `references/agency-deck-patterns.md`: added the award-case structure (problem/insight/idea/execution/results/significance) and “what not to copy”.
- `references/research-notes.md`: added v1.2 aesthetic sources and “what was borrowed / what was not”.
- `LICENSES.md` / `THIRD_PARTY_NOTICES.md`: added read-only aesthetic references and a 14th commercial check (`audit_composition.py`).
- `demo/compare-v12.jpg`: v1.1 vs v1.2 visual comparison.

### Validation

- `demo/award-case.pptx`: 12 pages; geometry 100/100, AI-flavor 0/100, composition 100/100 (10 fingerprints / 12 pages).
- `demo/agency-deck.pptx`: regenerated with current code; 9 pages; geometry 100, AI-flavor 0, composition 100 (8 fingerprints / 9 pages).
- Regression builds: v1.0 9-page demo, v1.1 9-page demo, and 5-page all-pages test all build and pass geometry at 100/100.
- Composition scores saturate; v1.2’s gain is narrative completeness, wayfinding, evidence, and composition variety, not a higher score.

### Fixed

- `contents` page: section title width reduced from 4.8 to 4.35 in, page ref moved to 11.45 in; removes 17% overlap found by `audit.py`.
- Kicker casing: “Night Pace / Case Study 2027”, “目录 / Contents”, “下一步 / Next” replace all-caps kickers; removes the `CAPS_KICKER` high finding.
- CJK wrap: contents title uses an explicit two-line break; “我们” is no longer split across lines.

## 1.1.0 — 2026-12-03

### Added

- `direction` block: concept / material / signature / type voice / palette logic / rhythm / banned.
- Three editorial page types: `poster`, `editorial`, `timeline`.
- Variants: `statement.variant="plain"`, `metrics.variant="asymmetric"`, `table.variant="editorial"`, `quote.variant="plain"`, `closing.variant="plain"`.
- `scripts/audit_style.py`: heuristic AI-flavor audit (gradients, cream+terracotta, three equal columns, ghost numbers, caps-lock kickers, repeated skeletons, etc.).
- `references/anti-ai-flavor.md`: 45 slide-specific tells + 7-step de-slop workflow.
- `references/agency-deck-patterns.md`: 10 patterns from public advertising/creative deck analyses.
- `references/research-notes.md`: 8 GitHub anti-slop projects + 6 agency deck analyses, with license notes.
- `palettes/night-pace.json`: hand-built night-running palette (asphalt / reflective silver / safety orange).
- `examples/agency-deck.example.json` + `demo/agency-deck.pptx`: 9-page advertising proposal demo.
- `demo/compare-ai-flavor.jpg`: v1.0 vs v1.1 visual comparison.

### Changed

- Editorial table now uses horizontal rules only, no cell borders.
- `render_preview.py` now removes stale PNGs before rendering, so a shorter deck cannot keep orphaned pages.
- `metrics` supports an asymmetric 1-big + 2-small layout to avoid three equal columns.
- `closing` and `quote` can run without the giant arrow / giant quote mark.

### Fixed

- CJK title wrap in `editorial`: a 13-character title is kept on one line at 39 pt; no more splitting “一个” across lines.
- Route motif moved below body copy on the orange poster page, so it is not read as an underline.
- Table row height increased for editorial variant to avoid a half-empty page.

## 1.0.0 — 2026-12-03

- Initial release: four-layer workflow, 11 page types, 4 palettes, build/patch/analyze/audit/render scripts, 9-page demo, license audit.
