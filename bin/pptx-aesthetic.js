#!/usr/bin/env node
/**
 * One entry point for the whole pipeline.
 *
 *   pptx-aesthetic validate <spec.json>
 *   pptx-aesthetic build <spec.json> <out.pptx>
 *   pptx-aesthetic render <out.pptx> <preview-dir>
 *   pptx-aesthetic audit <out.pptx> [spec.json]
 *   pptx-aesthetic all <spec.json> <out.pptx> [--preview <dir>]
 *   pptx-aesthetic plan --pages 6 --subject finance [--json]
 *   pptx-aesthetic diversity <deck.pptx> ... [--json out.json] [--md out.md]
 *
 * `all` runs validate → build → render → every audit that applies, and prints
 * one summary table instead of six separate walls of JSON.
 */
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..");
// Windows ships `python` / `py`, not `python3`; the launcher must not die silently.
const PY = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");

function run(cmd, args, opts = {}) {
  const result = spawnSync(cmd, args, { stdio: opts.capture ? "pipe" : "inherit", encoding: "utf8" });
  if (result.error) {
    const missing = result.error.code === "ENOENT";
    console.error(missing
      ? `找不到命令 \`${cmd}\`。Python 请装 3.9+ 并用 PYTHON 环境变量指定解释器（例如 PYTHON=python）。`
      : `${cmd} 启动失败：${result.error.message}`);
    process.exit(127);
  }
  if (result.status !== 0 && !opts.allowFail) {
    process.exit(result.status || 1);
  }
  return result;
}

function py(script, args, opts) {
  return run(PY, [path.join(ROOT, "scripts", script), ...args], opts);
}

function readJson(file) {
  try {
    return JSON.parse(fs.readFileSync(file, "utf8"));
  } catch {
    return null;
  }
}

const audits = [
  { name: "fit", script: "audit_fit.py", key: "score" },
  { name: "geometry", script: "audit.py", key: "score", label: "health" },
  { name: "ai-flavor", script: "audit_style.py", key: "ai_flavor_score", invert: true },
  { name: "composition", script: "audit_composition.py", key: "score" },
  { name: "colour", script: "audit_color.py", key: "score" },
  { name: "layout", script: "audit_layout.py", key: "score" },
  { name: "charts", script: "audit_chart.py", key: "score", needsChart: true },
  { name: "assets", script: "audit_assets.py", key: "verdict", needsSpec: true },
];

function commandValidate(specPath) {
  process.exit(py("validate_spec.py", [specPath], { capture: false }).status || 0);
}

function commandBuild(specPath, outPath) {
  run("node", [path.join(ROOT, "scripts", "build_deck.js"), specPath, outPath]);
}

function commandRender(pptxPath, previewDir) {
  fs.rmSync(previewDir, { recursive: true, force: true });
  py("render_preview.py", [pptxPath, previewDir, "--width", "1600"]);
}

function deckMode(pptxPath) {
  try {
    const JSZip = require("jszip");
    const zip = new JSZip();
    const data = require("fs").readFileSync(pptxPath);
    return zip.loadAsync(data).then((z) => {
      const entry = z.file("docProps/core.xml");
      if (!entry) return null;
      return entry.async("string").then((core) => {
        const hit = /mode=(restrained|expressive)/.exec(core);
        return hit ? hit[1] : null;
      });
    });
  } catch (err) {
    console.error(`warning: could not read the deck's recorded mode (${err.message}); auditing as restrained.`);
    return Promise.resolve(null);
  }
}

