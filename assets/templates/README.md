# 原创模板说明

这个目录**不放第三方模板**。原因很简单：多数“免费 PPT 模板”的许可只允许个人使用，不允许再分发或商用；把它们打包进一个商业 skill 是高风险动作。

## 怎么加自己的模板

1. 用 `examples/deck-spec.example.json` 作为起点，写一个自己的 deck spec。
2. 用 `palettes/*.json` 或 `generate_palette.py` 生成品牌色板。
3. 运行 `node scripts/build_deck.js` 生成 PPTX。
4. 渲染、审计、人工调整后，把 PPTX 和 spec 一起放进本目录。
5. 在 `THIRD_PARTY_NOTICES.md` 里写清：模板为你原创；字体/图片/图标各自的许可。

## 原创性检查

- [ ] 没有复制 SlidesCarnival/Slidesgo/SlidesMania 的版式细节。
- [ ] 没有使用品牌 logo、吉祥物、官方海报。
- [ ] 图片来自 Unsplash/Pexels/Pixabay/CC0，或为你自己拍摄/生成。
- [ ] 图标来自 Lucide/Tabler/Phosphor 等可商用库，并保留许可文本。
- [ ] 字体为 OFL/Apache 等可商用字体，且没有单独打包字体文件。
- [ ] 模板里没有“来源不明”的图表/截图。

## 建议的模板元数据

在每个模板旁放一个 `.meta.json`：

```json
{
  "name": "editorial-ink-16x9",
  "author": "your name",
  "license": "CC BY 4.0",
  "palette": "palettes/editorial-ink.json",
  "fonts": ["Noto Sans CJK SC"],
  "assets": [],
  "source": "original"
}
```
