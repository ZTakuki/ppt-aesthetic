# demo/ — 参考成片，不随安装包分发

这里放“这套规则长什么样”的证据。**这些文件不进 zip**：图片的授权链、成片里的客户假设、
数据的口径都属于具体项目，跟着 skill 一起发等于把别人的资产当模板卖。

## 有什么

| 路径 | 内容 | 能不能直接商用 |
|---|---|---|
| `acid-editorial.pptx` / `acid-preview/` | 表现型 6 页：荧光底、Archivo Black、双色印图页 | 版式可用；图页纹理为程序生成，可复用；**不要**把画面当真实案例 |
| `swiss-red.pptx` / `swiss-preview/` | 克制型 5 页：纸白、红块、单条趋势线 | 同上 |
| `archive/examples/` | v1.2–v1.8 的实验性 spec（含旧虚构数据） | **只作考古参考**，数据不可用 |
| `*.md` | 历史审计报告与验证记录 | 文档可引用，需注明来源 |

## 两份成片的数据来源

- **acid** 第 5 页：Nielsen Norman Group,《How Little Do Users Read?》(2008)。
  111/593 字两个锚点来自原文，300/900 字按原文拟合曲线 `y = 2.48x^-0.34` 换算，四舍五入。
  这是**网页**语境的眼动数据，不是幻灯片实验；页面写明“网页眼动数据，幻灯片只会更苛刻”，不做因果承诺。
- **swiss** 第 4 页：World Bank / ITU, `IT.NET.USER.ZS`，取 2005/2010/2015/2020/2023 五个年份，
  许可 CC BY 4.0。接口：`https://api.worldbank.org/v2/country/WLD/indicator/IT.NET.USER.ZS`。

## 素材条款

- 两份成片**不含**真人肖像、第三方照片或品牌 logo。
- 图片页纹理由 `scripts/make_texture.py` 程序生成（固定种子），无第三方权利。
- 早期版本的 `night-run-*.jpg`（AI 概念图）与 `nasa-south-america-night.jpg`（NASA 公共领域）
  只存在于历史 demo，不在当前包内；如要复用，AI 图按所用模型的商用条款处理，NASA 图保留
  credit 且不得暗示背书。

## 重新生成

```bash
node scripts/build_deck.js examples/acid-editorial.example.json demo/acid-editorial.pptx
python3 scripts/render_preview.py demo/acid-editorial.pptx demo/acid-preview --width 1600
node bin/pptx-aesthetic.js audit demo/acid-editorial.pptx examples/acid-editorial.example.json demo/acid-preview

node scripts/build_deck.js examples/swiss-red.example.json demo/swiss-red.pptx
python3 scripts/render_preview.py demo/swiss-red.pptx demo/swiss-preview --width 1600
node bin/pptx-aesthetic.js audit demo/swiss-red.pptx examples/swiss-red.example.json demo/swiss-preview
```