async function commandAudit(pptxPath, specPath, previewDir) {
  const spec = specPath ? readJson(specPath) : null;
  const mode = (spec && spec.style && spec.style.mode) || (await deckMode(pptxPath)) || "restrained";
  const MODE_AWARE = new Set(["audit_style.py", "audit_composition.py", "audit_color.py", "audit_layout.py"]);
  const rows = [];
  const tmp = (name) => path.join(require("os").tmpdir(), `ppt-aesthetic-${name}-${process.pid}.json`);
  const runJson = (script, args) => {
    const out = tmp(script.replace(/\.py$/, ""));
    const result = py(script, [...args, "--json", out], { capture: true, allowFail: true });
    const payload = readJson(out);
    try { fs.unlinkSync(out); } catch {}
    return { payload, result };
  };
  // The script owns the verdict. The CLI only fills one in when the script is
  // silent, and a silent script is an error, never a pass.
  const rowFrom = (name, payload, text = "", opts = {}) => {
    let score = "n/a";
    if (payload && typeof payload === "object") {
      if (opts.key === "ai_flavor_score" && typeof payload.ai_flavor_score === "number") score = payload.ai_flavor_score;
      else if (typeof payload.score === "number") score = payload.score;
      else if (typeof payload.summary?.score === "number") score = payload.summary.score;
    }
    if (score === "n/a") {
      const hit = /(\d+)\s*\/\s*100/.exec(text || "");
      if (hit) score = Number(hit[1]);
    }
    let verdict = "-";
    const raw = payload && typeof payload === "object" ? payload.verdict ?? payload.summary?.verdict : null;
    if (typeof raw === "string" && /^(PASS|WARN|FAIL|FIX)$/i.test(raw.trim())) {
      verdict = raw.trim().toUpperCase();
      if (verdict === "FIX") verdict = "FAIL";
    } else if (typeof score === "number") {
      verdict = opts.invert
        ? (score <= 30 ? "PASS" : score <= 50 ? "WARN" : "FAIL")
        : (score >= 85 ? "PASS" : score >= 70 ? "WARN" : "FAIL");
    } else if (/\bPASS\b/.test(text || "")) verdict = "PASS";
    else if (/\bFAIL\b/.test(text || "")) verdict = "FAIL";
    if (verdict === "-") verdict = "ERROR";
    const row = { audit: name, score, verdict };
    if (verdict === "ERROR") {
      row.detail = ((text || "").trim().split("\n").slice(-3).join(" | ") || "no output").slice(0, 180);
    }
    rows.push(row);
  };

  for (const audit of audits) {
    if (audit.needsChart && spec && !spec.slides.some((s) => s.type === "chart")) continue;
    const args = [pptxPath];
    if (audit.script === "audit_chart.py" && specPath) args.push("--spec", specPath);
    if (audit.script === "audit_assets.py" && specPath) args.push(specPath);
    if (MODE_AWARE.has(audit.script)) args.push("--mode", mode);
    const out = tmp(audit.script.replace(/\.py$/, ""));
    const result = py(audit.script, [...args, "--json", out], { capture: true, allowFail: true });
    let payload = readJson(out);
    try { fs.unlinkSync(out); } catch {}
    if (!payload) {
      try { payload = JSON.parse(result.stdout || ""); } catch { payload = null; }
    }
    const text = (result.stdout || "") + (result.stderr || "");
    // A crash (traceback, missing module, unreadable file) has no payload and
    // no PASS/FAIL in its output. That is an ERROR row, and `all` must fail.
    if (!payload && result.status !== 0 && !/\b(PASS|FAIL)\b/.test(text)) {
      rows.push({
        audit: audit.name,
        score: "n/a",
        verdict: "ERROR",
        detail: ((text.trim().split("\n").slice(-2).join(" | ")) || `exit ${result.status}`).slice(0, 180),
      });
      continue;
    }
    rowFrom(audit.name, payload, text, audit);
  }

  if (spec && Array.isArray(spec.slides)) {
    const specDir = path.dirname(path.resolve(specPath));
    const hasImage = spec.slides.some((s) => s.type === "image" || (s.type === "cover" && s.variant === "image"));
    if (hasImage) {
      const { payload, result } = runJson("audit_image.py", [specPath, "--root", specDir]);
      rowFrom("images", payload, (result.stdout || "") + (result.stderr || ""));
    }
    if (spec.motion) {
      const { payload, result } = runJson("audit_motion.py", [specPath]);
      rowFrom("motion", payload, (result.stdout || "") + (result.stderr || ""));
    }
  }

  if (previewDir && fs.existsSync(previewDir)) {
    const out = tmp("render");
    const result = py("audit_render.py", [pptxPath, previewDir, "--json", out, "--mode", mode], { capture: true, allowFail: true });
    const payload = readJson(out);
    try { fs.unlinkSync(out); } catch {}
    if (!payload) {
      rows.push({
        audit: "render", score: "n/a", verdict: "ERROR",
        detail: ((result.stdout || result.stderr || "render audit produced no JSON").trim().split("\n").slice(-2).join(" | ")).slice(0, 180),
      });
    } else {
      rowFrom("render", payload, "");
    }
  }

  const ipOut = tmp("ip");
  py("audit_ip.py", ["--json", ipOut], { capture: true, allowFail: true });
  const ip = readJson(ipOut);
  try { fs.unlinkSync(ipOut); } catch {}
  if (!ip) {
    rows.push({ audit: "ip", score: "n/a", verdict: "ERROR", detail: "audit_ip.py produced no JSON" });
  } else {
    rowFrom("ip", ip, "");
  }

  const width = Math.max(...rows.map((r) => r.audit.length), 6);
  console.log(`\nmode: ${mode}`);
  console.log(`${"audit".padEnd(width)}  score  verdict`);
  console.log(`${"-".repeat(width)}  -----  -------`);
  for (const row of rows) {
    console.log(`${row.audit.padEnd(width)}  ${String(row.score).padStart(5)}  ${row.verdict}`);
  }
  const bad = rows.filter((row) => row.verdict === "FAIL" || row.verdict === "ERROR");
  if (bad.length) {
    console.log("");
    for (const row of bad) {
      console.log(`  ${row.audit}: ${row.verdict}${row.detail ? ` — ${row.detail}` : ""}`);
    }
  }
  console.log("");
  return bad.length;
}

