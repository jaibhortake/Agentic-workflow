#!/usr/bin/env python3
"""Set up the agentic workflow in a project: skills, hooks, checks, CI and project docs, in one step.

    git clone https://github.com/jaibhortake/Agentic-workflow.git
    python Agentic-workflow/setup_ai_sdlc.py path/to/project --one-click

New or existing project, any stack. Running it again is safe: your own text, settings and scripts are kept.
Standard library only (a PDF requirements file also needs `pip install pypdf`).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from scaffold import harness, stacks
from scaffold.intake import AGENT_OF, build_parser, detect_repo_domains, find_parts, gather_inputs, gather_models
from scaffold.requirements import detect_stack, merge_registry, parse_requirements, read_requirements

SRC = Path(__file__).resolve().parent
FILES = SRC / "scaffold" / "files"
MARK = "<!-- agentic-workflow -->"
TOOLS = {"claude": "claude", "cursor": "shared", "codex": "shared", "agy": "gemini", "gemini": "gemini"}
IGNORE = ["CLAUDE.local.md", "WORKING-MEMORY.md", "docs/handoff.md", "docs/plans/.s-task"]
DOMAIN_RULES = {"backend.md": "backend", "frontend.md": "frontend", "genai.md": "genai"}


def text_of(p):
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


class Out:
    """Writes files, keeps what the user already has, and remembers which was which."""

    def __init__(self, root, force=False):
        self.root, self.force = root, force
        self.created, self.updated, self.kept = [], [], []

    def write(self, rel, content, keep_always=False, own=False):
        """own: a file this workflow owns and refreshes on every run."""
        p = self.root / rel
        data = (content.rstrip() + "\n" if content.strip() else "").replace("\r\n", "\n").encode("utf-8")
        if p.exists():
            same = p.read_bytes().replace(b"\r\n", b"\n") == data
            if same or not (own or (self.force and not keep_always)):
                self.kept.append(rel)
                return
            self.updated.append(rel)
        else:
            self.created.append(rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def copy_tree(self, src, rel):
        for f in sorted(src.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                self.write(f"{rel}/{f.relative_to(src).as_posix()}", f.read_text(encoding="utf-8"), own=True)

    def block(self, rel, name, content, around="{}"):
        """Refresh a marked block, or add it; everything outside it is the user's."""
        a, b = (name, name) if name == MARK else (f"<!-- {name}:start -->", f"<!-- {name}:end -->")
        new, old = f"{a}\n{content.strip()}\n{b}", text_of(self.root / rel).replace("\r\n", "\n")
        if a in old:
            i = old.index(a)
            j = old.find(b, i + len(a))
            if j < 0:
                raise ValueError(f"{rel}: the closing marker {b} is missing; restore it and run again")
            new = old[:i] + new + old[j + len(b):]
        elif old:
            new = old.rstrip() + "\n\n" + new
        else:
            new = around.replace("{}", new)
        self.write(rel, new, own=True)


# ---- the workflow itself ---------------------------------------------------
def tools_of(value):
    names = list(TOOLS) if value == "all" else [t.strip() for t in value.split(",") if t.strip()]
    bad = [t for t in names if t not in TOOLS]
    if bad or not names:
        raise ValueError(f"unknown --tool {', '.join(bad) or value!r}. Use {', '.join(TOOLS)}, all, or several with commas")
    return {TOOLS[t] for t in names}


def merge_hooks(root, out):
    """Add this workflow's hooks to settings.json without touching what is there."""
    p = root / ".claude" / "settings.json"
    want = json.loads((SRC / "templates" / "settings.json").read_text(encoding="utf-8"))
    try:
        have = json.loads(text_of(p) or "{}")
    except ValueError as exc:
        raise ValueError(f"{p} is not valid JSON ({exc}). Fix it and run again; nothing was added to it") from exc
    for event, groups in want["hooks"].items():
        mine = have.setdefault("hooks", {}).setdefault(event, [])
        # An earlier version ran our hooks by relative path, which fails from a subfolder: move those on.
        newer = {"bash .claude/hooks/" + h["command"].split("/")[-1]: h["command"] for g in groups for h in g["hooks"]}
        for h in (h for g in mine for h in g.get("hooks", [])):
            if h.get("command") in newer:
                h["command"] = newer[h["command"]]
        known = " ".join(h.get("command", "") for g in mine for h in g.get("hooks", []))
        for g in groups:
            missing = [h for h in g["hooks"] if "/" + h["command"].split("/")[-1] not in known]
            if missing:
                mine.append({**g, "hooks": missing})
    out.write(".claude/settings.json", json.dumps(have, indent=2), own=True)


