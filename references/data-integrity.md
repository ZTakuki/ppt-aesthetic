# 数据完整性 — 每一个数字都要能被查回来

> 适用范围：所有图表页、数据卡、带数字的标题与结论句。
> 一句话规则：**没有来源的数字，不许出现在交付物里。**

## 1. 为什么这条规则是硬的

图表是 deck 里最容易被当成"事实"的部分。一个编造的 `+25 pt`、一个"内部盲测 n=64"，
在提案现场不会被当场拆穿，但会在尽调、复投、法务审阅时变成 **虚假陈述**——
它同时是审美问题和法律问题。本 skill 的审计器因此把"虚构/示例/示意"判为 high。

## 2. 允许的四种来源

| sourceType | 含义 | 必须具备 | 典型来源 |
|---|---|---|---|
| `open-data` | 开放数据 | `sourceUrl` + `retrieved` + `license` | World Bank、Eurostat、Our World in Data |
| `official-statistics` | 官方统计 | 同上 | 国家统计局、央行、海关 |
| `academic` | 论文/研究机构 | 同上（注明方法与样本） | 期刊、NN/g 一类研究机构 |
| `public-domain` | 公共领域 | 同上 | NASA、政府公开数据 |
| `self-measured` | 自己测的 | `retrieved` + 复现命令 | 本包审计分数、A/B 实测 |
| `client-provided` | 客户给的数据 | `retrieved` + 客户口径 | 客户后台、CRM 导出 |

`self-measured` 也要写清"怎么测的"：命令、样本量、日期。否则和编造没有区别。

## 3. 必填字段（构建与审计都会检查）

```json
"chart": {
  "source": "World Bank / ITU，IT.NET.USER.ZS（CC BY 4.0）",
  "sourceUrl": "https://api.worldbank.org/v2/country/WLD/indicator/IT.NET.USER.ZS",
  "retrieved": "2026-12-04",
  "sourceType": "open-data",
  "license": "CC BY 4.0；署名 World Bank / ITU"
}
```

审计代码：

| 代码 | 级别 | 触发条件 |
|---|---|---|
| `CHART_FICTIONAL_DATA` | high | 来源/标题/结论出现"虚构、示例数据、示意、模拟、待补、TBD" |
| `CHART_SOURCE_URL_MISSING` | medium | 没有 `sourceUrl`，`source` 里也没有 URL |
| `CHART_RETRIEVED_MISSING` | low | `retrieved` 不是 `YYYY-MM-DD` |
| `CHART_SOURCE_TYPE_INVALID` | medium | `sourceType` 不在允许集合内 |
| `CHART_LICENSE_MISSING` | medium | 用了第三方数据却没写许可（CC BY 4.0 等） |
| `CLAIM_NUMBER_UNSUPPORTED` | low | 标题/结论里的数字在数据里找不到（常见于"翻倍""+25 pt"） |

## 4. 换算与派生数据

允许从公开数据换算，但必须写明公式与口径：

```json
"source": "NN/g《How Little Do Users Read?》2008；按原文曲线 y=2.48x^-0.34 换算"
```

四舍五入、抽样年份、剔除异常值，都要在 `source` 或 `notes` 里说清。
不要用"约""左右"掩盖一个来源不明的精确数。

## 5. 不要把演示数据当客户结论

- 模板里的示例数字只能用于**演示版式**，交付前必须替换成客户的真实数据；
- 客户没给数据时：删掉图表页，或改成定性表述（"多数""集中在首屏"），不要自己补数；
- 引用第三方研究时，注意研究语境（网页 ≠ 幻灯片），不要跨语境做因果承诺。

## 6. 示例：本包两份 demo 的真实来源

| Deck | 图表 | 数据 | 许可 |
|---|---|---|---|
| `acid-editorial` | 字数与可读比例 | Nielsen Norman Group, *How Little Do Users Read?* (2008)，按原文曲线换算，取 111/300/593/900 字 | 引用公开研究结论与公式 |
| `swiss-red` | 2005–2023 全球互联网使用率 | World Bank / ITU `IT.NET.USER.ZS`，取 5 个年份 | CC BY 4.0 |

两页的 `sourceUrl`、`retrieved`、`sourceType` 都写在 spec 里，可逐条复查。