async function commandIp(jsonOut, mdOut) {
  const args = [];
  if (jsonOut) args.push("--json", jsonOut);
  if (mdOut) args.push("--md", mdOut);
  py("audit_ip.py", args, { capture: false, allowFail: true });
}

function commandDirection(args) {
  const result = spawnSync(PY, [path.join(ROOT, "scripts", "aesthetic_router.py"), ...args], { stdio: "inherit" });
  process.exit(result.status || 0);
}

function commandPlan(args) {
  const result = spawnSync(PY, [path.join(ROOT, "scripts", "plan_sequence.py"), "plan", ...args], { stdio: "inherit" });
  process.exit(result.status || 0);
}

function commandDiversity(args) {
  const result = spawnSync(PY, [path.join(ROOT, "scripts", "audit_diversity.py"), ...args], { stdio: "inherit" });
  process.exit(result.status || 0);
}

function commandClean() {
  const roots = [process.cwd(), path.join(ROOT, "examples"), path.join(ROOT, "demo")];
  let removed = 0;
  const walk = (dir, depth) => {
    if (depth > 3) return;
    let entries = [];
    try { entries = require("fs").readdirSync(dir, { withFileTypes: true }); } catch { return; }
    for (const e of entries) {
      const p = path.join(dir, e.name);
      if (e.isDirectory() && e.name === ".pptx-cache") {
        require("fs").rmSync(p, { recursive: true, force: true });
        removed += 1;
        console.log(`removed ${p}`);
      } else if (e.isDirectory() && !e.name.startsWith(".") && e.name !== "node_modules") {
        walk(p, depth + 1);
      }
    }
  };
  roots.forEach((r) => walk(r, 0));
  if (!removed) console.log("no .pptx-cache directories found");
}


