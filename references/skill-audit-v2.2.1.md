# ppt-aesthetic v2.2.1 真实 deck 回归

> 回归对象：8 页 `investment-memo` 实测 deck（贵州茅台 2025 年报现金流备忘录）。
> 回归日期：2026-12-04。
> 目的：不是再检查一遍规范，而是用真实多页项目证明 v2.2.0 的生成与审计链能在 8 页上闭合；暴露的通用缺陷修在 skill 层，不改单份 spec 绕过。
> 结论：**6 个通用问题已修，64/64 回归通过；8 页 deck 的 geometry / ai-flavor / composition / colour / layout / charts / render / ip 全部 PASS。**

## 1. 为什么用这份 deck

| 维度 | 选择 |
|---|---|
| 框架 | `investment-memo`（v2.1 新增，不是通用 `data-story`） |
| 页数 | 8 页（覆盖封面、图表、memo、table、暗页、折线、memo、收尾） |
| 数据 | 2025 年年度报告公开披露；归母净利润口径 |
| 设计 | `quiet-luxe` / `restrained` / `finance` / `neutral` |
| 原生性 | 文本、表格、图表、线条均为 PPTX 原生对象；图表可编辑 |
| 页面序列 | `cover-type > chart > memo > table > poster > chart > memo > closing` |

这份 deck 不是“三页样张放大”。它同时压到了四类高风险：小字号标签、5 行 editorial table、memo 结构横规、8 页节奏与 portfolio 重叠。

## 2. 发现与修复

### 2.1 memo 9.5pt 标签对比度不足

- **证据**：`quiet-luxe` 的 accent `#9E7B56` 对 `#F0EEE9` 只有 **3.34:1**；`renderMemo` 直接用它做 9.5pt 标签。首次构建 geometry 仅 **16**，8 条 high contrast。
- **根因**：大字号可用的铜金 accent 被无条件用于小字号；不是构图问题。
- **修复**：`build_deck.js` 新增 `pickInk()`，按 `accent → borderStrong → textMuted → text` 选择第一个 ≥4.5:1 的墨色。不是简单“失败就变黑”，可读的 accent 仍保留。
- **回归**：`quiet-luxe` 标签为 `#7B6145`（4.98:1）；`market-pop` 的 accent 3.05、borderStrong 3.24 都不合格，继续回退到 `#717486`（4.54:1）。测试：`memo: quiet-luxe ...`、`memo: failing accent ...`。

### 2.2 5 行 editorial table 的 takeaway 压进最后一行

- **证据**：固定 `rowH=0.72`，5 行表底到 6.12in；takeaway 仍固定在 5.75in，视觉上压住“存货”行。
- **根因**：行高没有把 `source` / `takeaway` 当成版面约束。
- **修复**：`renderTable` 按 `tableBottomLimit - top - takeawayReserve` 反算最大 `rowH`，再夹在 0.42–0.72in。
- **回归**：5 行表 + takeaway + source 的 takeaway 顶部比表底低 ≥0.15in。测试：`table: 5-row editorial takeaway sits below table`。
- **边界**：这是几何修复，不替代人眼看渲染图；6 行表仍建议拆页。

### 2.3 `TITLE_UNDERLINE` 误判 memo 结构横规

- **证据**：memo 标题下 2pt 横规被 medium 告警；规则本身说 ≥2pt 是合法分隔。
- **根因**：只看 bounding box 高度，无法区分 0.75pt 装饰线与 2pt 结构线。
- **修复**：`audit_style.py` 读取 `shape.line.width`；只有 **≥1.8pt 且 ≥82% 版心宽** 的线才豁免。
- **回归**：2pt 全宽 memo 横规不报；同一位置改成 0.75pt 后准确报 `TITLE_UNDERLINE`。测试：`audit_style: 2pt wide memo rule ...`、`audit_style: 0.75pt title underline ...`。
- **注意**：短而粗的 2pt 下划线仍会报；不是“粗线一律放行”。

### 2.4 ragged table 静默吞列

- **证据**：4 个 headers、3 个单元格的表格在旧链里能过 schema；最后一列显示空白，看起来像“没有数据”。
- **修复**：`build_deck.js` 要求 `rows[j].length === headers.length`；`validate_spec.py` 增加跨字段语义检查，validate 阶段就拒绝。
- **测试**：`schema: ragged table rejected before build`、`build: ragged table rejected instead of blank cells`。
- **为什么不用 JSON Schema 硬做**：行长度依赖 headers 长度，Draft 2020-12 的跨字段约束表达差；放在语义校验层更可读、错误信息更具体。

