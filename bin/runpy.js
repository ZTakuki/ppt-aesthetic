#!/usr/bin/env node
/**
 * Cross-platform launcher for the python helpers used by `npm run`.
 * Windows ships `python`, not `python3`; `PYTHON=` still wins.
 */
const { spawnSync } = require("child_process");

const PY = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
const args = process.argv.slice(2);
const result = spawnSync(PY, args, { stdio: "inherit" });

if (result.error) {
  const missing = result.error.code === "ENOENT";
  console.error(missing
    ? `找不到命令 \`${PY}\`。Python 请装 3.9+ 并用 PYTHON 环境变量指定解释器（例如 PYTHON=python）。`
    : `${PY} 启动失败：${result.error.message}`);
  process.exit(127);
}
process.exit(result.status == null ? 1 : result.status);