function commandDoctor() {
  const rows = [];
  const add = (name, ok, detail, tier) => rows.push({ name, ok, detail: detail || "", tier });
  const nodeMajor = Number(process.versions.node.split(".")[0]);
  add("node >= 18", nodeMajor >= 18, `v${process.versions.node}`, "core");

  const pyv = spawnSync(PY, ["--version"], { encoding: "utf8" });
  const pyText = ((pyv.stdout || "") + (pyv.stderr || "")).trim();
  add(`python (${PY})`, pyv.status === 0, pyText || "not found", "core");

  for (const mod of ["pptx", "PIL", "jsonschema", "numpy", "scipy"]) {
    const r = spawnSync(PY, ["-c", `import ${mod}`], { encoding: "utf8" });
    const err = (r.stderr || "").trim().split("\n").pop() || "";
    add(`python: ${mod}`, r.status === 0, r.status === 0 ? "" : err.slice(0, 80), mod === "numpy" || mod === "scipy" ? "render" : "core");
  }

  for (const bin of ["soffice", "pdftoppm"]) {
    const r = spawnSync(bin, [bin === "pdftoppm" ? "-v" : "--version"], { encoding: "utf8" });
    const alt = bin === "soffice" && r.error ? spawnSync("libreoffice", ["--version"], { encoding: "utf8" }) : null;
    const ok = r.status === 0 || (alt && alt.status === 0);
    add(bin, ok, ok ? "found" : "not on PATH", "render");
  }

  const fonts = path.join(ROOT, "fonts");
  add("bundled fonts", fs.existsSync(fonts), fonts, "core");
  add("palettes", fs.existsSync(path.join(ROOT, "palettes")), path.join(ROOT, "palettes"), "core");

  const width = Math.max(...rows.map((r) => r.name.length), 8);
  console.log("\ndoctor — what this machine is missing\n");
  for (const r of rows) {
    console.log(`${(r.ok ? "OK  " : "MISS")}  ${r.name.padEnd(width)}  ${r.tier.padEnd(6)}  ${r.detail}`);
  }
  const missing = rows.filter((r) => !r.ok);
  const blocking = missing.filter((r) => r.tier === "core");
  console.log("");
  if (!missing.length) {
    console.log("all checks passed: build, render and every audit can run.");
  } else {
    console.log(`missing: ${missing.map((r) => r.name).join(", ")}`);
    console.log(blocking.length
      ? "core pieces missing — validate and the python audits will not run; build is node-only and still works. See SKILL.md > 前置环境."
      : "core is fine; render/audit_render need the render-tier pieces. `build`, `validate` and the python-pptx audits still run.");
  }
  console.log("");
  process.exitCode = blocking.length ? 1 : 0;
}

async function commandAll(specPath, outPath, previewDir) {
  py("validate_spec.py", [specPath]);
  commandBuild(specPath, outPath);
  const preview = previewDir || outPath.replace(/\.pptx$/i, "-preview");
  commandRender(outPath, preview);
  const failed = await commandAudit(outPath, specPath, preview);
  if (failed) {
    console.error(`\nall: ${failed} audit(s) did not pass — fix before delivery.`);
    process.exitCode = 4;
  }
}

const [, , command, ...rest] = process.argv;
const help = `pptx-aesthetic — build and audit a native deck

  validate <spec.json>
  build <spec.json> <out.pptx>
  render <out.pptx> <preview-dir>
  audit <out.pptx> [spec.json] [preview-dir]
  all <spec.json> <out.pptx> [preview-dir]
  direction --industry <id> [--medium deck] [--tone restrained] [--json]
                        resolve industry + medium to family/palette/layout/line
  direction --list-industries | --list-styles | --validate
  plan --pages <n> --subject <id> [--offset <n>] [--json]
                        print a page programme that keeps the series varied
  diversity <deck.pptx> ... [--json out.json] [--md out.md]
                        cross-deck homogeneity audit
  clean                 remove every .pptx-cache directory
  doctor                check node / python packages / soffice / pdftoppm
  ip [out.json] [out.md]  licence + trademark self-audit
`;

switch (command) {
  case "validate":
    commandValidate(rest[0]);
    break;
  case "build":
    commandBuild(rest[0], rest[1]);
    break;
  case "render":
    commandRender(rest[0], rest[1]);
    break;
  case "audit":
    commandAudit(rest[0], rest[1], rest[2]).then((bad) => {
      if (bad) process.exitCode = 4;
    });
    break;
  case "all":
    commandAll(rest[0], rest[1], rest[2]);
    break;
  case "direction":
    commandDirection(rest);
    break;
  case "plan":
    commandPlan(rest);
    break;
  case "diversity":
    commandDiversity(rest);
    break;
  case "clean":
    commandClean();
    break;
  case "doctor":
    commandDoctor();
    break;
  case "ip":
    commandIp(rest[0], rest[1]);
    break;
  default:
    console.log(help);
    process.exit(command ? 1 : 0);
}