def merge_config(root, out, values):
    """.claude/workflow.json: add keys that are missing; a flag given now wins."""
    p = root / ".claude" / "workflow.json"
    base = json.loads((SRC / "templates" / "workflow.json").read_text(encoding="utf-8"))
    try:
        have = json.loads(text_of(p) or "{}")
    except ValueError as exc:
        raise ValueError(f"{p} is not valid JSON ({exc}). Fix it and run again") from exc
    fresh = not p.exists()
    cfg = {**base, **have}
    for key, (value, explicit) in values.items():
        if value is not None and (explicit or fresh or not cfg.get(key)):
            cfg[key] = value
    out.write(".claude/workflow.json", json.dumps(cfg, indent=2), own=True)


def model_values(models, chose, notes):
    """The workflow.json entries for the models; modelsChosen stops the question being asked again."""
    if chose and models["plan"] != "inherit":
        notes.append(f"The plan model is your session's own: type /model {models['plan']} before planning. No file can switch it.")
    return {"models": (models, True), "modelsChosen": (True if chose else None, True)}


def install_workflow(root, out, args, tools):
    for f in sorted((SRC / "presets").glob("*.md")):
        out.write(f".claude/presets/{f.name}", f.read_text(encoding="utf-8"), own=True)
    for d in ("plans/new", "plans/active", "plans/done", "decisions"):
        out.write(f"docs/{d}/.gitkeep", "", keep_always=True)
    if "claude" in tools:
        out.copy_tree(SRC / "skills", ".claude/skills")
        for f in sorted((SRC / "hooks").glob("*.sh")):
            out.write(f".claude/hooks/{f.name}", f.read_text(encoding="utf-8"), own=True)
        out.write(".claude/hooks/.gitattributes", "*.sh text eol=lf", own=True)  # bash cannot run CRLF scripts
        for f in sorted((SRC / "agents").glob("*.md")):
            model = {name: args.agent_models[role] for role, name in AGENT_OF.items()}.get(f.stem, "")
            text = f.read_text(encoding="utf-8")
            if model:
                text = re.sub(r"^model:.*$", lambda _: f"model: {model}", text, count=1, flags=re.M)
            out.write(f".claude/agents/{f.name}", text, own=True)
        merge_hooks(root, out)
    if tools & {"shared", "gemini"}:
        out.copy_tree(SRC / "skills", ".agents/skills")
    out.block("AGENTS.md", MARK, (SRC / "AGENTS.md").read_text(encoding="utf-8"))
    for rel, on in (("CLAUDE.md", "claude" in tools), ("GEMINI.md", "gemini" in tools)):
        cur = text_of(root / rel)
        if on and not cur:
            new = (SRC / "templates/CLAUDE.md").read_text(encoding="utf-8").replace("{{PROJECT_NAME}}", root.name)
            out.write(rel, new if rel == "CLAUDE.md" else "@AGENTS.md")
        elif on and "@AGENTS.md" not in cur:
            out.write(rel, "@AGENTS.md\n\n" + cur, own=True)


def ignore(root, out, lines):
    cur = text_of(root / ".gitignore").replace("\r\n", "\n")
    add = [x for x in lines if x not in cur.split("\n")]
    if add:
        out.write(".gitignore", (cur.rstrip("\n") + "\n" if cur else "") + "\n".join(add), own=True)


# ---- an older /sdlc-* setup ------------------------------------------------
def old_setup(root):
    found = sorted((root / ".claude/skills").glob("sdlc-*")) + sorted((root / ".claude/agents").glob("sdlc-*.md"))
    found += sorted((root / ".claude/rules").glob("sdlc-*.md"))
    if (root / ".ai-sdlc/scripts/sdlc.py").exists():
        names = ("scripts", "state", "templates", "knowledge", "config.json", "project.json", "harness.json", "SETUP_REPORT.md")
        found += [root / ".ai-sdlc" / n for n in names if (root / ".ai-sdlc" / n).exists()]
        found += [root / f for f in ("scripts/harness.mjs", "scripts/setup_backend.py", "lefthook.yml", ".github/workflows/ci.yml", "docs/harness.md")
                  if (root / f).exists() and ("sdlc" in text_of(root / f).lower() or f == "scripts/setup_backend.py")]
    return found


