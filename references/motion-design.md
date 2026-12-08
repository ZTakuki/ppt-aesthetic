# 动效设计：让动画成为注意力箭头，而不是背景音乐

> v1.3 新增。这个文件定义 motion storyboard、时长、转场、Morph 规则、失败模式和验收边界。
>
> 核心判断：**先设计 still，再加 motion。动画只在解释顺序、变化、焦点、关系时使用；其余时候，静止更有力量。**

---

## 1. 先决定“为什么要动”

每个 build 必须能回答下面之一：

| 目的 | 可以动 | 例子 |
|---|---|---|
| **顺序** | 让观众按演讲顺序读 | 先标题，后三条证据；先问题，后答案 |
| **变化** | 展示前后差异 | 旧方法淡出，新方法淡入；数字从 12% 到 24% |
| **焦点** | 把注意力移到唯一重点 | 其他元素静止，只让主数字出现 |
| **关系** | 说明空间/因果/路径 | 路线从 A 点走到 B 点；Morph 展示同一对象变形 |
| **节奏** | 给段落换气 | 章节页只做一次 fade；大 reveal 后 hold |

不能回答的，删掉。**“让页面不那么空”“看起来高级”“客户喜欢动画”不是理由。**

---

## 2. 六种 motion 动词

### 2.1 Reveal（出现）

- 用法：标题、主数字、关键结论第一次出现。
- 效果：`fade` / `appear` / `wipe`；优先 `fade`。
- 时长：300–500ms；大标题 400–600ms。
- 不要：spin / bounce / flip / fly-in / wheel / random。

### 2.2 Build（逐步构建）

- 用法：一个论点分 2–4 步展开；图表先整体，再标一个重点。
- 节奏：同组 stagger 200–300ms；不同组之间 400–600ms。
- 上限：每页 ≤4 个 build；数据页 ≤2 个；封面 ≤2 个。
- 不要：每个 bullet 都飞入；数字逐位跳动；连续 3 页同一 entrance。

### 2.3 Morph（变形）

- 用法：同一个对象从 A 状态变到 B 状态；放大细节；物体组装/拆解；地图推进。
- 前提：**对象身份相同**。复制 slide，不要重建对象；用 Selection Pane 的 `!!Name` 强制 1:1 映射。
- 时长：300–800ms；复杂变形 600–800ms。
- 不要：把 Morph 当转场装饰；Morph + entrance 动画同页可能触发 PowerPoint Repair；LibreOffice 预览不等于 PowerPoint 播放。
- 必须：在目标 PowerPoint 版本实机播放，检查文字重排、轻微 glitch、对象丢失。

### 2.4 Focus（聚焦）

- 用法：其他元素降透明度/变暗，只留一个重点。
- 效果：强调（emphasis）或叠一层半透明遮罩；不要用脉冲闪烁。
- 时长：300–500ms；强调只做一次。
- 不要：红色闪烁、抖动、无限循环。

### 2.5 Travel（移动）

- 用法：路线、流程、空间关系；从 A 到 B 的路径本身有信息。
- 距离：约画布 4–8%；超过 10% 会像飞入。
- 时长：500–800ms；缓动 ease-in-out。
- 不要：用 travel 代替版式；如果路径不是信息，删掉。

### 2.6 Hold（静止）

- 用法：大 reveal 后让观众读完；复杂图讲完后停 1.5–2.5s。
- 规则：有 build 的页必须写 `hold`；默认 1500–2500ms。
- 不要：刚 reveal 完就切页；观众会来不及看。

---

## 3. 时长与节奏

| 动作 | 时长 | 备注 |
|---|---|---|
| build / reveal | 300–500ms | 大图/大标题 400–600ms |
| graphic reveal | 400–600ms | 图表、路线、产品 |
| transition | 500–700ms | 统一；不要每页换速度 |
| Morph | 300–800ms | 复杂变形 600–800ms |
| stagger（同组） | 200–300ms | 超过 500ms 会拖 |
| 组间停顿 | 400–600ms | 让观众换气 |
| hold（大 reveal 后） | 1500–2500ms | 复杂页 2500–3000ms |

**单页 build 总时长 ≤3.5s。** 超过就不是“节奏”，是“等”。

