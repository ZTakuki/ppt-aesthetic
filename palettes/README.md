# 色板说明

这 12 套品牌/行业色板均为原创，MIT 许可；另有 8 套风格色板（acid、riso、swiss 等）用于高辨识度提案。色板由 `generate_palette.py` / `make_palette.py` 生成或手工校准；`archive-warm.json` 是暖纸 + 牛血 + 鼠尾草 + 旧金四角色色板，颜色关系来自获奖 deck 的面积蒸馏，不是复制某个品牌。

| 色板 | 品牌色 | 气质 | 适合 |
|---|---|---|---|
| `editorial-ink.json` | `#A63A2B` | 暖纸、砖红、编辑感 | 文化、咨询、年度复盘 |
| `deep-teal.json` | `#0F766E` | 深青、冷静、专业 | 科技、医疗、B2B |
| `midnight-amber.json` | `#B45309` | 琥珀、温暖、厚重 | 品牌故事、消费、食品 |
| `forest-sand.json` | `#2F5D50` | 森林绿、克制、学术 | 学术、可持续、研究 |
| `night-pace.json` | `#FF4D1F` | 沥青、反光、安全橙 | 广告提案、运动、夜间活动 |
| `archive-warm.json` | `#7A2E2A` | 暖纸、牛血、鼠尾草、旧金 | 文化、空间、研究、编辑式提案 |
| `signal-cobalt.json` | `#1F4E8C` | 石墨灰、钴蓝、琥珀信号 | 数据简报、产品评审、技术汇报（暖纸风格的反方向） |
| `clinic-mint.json` | `#0F766E` | 临床白、深青、珊瑚警示 | 医疗、健康、制药、护理 |
| `campus-ink.json` | `#8C2F39` | 暖纸、牛血、粉笔蓝 | 教育、研究、学术、校园 |
| `steel-amber.json` | `#C2410C` | 钢灰纸、安全橙、蓝图蓝 | 制造、能源、基建、工业 |
| `atelier-rose.json` | `#B76E79` | 暖白、灰玫瑰、灰褐 | 美妆、时装、生活方式 |
| `market-pop.json` | `#FCA311` | 米白、海军蓝、琥珀、红 | 零售、电商、食品品牌 |

## 结构

- 生成型色板（`make_palette.py`）：`light` / `dark` 各 12 级色阶，`roles` 语义角色（bg / surface / border / text / accent / onAccent…），`contrast` 记录关键 WCAG 组合；部分带 `neutral` 近中性阶。
- 手工色板：`archive-warm` 与 `signal-cobalt` 是四角色手工结构，不含完整 12 级或 contrast 字段；它们的对比度在 `style-atlas.md` / 各自的说明中单独记录。
- `night-pace` 是按“夜跑材料”建立的冷暖双系统：沥青黑 + 反光银 + 安全橙。

## v2.0 行业起点色板

`clinic-mint` / `campus-ink` / `steel-amber` / `atelier-rose` / `market-pop` 是 v2.0 新增的“起点”，不是行业制服：它们只固定角色关系（ground / ink / material / signal），实际用色仍应优先取自品牌、产品、空间或地方材料。题材路由见 `references/subject-style-routing.md`。

## 用法

- 内容页用 `roles.light`；封面/章节/引语/结尾用 `roles.dark`，形成“深—浅—深”的节奏。
- 不要把所有色阶都用上；一页通常只用 3–5 个角色。
- 正文用 `text`（12 级），弱化用 `textMuted`（11 级），强调用 `accent`（9 级）。
- 需要新品牌色时：

```bash
python3 scripts/generate_palette.py --brand "#你的品牌色" --name my-brand --out palettes/my-brand.json
```

检查输出的 `contrast`：正文 ≥4.5:1，大字 ≥3:1。不达标就换品牌色或调整色板。
