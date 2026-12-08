# Layout Frameworks：先选“原生文件”，再选页面类型

> v2.1 新增。解决的问题不是“页面不够花”，而是**同一套页序被反复套到不同题材上**。
> 页面类型只是零件；框架（framework）决定这些零件按什么顺序、什么阅读动作组合。

## 1. 为什么需要框架层

v2.0 的题材路由已经能决定色彩气候、字体、图像策略，但它没有强制决定**构图语法**。结果医疗和金融都可以写成：

`poster → editorial → timeline`

三页都合规，单份审计也全过，但两份 deck 的同位置页型匹配 3/3。读者看到的不是“医疗”和“金融”，而是同一个模板换了颜色。

框架层的规则：

1. **先声明这份 deck 是什么原生文件**：临床路径、信用备忘录、摄影随笔、学术海报、提案、政策简报、产品发布、数据故事、设计评审、工作坊。
2. **再由原生文件决定页序**，不是由“我手头最顺的 page type”决定。
3. **页序是证据**：同一批 3 份以上 deck，任意两份不得页序完全相同；同位置页型匹配建议 < 50%。
4. **`editorial` / `timeline` 不是默认骨架**：它们只用于“并置论点”和“真实时间顺序”。

`meta.framework` 是可选字段；一旦声明，`scripts/audit_portfolio.py` 会把它和页序一起打印出来。

## 2. 十二个框架

| id | 原生文件 | 页序 | 构图装置 | 适用 | 不要 |
|---|---|---|---|---|---|
| `consulting-issue` | 咨询议题树 | 主张 → 拆解 → 证据 → 选项 → 建议 | 行动标题 + 议题树/矩阵 + 单页单结论 | 战略、增长、组织、市场进入 | 三栏图标卡；每页都放 2×2 |
| `investment-memo` | 投资/信用备忘录 | 结论 → 时间线/两张表 → 风险 → 动作 | 横向 memo 行；二元对照；单点结论 | 金融、投资、授信、董事会 | 利润表三卡；四等分时间轴 |
| `clinical-pathway` | 临床路径表 | 问题 → 路径节点 → 变异/分支 → 结果 | 折线路径；决策节点；回退虚线 | 医疗、护理、公共卫生、患者旅程 | 等距时间轴；四栏流程卡 |
| `academic-poster` | IMRAD 学术海报 | 问题 → 方法 → 结果 → 结论 | 三栏海报阅读；图/表/视觉摘要 | 开题、答辩、会议 poster、研究汇报 | 把论文段落直接搬上 slide |
| `agency-case` | 案例片/提案 | 洞察 → 创意 → 执行 → 结果 | 全出血图 + 一句主张 + 证据页 | 广告、品牌、设计、影视、campaign | 过程图标卡；没有结果的漂亮图 |
| `editorial-feature` | 杂志 feature | 封面 → 跨页 → 侧栏 → 引语 → 结尾 | 栏宽变化、首字/引语、图文咬合 | 文化、人物、品牌故事、城市观察 | 每页同一栏宽；假引语 |
| `photo-essay` | 摄影随笔 | 封面图 → 全出血 → 细节/双联 → 收束 | 图片承担色彩；文字只做锚点 | 美食、旅行、地方、产品、纪实 | 用文字卡解释照片；双色化食物 |
| `product-launch` | 产品发布 | hero → 问题 → demo → 证据 → 价格/可得性 | 大产品图；一句 benefit；单页单 feature | 硬件、SaaS、消费产品、发布会 | 功能清单墙；假参数 |
| `data-story` | 数据故事 | 标题结论 → 注释图 → 行动 | 一页一个 message；一条注释；来源 | 经营分析、研究、财报、增长复盘 | 无来源数字；每页多个 chart |
| `policy-brief` | 政策简报 | 问题 → 证据 → 选项 → 建议 → 实施 | memo 行；选项对照；风险/收益 | 政府、智库、公益、内部政策 | 把政策文本逐条搬页 |
| `architecture-review` | 设计评审 | 场地 → 概念 → 平面 → 剖面 → 细部 | 图为主；线图/平面；比例尺 | 建筑、室内、景观、展陈、设施 | 效果图堆叠；无比例/无标注 |
| `workshop` | 工作坊 | 目标 → 模型 → 练习 → 反馈 → 迁移 | 单点模型 + 练习页 + 回收页 | 培训、教学、内训、共创 | 讲师简历当封面；满页理论 |

## 3. 十二个框架的页面配方

### 3.1 `investment-memo`：金融不是“三栏”，是“两张表的时间差”

推荐页序：`cover-type → memo → poster / closing`

- `cover-type`：标题成为图像，96–132pt；只留一句副标题；不要 `statement` 的 48pt 标题冒充封面。
- `memo`：横向行，每行 `label + text`；用横规分隔，不用左右两栏、不用表格。标签是“账面 / 时间 / 判断 / 动作”，不是“第一、第二、第三”。
- `poster` / `closing`：单点行动，不写“谢谢聆听”。

