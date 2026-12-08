# 侵权与许可证自检报告 — v1.8

> 核验日期：2026-12-04 · 范围：`ppt-aesthetic` v1.8 包内全部代码、文档、字体、demo 素材与依赖
> 结论口径：工程自检 + 人工核对，**不构成法律意见**。商用发行前请让律师复核具体版本与条款。

## 0. 一句话结论

修复后未发现需要停止分发的侵权项。过程中真实发现并处理了 **1 处肖像权缺口**（包内可识别正面人像、无来源记录）、**2 张来源不明的图片**、**2 处文档声明与包内容不一致**（虚假陈述本身构成风险）、**2 处商标表述过强**。自检得分 100/100；残余风险集中在参考样本的使用方式、AI 素材条款、虚构示例数据三处，逐条见 §9。

## 1. 方法与边界

**做了什么**

1. 机器扫描：`scripts/audit_ip.py` 读 `package.json` / `requirements.txt` / `node_modules/*/LICENSE` / `fonts/*` / `demo/assets/*`，识别许可证类型，检查字体许可文本、素材 provenance、文档商标表述与 `LICENSES.md` 的一致性。
2. 人工核对：依赖的实际许可文件、OFL 义务、NASA 使用条款、AI 图披露、文档中 12 个商标的上下文、色板来源。
3. 复现命令：`node bin/pptx-aesthetic.js ip out.json out.md`（等价于 `python3 scripts/audit_ip.py --json out.json --md out.md`）。

**没做什么**（重要）

- 不做"实质性相似"比对。是否抄了某张海报的版式，机器判断不了，只能靠使用方式约束（见 §7）。
- 不覆盖 AI 模型服务商的商用条款。那取决于你用哪个模型、哪个账号、哪一版条款。
- 不覆盖客户品牌资产的授权链（logo、VI 手册、字体授权），那需要客户提供合同。
- 不是法律意见。

## 2. 依赖许可证

| 依赖 | 版本 | 许可证 | 随包分发？ | 义务 |
|---|---|---|---|---|
| `pptxgenjs` | 4.0.1（已锁死） | MIT | 否（zip 不含 `node_modules`） | 若你二次分发其代码，保留版权与许可声明 |
| `jszip` | 3.10.2（已锁死） | **MIT 或 GPLv3（双许可，本项目选 MIT）** | 否 | 保留版权与 MIT 声明；不要因为许可证文件里有 GPL 段落就误判为传染性 |
| `python-pptx` | 1.0.2 | MIT | 否（构建期工具） | 同上 |
| `Pillow` | 10.4.0 | HPND | 否（构建期工具） | 保留许可文本（分发时） |
| `jsonschema` | 4.26.0 | MIT | 否（构建期工具） | 同上 |
| LibreOffice | 本机 | MPL-2.0 / LGPL | 否（仅用于渲染预览） | 不修改、不分发即无额外义务 |

`pptxgenjs` 从 `^4.0.1` 改为精确 `4.0.1`：caret 范围会让不同机器装到不同小版本，许可证与行为都可能漂移；审计脚本依赖确定的 OOXML 输出。

**结论**：运行时依赖全部为宽松许可，无 AGPL/GPL 传染风险；包内不复制其源码，仅通过 npm 安装使用。

## 3. 原创代码

- 根 `LICENSE` 为 MIT，版权人 "PPT Aesthetic Skill contributors"；文档为 CC BY 4.0（README 已声明）。
- 仅参考公开项目的**结构与 API 事实**（Anthropic pptx skill 的 Apache-2.0 结构、PptxGenJS 文档、python-pptx 文档等），未复制代码或文本。
- 明确回避：**PPTist 为 AGPL-3.0**，只学习其"页面 JSON schema"思路，未复制任何代码；`Power Design` 许可无法自动识别，只借鉴方法，不复制其规则文本与 72 个品牌库。
- 详细清单与逐项判断见 `LICENSES.md` §1。

## 4. 字体（本轮新增，也是本轮最大的合规变化）

| 文件 | 许可 | 义务 |
|---|---|---|
| `fonts/ArchivoBlack-Regular.ttf`（89 KB） | SIL OFL 1.1，全文在 `fonts/OFL.txt` | 再分发字体文件必须附 OFL 文本；不得单独售卖字体；**修改版不得使用保留名 "Archivo"** |

- 未对字体做任何修改（原文件来自 `github.com/google/fonts` 的 `ofl/archivoblack`）。
- 嵌入 PPTX/PDF 属于 OFL 允许的文档嵌入，不改变文档的许可。
- 打包脚本会把 `fonts/` 与 `OFL.txt` 一起放进 zip；如果只拷 `.ttf` 不带 `OFL.txt`，就违反 OFL。
- 系统里的 Noto Sans / Noto Serif / Noto Sans CJK 只作为渲染依赖，**未打包字体文件**。
- 生成的 PPTX 里 `theme1.xml` 带一张 `<a:font script="…" typeface="…">` 回退表（Ebrima、Microsoft YaHei 等几十个系统字体名）。那是 OOXML 标准的字形回退映射，**只有字体名、没有字体数据**；`unzip -l | grep .fntdata` 为空，说明没有嵌入任何字体文件。它不产生许可义务，也不影响缺字体时的替换行为。

