# 图片素材审计报告

- 文件：`examples/image-led.example.json`
- 图片：4 张
- **图片健康分：100 / 100**（预检，不是审美判决）
- 判定：PASS
- 发现：0 条（critical 0 / high 0 / medium 0 / low 0）

## 覆盖内容

- imageBrief：主体、用途、来源类型、授权、credit、alt。
- 图片文件：分辨率、比例、体积、颜色模式。
- 文字压图：按声明 scrim 计算对比度，并检查局部亮度波动。
- 复用：同一张图是否被当成不同证据重复使用。

## 发现

- 未检出图片层问题。仍需人工确认图片内容是否真实、是否适合客户。

## 图片清单

- Slide 01 · cover-split · 1600×900px · 1.778:1 · `demo/assets/night-run-cover.jpg`
- Slide 04 · image-full · 1600×900px · 1.778:1 · `demo/assets/night-run-crosswalk.jpg`
  - title: 15.68:1（目标 3.0:1，标准差 0.111）
  - caption: 15.96:1（目标 4.5:1，标准差 0.129）
- Slide 07 · diptych-1 · 1600×900px · 1.778:1 · `demo/assets/night-run-route.jpg`
- Slide 07 · diptych-2 · 1600×900px · 1.778:1 · `demo/assets/night-run-shoes.jpg`

## 说明

- 这个脚本只看 spec 和图片文件，不替代 PowerPoint 实机预览。
- 概念图只能做概念/氛围，不能当真实人物、门店、活动或结果证据；客户素材仍需合同/授权。
- 对比度按平均亮度估算；文字压在明暗交界处时，必须再看渲染图。