### 2.5 图片审计路径与 builder 不一致

- **证据**：builder 解析 `specDir → skillRoot → cwd`；`audit_image.py` 只解析 `specDir → root/cwd`。spec 在 skill 外、图片相对 skill root 时，deck 能 build，image audit 却可能报缺图。
- **修复**：`audit_image.py` 增加 skill root 候选，顺序与 builder 对齐。
- **测试**：从临时 cwd 调用 `tests/fixtures/examples/image-led.example.json`，仍识别 4 张图且 PASS。

### 2.7 附带优化：memo 标题回到内容页基线

- **现象**：memo 的 kicker 在左上、标题在 0.88in；其他内容页标题在 0.55in。8 页 deck 的 geometry 因此有 1 条 0.18in `TITLE_DRIFT` medium。
- **修复**：kicker 移到结构横规右上（小字、右对齐），标题回到 0.55in；横规仍在其下。
- **结果**：`TITLE_DRIFT` 消失，geometry 100；页面视觉更干净，来源标签仍靠近结论。

### 2.6 `bin all` 汇总 FAIL 但退出码仍为 0

- **证据**：汇总表是给人看的；CI 读不到“失败”。
- **修复**：`commandAudit()` 返回 FAIL 数；`commandAll()` 在有 FAIL 时设置退出码 **4**。`audit` 子命令保持只输出报告，不改变既有工作流。
- **边界**：`bin all` 的 PASS 仍不等于“审美通过”；它只说明已知自动检查没有 FAIL。

## 3. 验证

### 3.1 回归测试

```bash
cd ppt-aesthetic
python3 tests/run_tests.py
# 64/64 passed
```

新增 8 项：quiet-luxe / market-pop 标签回退、5 行表几何、ragged table 双拒绝、2pt/0.75pt 横规区分、跨 cwd 图片解析。

### 3.2 全管线

```bash
node bin/pptx-aesthetic.js all examples/all-pages.example.json out/deck.pptx out/preview
```

实测 5 页示例全部 PASS；`charts` 行只在 spec 含 chart 时出现，`images` 行只在含图片页时出现。

### 3.3 8 页真实 deck

```bash
node bin/pptx-aesthetic.js all \
  deck-samples/v4-moutai-cash/specs/moutai-2025-cash.json \
  deck-samples/v4-moutai-cash/deliverables/moutai-2025-cash.pptx \
  deck-samples/v4-moutai-cash/preview
```

| 审计 | 结果 |
|---|---:|
| geometry | 100 PASS（memo 标题与普通内容页同基线） |
| ai-flavor | 0 PASS |
| composition | 100 PASS |
| colour | 95 PASS |
| layout | 100 PASS |
| charts | 100 PASS |
| render | 100 PASS |
| ip | 100 PASS |

`audit_portfolio` 与 v3 金融样张同位置 **1/3 = 33%**，与 v2 金融/医疗/食品 **0/3**；`--strict` 退出 0。

## 4. 仍未自动解决的边界

1. **字体嵌入**：PPTX 不嵌入 Noto CJK；客户机回退按 `font-portability.md` 实机验收。
2. **图片版权 / 肖像权**：`imageBrief` 是声明，不是授权合同。
3. **图表覆盖层**：参考线/标注是原生形状，需在 PowerPoint 实机改图例/轴宽后复验。
4. **framework 语义**：`audit_portfolio` 只查页序重复，不查“这份临床路径是否真的像临床路径”。
5. **事实核查**：脚本不判断数字是否合理；每个数字仍需 `source/sourceUrl/retrieved/sourceType` 和人工读源。
7. **4:3 / 其他画布**：仍明确拒绝，不假装支持。
8. **原生 entrance 动画**：仍只写转场；Morph 需实机预览。

## 5. 结论

v2.2.1 修复的是“真实项目里会静默出错、或只能靠人眼看出来”的通用层：

- 小字号不再继承大字号才可用的 accent；
- 表格行高不再与 takeaway 争空间；
- 结构线与装饰线按线宽和版心宽区分；
- ragged table 在 validate/build 双层被拒绝；
- 图片审计与 builder 用同一套路径；
- `bin all` 的失败能被 CI 捕获。

这仍然不是“审美自动通过”。100 分只说明已知失败模式没有被检测到；字体、版权、事实、客户机渲染和叙事节奏，仍要人看。