---

## 4. 转场：一个 deck 1–2 种

- 默认：`fade` 500–700ms。
- 需要硬切：`cut`。
- 章节/空间推进：`push` / `wipe` / `cover`，但全 deck ≤2 种。
- 不要：随机、棋盘、菱形、漩涡、新闻快闪、轮盘。
- 转场不是内容；如果观众注意到转场，说明它太强。

### Morph 的四个检查

1. 两张 slide 是复制关系，不是重建。
2. 对象在 Selection Pane 里有稳定名字；必要时用 `!!` 前缀强制匹配。
3. 没有同页 entrance 动画；Morph + entrance 可能触发 Repair。
4. 在目标 PowerPoint 版本实机播放；LibreOffice 只能验证文件能打开。

---

## 5. Storyboard schema

`motion` 放在 deck spec 顶层。它是**设计文档**，不是原生动画代码。

```json
{
  "motion": {
    "principle": "只在解释顺序、变化、焦点时使用动效；封面不表演。",
    "transition": { "type": "fade", "duration": 600 },
    "slides": [
      {
        "page": 2,
        "transition": "fade",
        "duration": 500,
        "builds": [
          { "order": 1, "element": "左侧标题", "effect": "fade", "duration": 350, "delay": 0 },
          { "order": 2, "element": "右侧五段索引", "effect": "fade", "duration": 350, "delay": 150 }
        ],
        "hold": 1500
      }
    ]
  }
}
```

### 字段

| 字段 | 必填 | 说明 |
|---|---|---|
| `principle` | 是 | 一句可执行的动效原则；不能写“高级/流畅” |
| `transition.type` | 是 | `fade` / `cut` / `wipe` / `push` / `cover` / `morph` / `none` |
| `transition.duration` | 是 | 300–800ms |
| `slides[].page` | 是 | 1-based，与 slides 顺序一致 |
| `slides[].builds` | 否 | 最多 4 条；每条 order/element/effect/duration/delay |
| `slides[].hold` | 有 build 时必填 | 1000–4000ms |
| `morphObjects` | Morph 时建议 | 哪些对象配对；没有就写 note |

---

## 6. 按页型的 build 配方

### 封面

- 默认 0 build；图先出现，标题直接在场。
- 需要时最多 2 个：图 → 标题；或 kicker → 标题。
- 不要：标题逐字、logo 旋转、背景粒子。

### 目录 / contents

- 2 个 build：左标题 → 右侧索引；或整体 → 当前章节高亮。
- 不要：5 行逐行飞入；观众会数数。

### 问题 / statement

- 0–1 个 build：标题先出现，正文后出现。
- 正文晚 300–500ms，让标题先成立。
- 不要：正文逐句出现；这是演讲，不是字幕。

### 数据 / metrics

- 2 个 build：整体 → 主数字；或主数字 → 右侧对比。
- 不要：每个数字滚动；图表每根柱子飞入。
- 数字是证据，不是老虎机。

### 图表

- 先整体图表，再一个重点标注；最多 2 个 build。
- 不要：逐条折线、逐个饼图扇区。
- 如果图表本身需要 5 步解释，拆页。

### 图片页

- 1–2 个 build：图 → 标题/来源；双联图左 → 右。
- 不要：Ken Burns 缓慢缩放；PPT 里容易糊，且分散注意力。
- 图片页的 hold 要够：2000–2500ms，让观众看图。

### 章节 / 转场

- 1 个 build：章节号/标题 fade；或只做 transition，不 build。
- 不要：大箭头飞入、数字滚动、背景视频。

### 收尾

- 0–1 个 build：标题 → 下一步；不要“谢谢”动画。
- 最后留 2s 静止，让 CTA 被读完。

---

## 7. 七个失败模式

1. **每页都在动。** 观众会疲劳；至少 30% 页面静止。
2. **所有元素同一 entrance。** 连续 3 页同一效果，像模板。
3. **动画比内容慢。** 单页 build >3.5s，观众开始等。
4. **用动画遮住空内容。** 页面没有观点，飞入也没用。
5. **Morph 对象不匹配。** 文字重排、对象丢失、Repair 弹窗。
6. **转场太多。** 一个 deck 3 种以上转场，注意力被打断。
7. **只在编辑器里看。** 投影/客户机器上，暗部、字体、动画都可能不同。