def replace_old(root, found, notes):
    keep = root / ".ai-sdlc" / "old"
    if keep.exists():
        raise ValueError(f"{keep} already exists. Look through it, move it away, and run again")
    for p in found:
        dest = keep / p.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(dest))
    settings = root / ".claude/settings.json"
    if "scripts/sdlc.py" in text_of(settings):
        shutil.copy2(settings, keep / "settings.json")
        data = json.loads(text_of(settings))
        for event, groups in list(data.get("hooks", {}).items()):
            for g in groups:
                g["hooks"] = [h for h in g.get("hooks", []) if "scripts/sdlc.py" not in h.get("command", "")]
            data["hooks"][event] = [g for g in groups if g["hooks"]]
        settings.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    agents = root / "AGENTS.md"
    if "<!-- sdlc:" in text_of(agents):
        shutil.move(str(agents), str(keep / "AGENTS.md"))
    notes.append("The older /sdlc-* setup was moved, not deleted: .ai-sdlc/old/ holds its features, learned conventions, AGENTS.md and any checks or CI "
                 "you had edited. /setup-project carries over what still applies.")


# ---- project files ---------------------------------------------------------
def write_project_docs(root, out, registry, stack, domains, source):
    def table(kind):
        rows = [f"| {r['id']} | {r['text'].replace('|', '/')} | {r.get('section', '')} | {r['status']} |"
                for r in registry["requirements"] if r["kind"] == kind]
        return "| ID | Requirement | Section | Status |\n|---|---|---|---|\n" + "\n".join(rows) if rows else "_None found._"

    if source == "an earlier run" and (root / "docs/project/requirements.md").exists():
        source = None  # nothing new to read: leave the block, and where it came from, alone
    feats = "\n".join(f"- {f['name']}: {', '.join(f['requirements']) or 'no requirements'}" for f in registry["features"]) or "_None found._"
    if source:
        out.block("docs/project/requirements.md", "requirements",
              f"Source: {source}\n\n## Functional\n{table('FR')}\n\n## Non-functional\n{table('NFR')}\n\n## Module candidates (for /roadmap)\n{feats}",
              "# Requirements\n\nThe block below is refreshed by `setup_ai_sdlc.py --requirements FILE`. Ids stay the same between runs. Write your own notes outside it.\n\n{}\n\n## Notes and answers\n")
    out.write("docs/project/intent.md", "# Intent\n\nTODO by `/setup-project`, with the owner.\n\n## Problem\n## Users\n## What success looks like\n## Out of scope\n")
    out.write("docs/project/techstack.md", "# Tech stack\n\nTODO by `/setup-project`: confirm each line; a name in the requirements is an option, not a decision.\n\n"
              f"Named so far, unconfirmed: {', '.join(stack) or 'nothing'}\n\n## Decided (what, version, why)\n")
    out.write("docs/project/architecture.md", "# Architecture\n\nTODO by `/setup-project`: from the code for an existing project, from the owner for a new one.\n\n"
              "## Parts and how they talk\n## Data\n## Outside systems\n## Security boundaries\n## Deployment\n")
    if "frontend" in domains:
        out.write("docs/project/brand.md", "# Brand and UI\n\nTODO by `/setup-project`.\n\n## Colours and type\n## Tone\n## Components in use\n")
    out.write("docs/roadmap.md", "# Roadmap\n\nOne row per module, built one at a time. Written by `/roadmap`; the status is kept by `sdlc.py`.\n\n"
              "| Order | Feature ID | Module | Requirements | Depends on | Status |\n|---|---|---|---|---|---|\n")


def write_rules(out, domains, structured):
    for f in sorted((FILES / "rules").glob("*.md")):
        need = DOMAIN_RULES.get(f.name)
        if (need and need not in domains) or (f.name == "project-structure.md" and not structured):
            continue
        out.write(f".claude/rules/{f.name}", f.read_text(encoding="utf-8"))


def fill_claude_md(root, out, stack, checks):
    text = text_of(root / "CLAUDE.md")
    if not checks or "- Test (all): TODO" not in text:
        return
    for a, b in (("## Stack\n- TODO", "## Stack\n- TODO confirm: " + (", ".join(stack) or "not known yet")),
                 ("- Test (all): TODO", "- Test (all): `npm run test`; fast ones: `npm run test:quick`; everything CI runs: `npm run check`"),
                 ("- Lint / format: TODO", "- Lint / format: `npm run check:lint` / `npm run format`")):
        text = text.replace(a, b)
    out.write("CLAUDE.md", text, own=True)