## 5. 图片素材

**v1.9 起安装包里没有 demo 成片、没有第三方照片**：`demo/` 只作为独立参考链接交付。
包内图片只剩 2 张程序生成纹理（`assets/paper-tooth.jpg`、`assets/demo-texture.jpg`），
由 `scripts/make_texture.py` 固定种子生成，无第三方权利。

| 素材 | 性质 | 许可/条款 | 风险控制 |
|---|---|---|---|
| `assets/paper-tooth.jpg` | 冷压纸纹理 | **程序生成**（`scripts/make_texture.py paper`，种子 11） | 无第三方权利，可随包分发 |
| `assets/demo-texture.jpg` | 混凝土/模板拼缝纹理，acid demo 图页 | **程序生成**（`scripts/make_texture.py concrete`） | 无第三方权利，可随包分发 |
| `demo/assets/*`（AI 概念图、NASA 图） | 历史 demo 素材 | 各自条款 | **不进安装包**；只在独立 demo 链接里，附条款说明 |
| `assets/_unverified/*` | 人像与螺旋楼梯 | **来源未留档** | 打包排除、不参与分发 |

**本轮处理（§5 最重要的变化）**

1. `flash-portrait.jpg`：戴墨镜的年轻男性正面闪光人像，眼部被遮挡但面部可识别。若为真人照片，商用需要模特授权（model release），而包里没有任何来源记录 → 移入 `assets/_unverified/`，打包排除，`audit_ip.py` 跳过该目录并在 notes 中声明。
2. `concrete-spiral.jpg`：曾用于 acid demo 的整版图片页，同样没有来源记录。先用 fBm 噪声程序生成混凝土纹理试替换，实测是一团云状灰度噪声、撑不起整版 → 放弃；改在 `examples/acid-editorial.example.json` 引用 `demo/assets/night-run-crosswalk.jpg`（有 provenance 的 AI 概念图），重建后七项审计仍全 PASS，双色压印下斑马线与标题基线咬合，视觉不输原图。
3. `paper-tooth.jpg`：原本也是无来源照片，改为程序生成纸纹（1881×1254，固定种子），生成器固化成 `scripts/make_texture.py`，可复现 → 权利状态从“未知”变成“本机生成、无第三方权利”。

`audit_ip.py` 原先只扫 `demo/assets/`，漏掉根 `assets/`；已扩展为两处都扫，并跳过 `_unverified`。

## 6. 商标：文档里的 33 处提及

扫描到 12 个商标在文档中出现（D&AD、Pentagram、Nike、Apple、Off-White、无印良品、Bloomberg、Monocle、Pantone、Google、IBM、NASA、Adobe 等），全部是**研究对象式的指名提及（nominative reference）**：

- 没有"官方合作/授权/委托/campaign for"类表述（扫描 0 命中）；
- demo spec 中没有任何品牌名，不存在"某品牌的提案"这种事实性主张；
- `SWISS INTERNATIONAL` 是风格名（International Typographic Style），不是某家公司；
- 文中引用品牌只为说明"这种气候长什么样"，不复制其 logo、VI 或文案。

**本轮修正**：`references/style-atlas.md` 原先把某色彩机构的年度色名称与 `#F0EEE9` 直接绑定，读起来像"官方色值"。已改为"多方趋势报道指向该近似值"，并加商标说明：机构名与色号是对方的商标/授权数据，不做官方比对、不暗示授权。这是本轮唯一需要改文案的商标问题。

## 7. 色板与 hex 的版权

- 颜色值本身通常不受著作权保护（idea/expression 与 merge doctrine），hex 是事实性数据。
- 色板 JSON 由公开趋势报道中的 hex 重新推导、用 Lab 插值生成 12 级，未复制任何第三方色板文件或其命名体系；`acid-lime` 等命名是本项目自取。
- 需要注意的不是版权，而是**商标**：不要把"Pantone 123C"这类编号写进交付物当作标准色号（本轮已按要求清理文档表述）。

## 8. 本轮实际发现（修复前 → 修复后）

`audit_ip.py` 首次运行：**51/100，3 findings**。

