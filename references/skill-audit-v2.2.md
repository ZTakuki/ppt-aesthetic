# ppt-aesthetic v2.2 全面审计

> 历史审计，测试数为 v2.2 当时的 56/56。v2.2.1 的真实 deck 回归、64/64 测试和新增边界见 `skill-audit-v2.2.1.md`。

> 审计对象：v2.1.0 的代码、schema、文档、样例、打包与审计链。
> 审计日期：2026-12-04。
> 结论：**结构与输入契约层有 10 个 P0/P1 问题，已在 v2.2.0 修复；仍有 10 类边界不能靠代码解决，必须人工验收。**
> 这不是“审美评分”，而是一次工程与规则一致性审计。

## 1. 审计方法

| 层面 | 方法 | 结果 |
|---|---|---|
| Schema | 逐页类型检查必填字段、字段白名单、枚举、列表上限；构造反例 | 发现 4 类漏洞，已修 |
| Builder | 对照 schema 与 renderer，检查“schema 过了但 build 崩/静默截断” | 发现 3 类漏洞，已修 |
| 图片链 | 缺文件、plain image、cover image、diptych、授权字段 | 发现 2 类漏洞，已修 |
| 跨 deck | 同目录 spec、同页序、空 spec、未知 framework | 发现 2 类漏洞，已修 |
| 一键命令 | `bin all` 是否真的跑完质量门 | 发现 image/motion/IP 未接入，已修 |
| 文档 | 命令路径、页型数量、测试数量、版本号 | 发现 5 处漂移，已修 |
| 回归 | `tests/run_tests.py` + 全示例 build + 反例 | **56/56 通过** |
| IP | `audit_ip.py` | 100/100，无 high |

## 2. P0 / P1：已修复

| # | 问题 | 证据 | 修复 | 回归 |
|---|---|---|---|---|
| 1 | schema 允许 `canvas: "4:3"`，builder 固定 16:9 | `meta.canvas` enum 有 4:3；`W/H` 与 `LAYOUT_WIDE` 固定 | schema 只允许 16:9；builder 显式报错 | `canvas-4x3-rejected` |
| 2 | `cover-type` / `memo` 不要求 `title` | builder 的 `require("title")` switch 漏了两个页型 | 加入 switch；schema 加条件必填 | `cover-type-title-required` |
| 3 | schema 只列 32 个 slide 字段，大量合法字段被忽略 | `textPosition`、`sub`、`note`、`images` 等缺失；`additionalProperties` 未关闭 | 补齐 71 个字段；`additionalProperties:false`；加 per-type 条件 | `unknown-slide-field-rejected` |
| 4 | `memo` 可以传表格行，`table` 可以传 memo 行 | `rows` 只有宽松 `oneOf` | 按 `type` 条件约束 `rows` 形状 | `memo-row-shape` |
| 5 | 缺失图片被静默画成灰色占位块 | `renderImage` / `renderImageCover` 的 `else` 分支 | build 前 `fs.existsSync` 校验；缺图直接失败 | `build: missing image file rejected` |
| 6 | `bullets` / `metrics` / `memo` / `table` / `editorial` 超限被 `.slice()` 静默截断 | `renderBullets` 等 `.slice(0,5)` | 超限直接报错，要求拆页 | `build: memo >5 rows rejected` |
| 7 | `audit_image.py` 跳过 plain `image` 页 | 只匹配 cover image / full / diptych | 加入 `image-content` 分支；plain image 也查 brief/文件 | `audit_image: plain image page is counted` |
| 8 | `audit_portfolio.py` 同目录 spec 互相覆盖 | `{Path(p).parent.name: ...}` | 唯一 label（stem，冲突时加父目录） | `portfolio: same-directory specs keep two labels` |
| 9 | `audit_portfolio.py` 把空/错误 spec 判成 DUPLICATE | `zip` 空序列，`0/0` 相等 | 跳过 error/空序列；加 `same_position_ratio`、`high_overlap` | 同上 |
| 10 | `bin all` 没有跑 image / motion / IP | audit 列表只有 geometry/ai/composition/colour/layout/charts/render | `commandAudit` 接入三项；新增 `images`、`motion`、`ip` 行 | `bin all` 手工验证 |

## 3. P2：已修复的文档与规则漂移