# ---- checking an existing setup --------------------------------------------
def verify(root):
    bad, claude = [], (root / ".claude/skills/workflow/SKILL.md").exists()
    if not claude and not (root / ".agents/skills/workflow/SKILL.md").exists():
        bad.append("the workflow skills are not installed")
    for base in (".claude/skills", ".agents/skills"):
        if (root / base / "workflow").is_dir():
            for s in sorted((SRC / "skills").iterdir()):
                head = text_of(root / base / s.name / "SKILL.md")
                if not re.match(r"---\nname: " + re.escape(s.name) + r"\ndescription: \S", head.replace("\r\n", "\n")):
                    bad.append(f"{base}/{s.name}/SKILL.md is missing or has no name and description")
    for rel in (".claude/workflow.json", *([".claude/settings.json"] if claude else [])):
        try:
            data = json.loads(text_of(root / rel) or "null")
            if not isinstance(data, dict):
                bad.append(f"{rel} is missing or empty")
        except ValueError as exc:
            bad.append(f"{rel} is not valid JSON: {exc}")
    if claude:
        for h in sorted((SRC / "hooks").glob("*.sh")):
            if not (root / ".claude/hooks" / h.name).exists():
                bad.append(f".claude/hooks/{h.name} is missing")
            if h.name not in text_of(root / ".claude/settings.json"):
                bad.append(f".claude/settings.json does not run {h.name}")
    if MARK not in text_of(root / "AGENTS.md"):
        bad.append("AGENTS.md does not hold the workflow rules")
    if (root / ".ai-sdlc/sdlc.py").exists():
        for cmd in ("next", "validate"):
            r = subprocess.run([sys.executable, str(root / ".ai-sdlc/sdlc.py"), cmd], capture_output=True, text=True, encoding="utf-8")
            if r.returncode:
                bad.append(f"sdlc.py {cmd}: {(r.stderr or r.stdout).strip()}")
    if old_setup(root):
        bad.append("an older /sdlc-* setup is still here; run setup again with --replace-old")
    print("\n".join(["SETUP HAS PROBLEMS:", *[f"  - {b}" for b in bad]]) if bad else "Setup is complete.")
    return 1 if bad else 0


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = build_parser()
    args = ap.parse_args()
    root = Path(args.project).expanduser().resolve()
    if root == SRC or SRC in root.parents:
        ap.error("point this at your project, not at the workflow's own folder")
    if args.verify:
        sys.exit(verify(root))
    tools = tools_of(args.tool or "claude")
    found = old_setup(root)
    if found and not args.replace_old:
        ap.error(f"this project has an older /sdlc-* setup ({len(found)} items, such as {found[0].relative_to(root).as_posix()}). "
                 "Two workflows would give conflicting orders. Run again with --replace-old: it moves the old one into .ai-sdlc/old/ and deletes nothing")
    root.mkdir(parents=True, exist_ok=True)
    out, notes = Out(root, args.force), []
    if args.skills_only:  # install.sh and install.ps1: ask nothing, /setup-project asks about models
        models, args.agent_models, chose = gather_models(ap, args, root, False)
        if found:
            replace_old(root, found, notes)
        install_workflow(root, out, args, tools)
        merge_config(root, out, {"advance": (args.advance, True), **model_values(models, chose, notes)})
        ignore(root, out, IGNORE)
        return finish(root, out, notes, args, False)

    chosen = gather_inputs(ap, args, root)
    interactive = sys.stdin.isatty() and not args.yes and "claude" in tools
    models, args.agent_models, chose = gather_models(ap, args, root, interactive)
    if found:
        replace_old(root, found, notes)
    kept_text = root / ".ai-sdlc/source/requirements.extracted.md"
    if args.text:
        text, source = args.text, "pasted text"
    elif args.requirements:
        text, source = read_requirements(Path(args.requirements)), Path(args.requirements).name
    else:
        text, source = text_of(kept_text), "an earlier run" if kept_text.exists() else "not supplied"
    stack, domains = detect_stack(text, args.stack)
    if args.domains_list:
        domains = args.domains_list
    elif not text and not args.stack:
        domains = detect_repo_domains(root) or (["backend"] if args.mode == "brownfield" else domains)
    args.existing = args.mode == "brownfield"
    parts = find_parts(root) if args.existing else {}
    if args.existing and any(d.startswith("py-tool") for d in chosen):  # not asked for: use what the project uses
        args.py_tool = "uv" if any((root / d / "uv.lock").exists() for d in (".", args.backend_dir, parts.get("python", "."))) else "pip"
    if not (root / args.backend_dir).is_dir():
        args.backend_dir = parts.get("python") or parts.get("node") or args.backend_dir
    if not (root / args.frontend_dir).is_dir():
        args.frontend_dir = parts.get("front", args.frontend_dir)
    if not args.domains_list:
        domains = list(dict.fromkeys(domains + ["frontend"] * ("front" in parts) + ["backend"] * bool({"python", "node"} & set(parts))))
    if parts:
        notes.append("Found in your project: " + ", ".join(f"{k} in {v}/" for k, v in parts.items()))
    custom = stacks.detect(root, stack, args)
    python_here = any((root / d / f).exists() for d in (".", args.backend_dir) for f in ("pyproject.toml", "requirements.txt"))
    server = bool({"backend", "genai"} & set(domains))
    other = custom is not None and custom["name"] != "project commands"
    args.node_back = parts.get("node") == args.backend_dir or server and not args.existing and "Node.js" in stack and not python_here and not other and not {"Python", "FastAPI", "Django", "Flask"} & set(stack)
    args.has_py = python_here or (server and not other and not args.node_back and args.mode == "greenfield")
    args.has_front = "frontend" in domains and (args.mode == "greenfield" or (root / args.frontend_dir / "package.json").exists())
    checks = not args.no_harness
    notes += [f"Not asked, so chosen for you: {d}" for d in chosen if not d.startswith("py-tool") or (args.has_py and not args.existing)]

    if args.git_init or args.one_click or args.git_url:
        harness.git_setup(root, args.git_url, notes)
    install_workflow(root, out, args, tools)
    registry = merge_registry(root, parse_requirements(text))
    if text:
        out.write(".ai-sdlc/source/requirements.extracted.md", text, own=True)
    out.write(".ai-sdlc/sdlc.py", (FILES / "sdlc.py").read_text(encoding="utf-8"), own=True)
    out.write(".ai-sdlc/requirements.py", (SRC / "scaffold/requirements.py").read_text(encoding="utf-8"), own=True)
    out.write(".ai-sdlc/state/.gitkeep", "", keep_always=True)
    write_project_docs(root, out, registry, stack, domains, source)
    write_rules(out, domains, args.has_py or args.node_back or args.has_front)
    if args.mode == "greenfield":
        harness.write_layout(out, root, args, domains)
    if args.has_py and not args.existing:  # an existing project keeps its own environment
        harness.setup_python_env(root, args, stack, out, notes)
    if checks:
        harness.write_harness(out, root, args, stack, custom, notes)
        if not (args.has_py or args.has_front or args.node_back or custom):
            notes.append("No test commands were found. Give them with --test-cmd, --lint-cmd and --build-cmd, or let /setup-project add them to .ai-sdlc/harness.json.")
    fill_claude_md(root, out, stack, checks)
    values = {"advance": (args.advance, True), "testCommand": ("node scripts/harness.mjs test --mode quick" if checks else None, False),
              **model_values(models, chose, notes)}
    if "genai" in domains:
        values["aiApproach"] = (args.ai_approach or "undecided", args.ai_approach not in (None, "undecided"))
        values["llmGateway"] = (args.llm_gateway or "undecided", args.llm_gateway not in (None, "undecided"))
    merge_config(root, out, values)
    ignore(root, out, IGNORE + harness.GITIGNORE.split() + [".ai-sdlc/__pycache__/"])
    if args.one_click and checks:
        harness.one_click_install(root, notes)
    finish(root, out, notes, args, checks)


def finish(root, out, notes, args, checks):
    print(f"\nWorkflow installed in {root}: {len(set(out.created))} files created, {len(set(out.updated) - set(out.created))} updated.")
    for n in notes:
        print("  - " + n)
    if checks:
        print("  Checks: npm run check (everything CI runs), npm run test:quick (fast). Map: docs/harness.md")
        if not args.one_click:
            print("  Git hooks: npm install -D lefthook && npx lefthook install")
    then = "It asks what to build." if args.skills_only else "It sets up the project facts first, then asks what to build."
    print("\nNEXT: open the project in your agent and type /workflow. " + then)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        sys.exit(f"ERROR: {exc}")
