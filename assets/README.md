# 根目录 assets/ — 可复现的程序生成图

这里只放**能说清来源**的图片，且全部由本包脚本生成，无第三方权利。

| 文件 | 用途 | 来源 | 使用边界 |
|---|---|---|---|
| `paper-tooth.jpg` | `tests/run_tests.py` 的双色处理测试 | `scripts/make_texture.py paper`（种子 11） | 可随包分发 |
| `demo-texture.jpg` | `examples/acid-editorial` 整版图片页 | `scripts/make_texture.py concrete`（同脚本，1254×1881） | 可随包分发；演示 duotone 用 |

`assets/templates/` 是色板的 16:9 版式参考（JSON + README），不含图片。

## 不再随包分发的图（`_unverified/`）

`concrete-spiral.jpg`（旧 acid demo 图页）与 `flash-portrait.jpg`（可识别人像）加入项目时
没有留下生成记录或下载链接，按“来源不明即不可商用”处理：移入 `_unverified/`、打包排除、
示例不再引用。确认来源与授权后再移回并补 `imageBrief`。

## 需要新纹理时

```bash
python3 scripts/make_texture.py paper    assets/paper-tooth.jpg
python3 scripts/make_texture.py concrete assets/demo-texture.jpg
```

固定种子，结果可复现、无第三方权利。
