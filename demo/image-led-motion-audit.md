# 动效审计报告

- 文件：`examples/image-led.example.json`
- 模式：storyboard
- 页数：8；有 build 的页：4
- **动效健康分：100 / 100**（storyboard 启发式）
- 判定：PASS
- 发现：0 条（critical 0 / high 0 / medium 0 / low 0）

## 发现

- 未检出 storyboard 层问题。仍需在目标 PowerPoint 实机播放。

## 方法

- 只允许 fade / appear / wipe；spin、bounce、flip、fly、wheel、random、zoom 视为装饰性动效。
- 每页最多 4 个 build；数据页最多 2 个；封面最多 2 个。
- 单页 build 总时长 ≤3.5s；build 0.2–0.8s；stagger 0–0.5s；大 reveal 后 hold 1–4s。
- 至少 30% 页面静止；一个 deck 1–2 种转场；Morph 必须写对象配对并实机预览。

## 边界

- 这是 storyboard 审计，不是 PowerPoint 播放测试。
- `scripts/add_transitions.py` 只写转场，不写 entrance；上游 power-pptx 的 entrance API 仍是 experimental，v1.3 不拿它做交付承诺。
- 动画最终要在客户实际使用的 PowerPoint 版本、投影/屏幕上预览。
