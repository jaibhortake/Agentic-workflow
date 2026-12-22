#!/usr/bin/env node
// Test and check runner: the one place `npm run test`, `test:quick`, `check` and the CI jobs run through.
// Steps live in .ai-sdlc/harness.json (edit that, not this file).
//
//   node scripts/harness.mjs <test|check|format|lint|types|secrets|docs|plan> [--mode quick|full] [--only backend|frontend|project|repo] [--fix]
//
// full  = every test, including slow and end-to-end ones.   quick = fast tests only (slow/e2e excluded).
// Every step runs even if an earlier one fails, so one run reports everything. Exit code 1 if anything failed.
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { delimiter, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const cfg = JSON.parse(readFileSync(join(ROOT, ".ai-sdlc", "harness.json"), "utf8"));
const argv = process.argv.slice(2);
const target = argv[0] && !argv[0].startsWith("--") ? argv[0] : "test";
const opt = (name) => { const i = argv.indexOf(name); return i >= 0 ? argv[i + 1] : undefined; };
const mode = opt("--mode") ?? "full";
const only = opt("--only");
const fix = argv.includes("--fix");
const IN_CI = Boolean(process.env.CI);
const ALLOW_MISSING = process.env.HARNESS_ALLOW_MISSING === "1";

if (!["quick", "full"].includes(mode)) { console.error(`--mode must be quick or full, got "${mode}"`); process.exit(2); }

const TARGETS = { check: ["format", "lint", "types", "secrets", "docs", "test"] };
const exists = (p) => existsSync(join(ROOT, p));
const applies = (w) => !w || ((!w.exists || w.exists.every(exists)) && (!w.anyExists || w.anyExists.some(exists)));
const hasTool = (name) => spawnSync(process.platform === "win32" ? "where" : "which", [name], { stdio: "ignore" }).status === 0;
const python = () => ["python", "python3", "py"].find((c) => spawnSync(`${c} -c "pass"`, { shell: true, stdio: "ignore" }).status === 0) ?? "python";

// A project's own .venv comes first, so its tools and packages are the ones used.
function envFor(cwd) {
  const bin = [cwd, "."].flatMap((at) => [".venv", "venv"].flatMap((v) => ["Scripts", "bin"].map((d) => join(ROOT, at, v, d)))).find(existsSync);
  if (!bin) return process.env;
  const key = Object.keys(process.env).find((k) => k.toUpperCase() === "PATH") ?? "PATH";
  return { ...process.env, [key]: bin + delimiter + (process.env[key] ?? "") };
}

function plan(step, m) {
  if (!applies(step.when)) return { skip: `not applicable yet (${JSON.stringify(step.when)})` };
  if (step.requires && !hasTool(step.requires)) {
    return { skip: `${step.requires} is not installed. ${step.installHint ?? ""}`.trim(), missingTool: true };
  }
  if (step.type === "npm") {
    const scripts = JSON.parse(readFileSync(join(ROOT, step.cwd, "package.json"), "utf8")).scripts ?? {};
    let script = step.script, note = "";
    if (m === "quick" && step.quickScript) {
      if (scripts[step.quickScript]) script = step.quickScript;
      else note = `no "${step.quickScript}" script in ${step.cwd}/package.json - running "${step.script}" instead`;
    }
    if (!scripts[script]) return { skip: `no "${script}" script in ${step.cwd}/package.json`, noTests: true };
    return { cmd: `npm run ${script}`, note };
  }
  const raw = fix ? step.fixCmd : m === "quick" && step.quickCmd ? step.quickCmd : step.cmd;
  return raw ? { cmd: raw.replace("@PYTHON@", python()) } : { skip: "no command for this mode" };
}

if (target === "plan") {
  for (const m of ["quick", "full"]) {
    console.log(`\n--- ${m} mode ---`);
    for (const s of cfg.steps) {
      const p = plan(s, m);
      console.log(`[${s.group}] ${s.name}: ${p.cmd ? "RUN  " + p.cmd + (p.note ? "  (" + p.note + ")" : "") : "SKIP " + p.skip}`);
    }
  }
  process.exit(0);
}

const wanted = TARGETS[target] ?? [target];
if (!cfg.steps.some((s) => wanted.includes(s.group))) { console.error(`Unknown target "${target}".`); process.exit(2); }
console.log(`harness: ${target} (${mode} mode)${IN_CI ? " [CI]" : ""}`);

const results = [];
for (const step of cfg.steps) {
  if (!wanted.includes(step.group) || (only && step.component !== only)) continue;
  console.log(`\n== [${step.group}] ${step.name}`);
  const p = plan(step, mode);
  let status, detail = "";
  if (p.cmd) {
    if (p.note) console.log(`  note: ${p.note}`);
    console.log(`  $ ${p.cmd}`);
    const r = spawnSync(p.cmd, { cwd: join(ROOT, step.cwd ?? "."), shell: true, stdio: "inherit", env: envFor(step.cwd ?? ".") });
    const code = r.status ?? 1;
    status = code === 0 ? "PASS" : (step.noTestsExit ?? []).includes(code) ? "NOTESTS" : "FAIL";
    if (status === "NOTESTS") detail = "no tests were collected";
    if (status === "FAIL") detail = `exit code ${code}`;
  } else if (p.missingTool) {
    status = ALLOW_MISSING ? "SKIP" : "FAIL"; detail = p.skip;
  } else if (p.noTests) {
    status = "NOTESTS"; detail = p.skip;
  } else {
    status = "SKIP"; detail = p.skip;
  }
  if (status === "NOTESTS" && cfg.requireTests) status = "FAIL";
  console.log(`  -> ${status}${detail ? ": " + detail : ""}`);
  results.push({ step, status, detail });
}

console.log(`\n==== summary (${target}, ${mode}) ====`);
for (const { step, status, detail } of results) console.log(`${status.padEnd(8)} [${step.group}] ${step.name}${detail ? " - " + detail : ""}`);
const failed = results.filter((r) => r.status === "FAIL");
const untested = results.filter((r) => r.status === "NOTESTS" || (r.status === "SKIP" && r.step.group === "test"));
if (untested.length) console.log(`\nWARNING: ${untested.length} test step(s) ran no tests. That is NOT a passing test run. Set "requireTests": true in .ai-sdlc/harness.json once tests exist.`);
console.log(failed.length ? `\nFAILED: ${failed.length} step(s).` : "\nOK");
process.exit(failed.length ? 1 : 0);