---

## 8. 12 条自检

1. 每个 build 都能说出“解释顺序/变化/焦点/关系”中的哪一个吗？
2. 去掉所有动画，deck 还成立吗？如果不成立，先修静态。
3. 有 build 的页，是否都写了 hold？
4. 单页 build 总时长是否 ≤3.5s？
5. 是否至少 30% 页面完全静止？
6. 是否只用 1–2 种转场？
7. 是否避免 spin/bounce/flip/fly/wheel/random/zoom？
8. 数据页是否 ≤2 个 build？
9. 封面是否 ≤2 个 build？
10. Morph 是否写了对象配对，并在目标 PowerPoint 实机看过？
11. 导出 PDF 后，没有动画还能读吗？
12. 在客户实际投影/屏幕上，文字和动画都清楚吗？

---

## 9. 原生实现：哪些能承诺，哪些不能

### 能承诺：原生转场

`scripts/add_transitions.py` 使用 `power-pptx`（MIT）写入原生转场：

```bash
python3 -m pip install -r requirements-motion.txt
python3 scripts/add_transitions.py demo/image-led.pptx \
  demo/archive/examples/image-led.example.json --out demo/image-led-motion.pptx
```

它只写 `fade` / `cut` / `wipe` / `push` / `cover` / `morph` / `none`，并读回验证。转场在 PowerPoint 中可播放；Morph 需目标版本实机预览。

### 不能承诺：原生 entrance builds

`power-pptx` 的 entrance animation API 目前在上游文档里明确标注 **experimental**：动画 shape 可能在 PowerPoint 里先以 10–15% 透明度停留数秒，再突然出现；Morph + entrance 还可能触发 Repair。v1.3 不拿它做交付承诺。

因此：

- `motion` 是 **storyboard**，由演讲者/设计师在 PowerPoint 里手动实现，或由后续验证过的后端实现。
- `scripts/audit_motion.py` 审计 storyboard，不声称写入了动画。
- JS fork（`@ejsink` / `@jsamuel1` / `@bapunhansdah`）只作为候选，不替换主依赖；API 未在本项目实测。
- `PPTist`（AGPL）只读思路，不复制代码。

### 交付边界

- LibreOffice 预览 ≠ PowerPoint 播放；Morph 尤其如此。
- 导出 PDF 验证“无动画也能读”。
- 最终在客户实际使用的 PowerPoint 版本、投影/屏幕上预览。
- 如果客户要求“打开就自动播放”，用 `advance_after` 或导出视频；不要在 PPTX 里塞不可控的自动动画。

---

## 10. 无障碍与降低动态

- 不要用闪烁/快速缩放；可能触发光敏不适。
- 动画不是唯一的信息载体；文字/静态图必须能独立表达。
- 为“减少动态”提供静态版本：PDF 或 `motion.transition.type = "none"` 的副本。
- 自动播放 deck 要给足 hold；不要 2s 一页。
- 字幕/翻译版：先确保文字不依赖动画出现顺序。

---

## 11. 来源与许可证

- Microsoft Morph 官方：对象身份、复制 slide、`!!Name`、Effect Options。
- BrightCarbon《Visual Storytelling With Animation》：动画服务叙事，不是效果展示。
- Presentation Guild / Orlagh Finegan：3D + Morph 三页，实机预览与 glitch 提醒。
- Presented / Magnolia：divider fly-in + fade，品牌母题重复。
- Liégeois / The Special Event Company：fully animated capabilities deck，动画服务“能量与专业感”。
- `power-pptx`（MIT）：transitions API；entrance API 仍 experimental。
- `@ejsink/pptxgenjs`（MIT）：只加 slide transitions；`@jsamuel1/pptxgenjs`（MIT）声称 transitions + entrance；`@bapunhansdah/pptxgenjs` 声称 full animation；均未在本项目实测，不作承诺。
- `PPTist`（AGPL-3.0）：只读思路，不复制代码。

**只学方法与节奏；不复制第三方代码、模板、动画预设或文案。**