不适合：把三个风险点做成三张等权卡；把时间差做成四等分 timeline；没有数据却画瀑布图。

### 3.2 `clinical-pathway`：路径不是等距时间轴

推荐页序：`poster → linework(route) → statement`

- 路径要有**决策节点、分支、回退**；等距四栏会撒谎。
- `linework` 的 `mode:"route"` 只放 4–6 个标签；标签密度按投影距离测，13–16pt 是下限。
- 最后用 `statement` 收束到“下一步”，不要用“谢谢”。

### 3.3 `academic-poster`：IMRAD 是三栏阅读，不是三张卡

推荐页序：`cover-type / poster → statement(问题) → chart/table(方法/结果) → statement(结论)`

- 学术海报的阅读顺序是列，不是卡片；一列可以同时有图、表、注释。
- 结果页必须给 `source`、`n`、`unit`；没有显著性的图不要写“显著”。
- 不要用 3 个圆角图标卡代替方法/结果。

### 3.4 `agency-case`：洞察 → 创意 → 执行 → 结果

推荐页序：`statement(洞察) → image/editorial(创意) → image/metrics(执行) → metrics(结果)`

- 创意页让图承担情绪；执行页让证据承担可信度；结果页只放 1–3 个真数字。
- 没有结果就写“过程/假设”，不要编“提升 300%”。

### 3.5 `editorial-feature`：栏宽要有变化

推荐页序：`cover-type → editorial(跨页) → quote → closing`

- 封面标题 96–132pt；跨页页标题 39–54pt；侧栏 12–14pt；引语 28–36pt。
- 同一份 deck 至少一次“宽栏 → 窄栏”或“全出血 → 纸面”的切换；不要每页同一栏宽。
- 引语必须真实；没有引语就用 `statement`，不要编。

### 3.6 `photo-essay`：颜色住在照片里

推荐页序：`cover(image) → image(full) → image(detail/diptych) → closing(paper)`

- 食物、地方、产品：优先全彩；不要默认双色。
- 图片页只放一个锚点句；不要把照片当背景再压三张卡。
- 图片授权、肖像权、水印按 `references/image-led-decks.md` 与 `data-integrity.md` 处理。

### 3.7 `consulting-issue`：议题树不是四张卡

推荐页序：`cover-type → statement(结论) → memo(议题拆解) → chart/table(证据) → statement(建议)`

- 第一页就给结论，不要“背景—现状—分析—建议”四段式拖到第 5 页。
- 议题拆解用 `memo` 的 label + 判断句，或 `linework` 的分支路径；不要用四张等权图标卡。
- 每个证据页只回答一个子问题；标题写成行动标题，不写“分析”“数据”。
- 结论页必须能回指前面的证据；不能出现“因为所以”但没有数据。

### 3.8 `product-launch`：hero 不是功能清单

推荐页序：`cover(image/poster) → statement(问题) → image(hero) → metrics(证据) → closing(可得性)`

- 封面只卖一个 benefit；产品图必须真实或明确标注概念图。
- 功能页最多 3 个 feature，每个 feature 对应一个使用场景，不做 2×3 图标墙。
- 参数、价格、发布日期必须有来源；没有就写“待定”，不要编。
- 发布会的“demo”页可以是 image/linework，但不要用假 UI 截图冒充真实产品。

### 3.9 `data-story`：一页一个 message

推荐页序：`cover-type → chart(结论) → chart(对比/拆解) → memo(行动) → closing`

- 每张图只留一个 annotation；标题就是图的结论，不是“销售额趋势”。
- 图表必须有单位、来源、retrieved、sourceType；没有来源的数字不能进 deck。
- 第二张图只回答第一张图引出的问题；不要连续放 4 张同型图表。
- 最后给动作，不给“谢谢聆听”。

### 3.10 `policy-brief`：选项要能被比较

推荐页序：`cover-type → memo(问题/判断) → table(选项对照) → memo(风险) → closing(建议)`

- 选项对照用 `table` 的 3–5 列，列是判断维度，不是部门名。
- 每个选项写成本、收益、风险、实施条件；没有数据的格子写“未知”，不要留空。
- 建议页只推荐一个选项，并写“不选另外两个”的理由。
- 不要用政策原文逐条搬页；用 memo 行转译成判断。

### 3.11 `architecture-review`：图是证据，不是效果图

推荐页序：`cover(image) → image(场地/现状) → linework(平面/剖面示意) → table(指标) → closing`

- 平面/剖面用 `linework` 做示意，标注比例尺或“非按比例”；不要伪造 CAD 精度。
- 效果图必须标注“方案效果图”，不能当建成实景。
- 指标表写面积、容积率、日照/消防等可核验项；没有数据就写“待核”。
- 图片版权、摄影师、甲方授权按 `image-led-decks.md` 处理。

### 3.12 `workshop`：不是讲师简历

推荐页序：`cover-type → statement(目标) → bullets(模型) → memo(练习) → closing(迁移)`