- 页型数量从“18 种”改为 **19 种**；`display` 曾漏计。
- 测试数量从 24/39/46 的历史说法统一到 **56**（v2.2 当前值），历史段落保留当时数字。
- `README` / `SKILL.md` 的 60 秒命令从仓库内 `demo/archive/...` 改为随包的 `examples/all-pages.example.json`。
- `cover-type` / `memo` 的 schema 条件、`imageBrief`、表格 `source`、图表 `unit/source` 写入 `deck-schemas.md`。
- 12 个框架从“6 个有配方”补齐到 **12 个都有页序配方**；`audit_portfolio --strict` 的 50% 重叠规则写回文档。
- 新增 `font-portability.md`：PPTX 不嵌入 Noto CJK，预览机 ≠ 客户机。
- 删除 `package.json` 中 10 条指向 `examples/line-chart-craft.example.json` / `examples/chart-types-proof.example.json` 的死脚本：这两个示例只存在于源码 `demo/archive`，不随包。
- 测试用 `tests/fixtures/examples/` 自包含，不再依赖不随包的 `demo/archive/examples`；源码包与安装包均为 **56/56**。

## 4. 仍然不能靠代码解决的边界

| # | 边界 | 为什么现在不做 | 交付时怎么做 |
|---|---|---|---|
| 1 | 字体嵌入 / 客户机回退 | PptxGenJS 不嵌入字体；Noto CJK 体积与许可需单独处理 | 按 `font-portability.md` 在客户机实测；必要时 PDF 基准 |
| 2 | 图片版权 / 肖像权 | `imageBrief` 是声明，不是授权证明；代码无法判断合同 | 逐张查 `license` / `credit` / 合同；高风险图换图 |
| 3 | 图表覆盖层落点 | 参考线/标注是原生形状，按 16:9 近似 | PowerPoint 实机打开，改图例/轴宽后重验 |
| 4 | framework 语义适配 | `audit_portfolio` 只查页序重复，不查“临床路径是否真的像临床路径” | 用 `layout-frameworks.md` 的配方人工对；3 页样张不能证明 8 页节奏 |
| 5 | 3 页样张的节奏 | 样本只验证封面/单页构图 | 做 8–12 页真实项目，检查 value break、连续 ground、章节呼吸 |
| 6 | 4:3 / 其他画布 | 所有 renderer 的坐标是 16:9 绝对值 | 明确拒绝，不假装支持 |
| 7 | 内容真实性与事实核查 | 脚本不判断“这个数字是否合理” | 每个数字有 `source/sourceUrl/retrieved/sourceType`；人工读源 |
| 8 | 可访问性阅读顺序 | 只保证 title placeholder、alt text、对比度 | 用 PowerPoint 的 Accessibility Checker 再跑一遍 |
| 9 | 原生 entrance 动画 | 上游 API 仍是 experimental | 只用转场；Morph 实机预览 |
| 10 | 19 个页型的复杂度 | 页型越多，模型越容易选错 | 先选 framework，再按配方选页型；不要从页型反推叙事 |

## 5. 还没有的页型（不要假装有）

`matrix`、`annotated-image`、`case-study`、`org-chart`、`funnel`、`roadmap` 目前只是文档概念，**没有独立 renderer**。需要时用现有页型组合：

- 2×2 / 议题树 → `memo` 四行 + `linework` 分支；
- 标注图 → `image` + 外部标注文字，不要假装有原生标注页型；
- 案例片 → `statement` + `image` + `metrics`；
- 组织图 → `linework` 或 `table`，不要硬塞 `timeline`；
- 漏斗 → `chart` 的 bar 变体，不要用梯形装饰；
- 路线图 → `timeline` 只在真实等距时间成立时使用，否则 `memo`。

## 6. 复现命令

```bash
cd ppt-aesthetic
python3 tests/run_tests.py
node bin/pptx-aesthetic.js all examples/all-pages.example.json out/deck.pptx out/preview
python3 scripts/audit_portfolio.py \
  path/a.json path/b.json path/c.json --json portfolio.json --strict
python3 scripts/audit_ip.py --json ip.json --md ip.md
```

## 7. 审计结论

v2.1 的核心价值——12 个框架、`cover-type`、`memo`、portfolio 检查——是成立的；问题主要不在“审美方向”，而在**输入契约太松、失败太安静、文档与实现漂移**。v2.2 把这些失败模式前移到 validate/build 阶段，并把一键审计补齐到 image / motion / IP。

仍然不要把 100 分当成“好看”或“可交付”：它只说明已知的自动检查没有发现失败模式。字体、版权、事实、客户机渲染和叙事节奏，仍要人看。