| 级别 | 代码 | 问题 | 处理 |
|---|---|---|---|
| high | `LICENSE_CLAIM_STALE` | `LICENSES.md` 写"不打包任何第三方字体"，但 `fonts/` 已有 1 个 TTF | 改写为"只打包一套 OFL 字体"，并新增 §2.1 字体表 |
| medium | `FONT_NOT_DOCUMENTED` | 捆绑字体未在许可文档中具名 | 同上，补来源、义务、保留名说明 |
| medium | `PANTONE_MARK_CLAIM` | 风格图谱把机构年度色名称与 hex 绑定 | 改为趋势近似值 + 商标说明 |
| — | 人工发现 | `README.md` 同样写"不打包任何第三方模板、字体、图标或图片"，与包内容不符 | 改为逐项列明字体与 demo 素材 |
| — | 工具缺陷 | `jsonschema` 的许可读不到（旧字段为空） | 改读 PEP 639 `License-Expression`，正确识别为 MIT |
| — | 工具缺陷 | `jszip` 被误判为 GPL-3.0（实际是 MIT/GPLv3 双许可，文件先出现 GPL 段落） | 检测器识别 "dual licensed" 并记录为 `MIT (dual GPL-3.0)`；否则会误报 high |
| — | 打包缺陷 | `jszip` 未写进 `package.json`，靠 pptxgenjs 的传递依赖才能在开发机跑；干净安装报 `Cannot find module 'jszip'` | 显式声明 `jszip@3.10.2`，并在解压后的空环境用 `npm ci` 重建验证 |
| — | 工具缺陷 | `audit_ip.py` 只扫 `demo/assets/`，根 `assets/` 的 3 张测试图从未被检查 | 扩展扫描路径；补 `assets/README.md` 声明来源状态 |
| high（人工） | `PORTRAIT_UNVERIFIED` | `assets/flash-portrait.jpg` 为可识别正面人像且无来源记录，构成肖像权/隐私缺口 | 移入 `_unverified/`，打包排除，文档写明需 model release |
| medium（人工） | `ASSET_UNVERIFIED` | `concrete-spiral.jpg`、`paper-tooth.jpg` 无来源记录却随包分发 | 前者改用有 provenance 的 AI 图并隔离，后者改为程序生成 |

修复后：**100/100，0 findings**。这不是"没有风险"，而是"包内可自动核对的项目都对上了"。

## 9. 残余风险（工具清不掉，需要人来管）

1. **版式的实质性相似**：风格不受版权保护，但具体某一张海报的构图、文案、图像组合可能受保护。把本 skill 的 demo 当"模板"去复刻某一现有作品，风险由使用者承担。规则里已写明"学关系，不抄版面"。
2. **B 级证据可能出错**：风格图谱的样本表多为二手来源（设计媒体、趋势报告），个别趋势判断可能滞后或不准确；商用提案前用一手材料复核关键参数。
3. **AI 图的服务条款**：输出能否商用取决于模型提供方条款与账号类型；部分法域不承认 AI 单独创作的可版权性，重要项目应做人工再创作并保留过程记录。
4. **NASA 的背书边界**：公共领域不等于可以暗示 NASA 合作；不得使用 NASA logo/insignia，不得写成"NASA 案例"。
5. **字体的再分发**：只发 PPTX 没问题；把 `fonts/*.ttf` 单独抽出来分发，必须带 `OFL.txt`，且修改后要改名。
6. **客户品牌资产**：客户 logo、VI 字体、品牌 hex 的使用权来自客户合同，不在本包许可范围内；品牌色不写入通用色板（`style-atlas.md` §1.11 已写成约束）。
7. **缺字体时的渲染替换**：PPTX 只写字体名，客户机器没有 Archivo Black / Noto CJK 时会回退，字宽变化可能让大字行溢出。这是渲染风险、不是许可风险；交付前在目标机器导出一遍 PDF 核对。
8. **示例数据必须可核验**：v1.9 起两份 demo 的图表改用公开数据（NN/g 2008、World Bank / ITU，均带 `sourceUrl` 与 `retrieved`）；审计器会把“虚构/示例/示意”直接判 high。客户项目仍要替换成客户数据。

## 10. 商用发布前的最小检查清单

- [ ] `node bin/pptx-aesthetic.js ip out.json out.md` 返回 PASS 且无 high
- [ ] 交付 deck 里的图片逐张有 `imageBrief`（sourceType / license / credit / alt）
- [ ] 字体只随包分发 `Archivo Black + OFL.txt`，没有夹带系统字体
- [ ] `assets/_unverified/` 没有进包（`unzip -l` 搜 `flash-portrait` 应为空）
- [ ] 没有把品牌 logo、Pantone 色号、客户未授权的 VI 写进模板
- [ ] AI 图在 slide 上有"概念图"披露，且不作为证据页
- [ ] 若二次分发代码，保留 MIT / OFL / 各依赖的许可文本

## 11. 复现与文件

```bash
python3 scripts/audit_ip.py --json ip.json --md ip.md     # 机器报告
node bin/pptx-aesthetic.js ip ip.json ip.md               # 同上，走 CLI
```

- 机器报告字段：`dependencies` / `python_dependencies` / `fonts` / `assets` / `docs.mark_mentions` / `findings` / `notes`
- 相关文档：`LICENSES.md`（逐项许可）、`demo/assets/README.md`（素材 provenance）、`THIRD_PARTY_NOTICES.md`（第三方声明）