- 封面写“参与者能带走什么”，不写讲师头衔堆叠。
- 模型页最多 3 条；每条配一个例子，不配图标。
- 练习页给时间、产出物、分组方式；不要只写“讨论一下”。
- 结尾写“回到岗位后的第一步”，不写“感谢聆听”。

## 4. 封面：字体不能“像内页”

封面是独立体裁，不是 `statement` 加一个 kicker。研究结论很一致：

- Deckary：封面标题 60–72pt，副标题 24–32pt，元数据 18–24pt；标题应是元数据的 2–3 倍。
- Ink Narrates：标题 60–100pt；封面标题要“卖一个判断”，不是“给文件命名”。
- Slidor：主标题 60–80pt，副标题 30–40pt，姓名/日期 18–24pt；最小文字 ≥24pt。
- Acton Circle：type-only 封面可以把主题句设到 96pt；一个真正惊人的数字可以单独成为封面，但不要加第二句解释。
- Swiss Poster：极端尺度对比是层级本身；标题可以成为图像，网格是发射台，不是牢笼。

### `cover-type` 的硬规则

- 中文标题 96–132pt；4–8 字最稳；超过 12 字拆两行或改用 `poster`。
- 只放一个主标题 + 一句副标题；不要正文、不要三行 meta。
- 元数据 9–10pt；副标题 18–24pt；标题与副标题的尺度比 ≥ 4:1。
- 留白 ≥ 40%；一条 accent 规或一个 accent 段足够，不要左侧竖条 + 顶部条 + 角标同时出现。
- 标题必须是真 title placeholder；`cover-type` 已用 `addTitle` 写入。

## 5. 选框架的决策树

```
这份 deck 要让人做什么？
├─ 做一个决定 / 批预算 ───────────── investment-memo / consulting-issue
├─ 讲一个患者/用户要走的过程 ─────── clinical-pathway
├─ 证明一个研究结论 ──────────────── academic-poster / data-story
├─ 卖一个创意或作品 ──────────────── agency-case / editorial-feature
├─ 让人看见一个地方/产品 ─────────── photo-essay / product-launch
├─ 给一组选项/政策建议 ───────────── policy-brief
├─ 评审一个空间/设施 ─────────────── architecture-review
└─ 教会一群人做一件事 ────────────── workshop
```

行业不是框架依据：金融可以做 photo-essay（地方银行）、医疗可以做 memo（医保政策）、食品可以做 data-story（供应链）。**先问“读者要做什么”，再问“这个题材通常用什么证据”。**

## 6. 批量检查

```bash
python3 scripts/audit_portfolio.py \
  path/to/a/spec.json path/to/b/spec.json path/to/c/spec.json \
  --json portfolio.json --strict
```

输出每份 deck 的 `framework`、页序、任意两份的同位置页型匹配。`--strict` 在页序完全相同、3 页以上同位置匹配 ≥50%、或声明了未知 framework 时退出 1。

规则：

- 3 份以上样张，任意两份不得页序完全相同。
- 同位置页型匹配建议 < 50%；0/3 最好。达到 50% 时 `--strict` 会失败，先改页序，不要靠改 framework 名字过关。
- 同一框架可以重复使用，但页序要按内容调整；不要把框架当模板复制。

## 7. 研究输入

封面与编辑设计（A/B 级）：

- Deckary, "Cover Slide PowerPoint"：`https://deckary.com/blog/cover-slide-powerpoint`
- Ink Narrates, "How to Make the Title Slide"：`https://www.inknarrates.com/post/title-slide`
- Slidor, "PowerPoint cover page"：`https://www.slidor.agency/blog/powerpoint-cover-page`
- Acton Circle, "Annual Report Design Cover"：`https://www.actoncircle.co/blog/annual-report-design-cover`
- StyleKit, "Swiss Poster"：`https://www.stylekit.top/en/styles/swiss-poster`
- Lazi Akademie, "Titelgestaltung / Cover"：`https://www.lazi-akademie.de/wiki/grafik-kommunikationsdesign/editorial-design/titelgestaltung-cover/`
- Dijital Dergicilik Okulu, "Cover Anatomy"：`https://www.dergicilikokulu.com/magazine-academy/cover-anatomy-and-first-impression`

框架（实践观察，B 级；不是单一来源的硬规范）：

- Barbara Minto, *The Pyramid Principle*（SCQA / 行动标题）
- Cole Nussbaumer Knaflic, *Storytelling with Data*（一页一个 message、注释优先）
- Sequoia, "Writing a Business Plan"（pitch 的 problem → solution → market → traction → team → ask）
- IMRAD 学术海报实践（problem → method → result → conclusion）
- 信用备忘录/投资备忘录实践（situation → complication → question → answer → risks → ask）
- 杂志 feature 与摄影随笔的版面实践（opener → spread → sidebar → quote → close）

证据等级：A = 官方设计规范/可复核的版式指南；B = 可复核的 practitioner 文章/出版物；C = 本项目样张观察。封面尺度是 A/B；十二框架的页序是 B，不是唯一正确答案。
