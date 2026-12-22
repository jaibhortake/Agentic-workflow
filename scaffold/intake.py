"""Command-line flags, questions and detection for setup_ai_sdlc.py."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

from .harness import existing_py_tool

MODEL_ROLES = ("plan", "build", "review", "explore")
RECOMMENDED = {"plan": "opus", "build": "sonnet", "review": "opus", "explore": "haiku"}
AGENT_OF = {"build": "builder", "review": "reviewer", "explore": "explorer"}
ROLE_LABEL = {"plan": "plan and brainstorm", "build": "build", "review": "review", "explore": "search"}
MODEL_ID = re.compile(r"(?!-)[A-Za-z0-9._:/-]+")


def build_parser():
    ap = argparse.ArgumentParser(description="Set up the agentic workflow in a project, new or existing. Safe to run again.")
    ap.add_argument("project", nargs="?", default=".", help="the project folder (default: the current one)")
    ap.add_argument("--requirements", help="requirements file: md, txt, rst, docx or pdf")
    ap.add_argument("--text", help="requirements as plain text")
    ap.add_argument("--mode", choices=["greenfield", "brownfield"], help="new or existing project (default: detected)")
    ap.add_argument("--domains", help="frontend,backend,genai (default: detected)")
    ap.add_argument("--stack", help="technologies to add, comma separated, e.g. React,FastAPI,PostgreSQL")
    ap.add_argument("-y", "--yes", action="store_true", help="ask nothing; use flags, detection and defaults")
    ap.add_argument("--one-click", action="store_true", help="also git init, install the git hooks and show the check plan")
    ap.add_argument("--verify", action="store_true", help="only check an existing setup; exit 1 if something is missing")
    ap.add_argument("--skills-only", action="store_true", help="install the workflow only: no checks, CI or project files")
    ap.add_argument("--replace-old", action="store_true", help="move an older /sdlc-* setup into .ai-sdlc/old/ first")
    ap.add_argument("--force", action="store_true", help="rewrite generated files even if they were edited")
    g = ap.add_argument_group("agents")
    g.add_argument("--tool", default=None, help="claude (default), cursor, codex, agy, gemini, all, or several with commas")
    g.add_argument("--advance", choices=["auto", "manual"], help="auto: stop only at approvals; manual: you start each step")
    for role in MODEL_ROLES:
        g.add_argument(f"--{role}", default="", help=f"Claude model for the {role} role")
    g.add_argument("--ai-approach", help="for AI apps: chain, agentic, hybrid or undecided")
    g.add_argument("--llm-gateway", help="for AI apps: litellm, direct or undecided")
    g = ap.add_argument_group("checks")
    g.add_argument("--no-harness", action="store_true", help="no check runner, CI or git hooks")
    g.add_argument("--no-sonar", action="store_true", help="leave out the optional SonarQube job")
    for k, what in (("test", "run all tests"), ("quick", "run the fast tests"), ("lint", "lint"), ("format", "check formatting"), ("build", "build or type-check")):
        g.add_argument(f"--{k}-cmd", help=f"your command to {what}")
    g = ap.add_argument_group("python and folders")
    g.add_argument("--backend-dir", default="backend")
    g.add_argument("--frontend-dir", default="frontend")
    g.add_argument("--py-tool", choices=["uv", "pip"])
    g.add_argument("--py-runner", choices=["auto", "uv", "python"], default="auto")
    g.add_argument("--no-env", action="store_true", help="do not create a virtual environment or install packages")
    g = ap.add_argument_group("git")
    g.add_argument("--git-init", action="store_true")
    g.add_argument("--git-url", help="set origin to this URL when there is none")
    return ap


SCOPES = [
    ("Backend only (API, services, data)", ["backend"]),
    ("Frontend only (UI)", ["frontend"]),
    ("Backend + frontend", ["backend", "frontend"]),
    ("Backend + frontend + GenAI/LLM", ["backend", "frontend", "genai"]),
    ("Backend + GenAI/LLM (no UI)", ["backend", "genai"]),
    ("Detect from the requirements", None),
]


def ask(prompt, default=""):
    try:
        v = input(prompt + (f" [{default}]" if default else "") + ": ").strip()
    except EOFError:
        v = ""
    return v or default


def choose(title, options, default_idx):
    print(title)
    for i, label in enumerate(options, 1):
        print(f"  {i}) {label}")
    while True:
        v = ask("Choose", str(default_idx))
        if v.isdigit() and 1 <= int(v) <= len(options):
            return int(v) - 1
        named = [i for i, o in enumerate(options) if o.lower().split()[0] == v.lower()]
        if v and len(named) == 1:  # typing "uv" or "pip" works as well as the number
            return named[0]
        print("  Enter a number from the list.")


AI_APPROACHES = (
    (
        "chain",
        "chain - normal chain (fixed pipeline): the code decides the steps, e.g. prompt, retrieve, call the LLM, validate. Predictable, cheaper, easier to test",
    ),
    (
        "agentic",
        "agentic - the model decides which tools to call and when to stop, in a loop. Flexible for open-ended tasks, costlier, needs step limits and guardrails",
    ),
    ("hybrid", "hybrid - a fixed chain, with an agentic step only where the task needs one"),
    ("undecided", "undecided - decide later (the AI agent asks during /setup-project)"),
)


AI_APPROACH_IDS = tuple(a[0] for a in AI_APPROACHES)


def gather_ai_approach(ap, args, interactive, defaulted):
    """Only for projects with a GenAI part: normal chain or agentic? Asked when the scope is known."""
    args.ai_approach = (args.ai_approach or "").lower() or None
    if args.ai_approach and args.ai_approach not in AI_APPROACH_IDS:
        ap.error(f"--ai-approach must be one of {', '.join(AI_APPROACH_IDS)}")
    if "genai" not in (args.domains_list or []):
        if not args.ai_approach:
            args.ai_approach = (
                None  # scope not known yet (or no GenAI): /setup-project asks if GenAI is found
            )
        return
    if args.ai_approach:
        return
    if interactive:
        i = choose(
            "\n3b. AI application approach? (a normal chain is the simpler start; choose agentic only if the model must pick its own steps)",
            [a[1] for a in AI_APPROACHES],
            1,
        )
        args.ai_approach = AI_APPROACH_IDS[i]
    else:
        args.ai_approach = "undecided"
        defaulted.append("ai-approach=undecided (use --ai-approach chain|agentic|hybrid)")


LLM_GATEWAYS = (
    (
        "litellm",
        "litellm - LiteLLM as a library (recommended): one gateway module for every model call; switch providers by config; a lint check blocks direct provider SDK imports; Python backends",
    ),
    (
        "direct",
        "direct - the normal way: call the chosen provider's own SDK; no extra layer, but each provider is wired separately",
    ),
    ("undecided", "undecided - decide later (the AI agent asks during /setup-project)"),
)


LLM_GATEWAY_IDS = tuple(g[0] for g in LLM_GATEWAYS)


def gather_llm_gateway(ap, args, interactive, defaulted):
    """GenAI projects only: LiteLLM gateway or direct provider SDKs."""
    args.llm_gateway = (args.llm_gateway or "").lower() or None
    if args.llm_gateway and args.llm_gateway not in LLM_GATEWAY_IDS:
        ap.error(f"--llm-gateway must be one of {', '.join(LLM_GATEWAY_IDS)}")
    if "genai" not in (args.domains_list or []) or args.llm_gateway:
        return
    if interactive:
        i = choose(
            "\n3c. How should the app call models? (LiteLLM library = one gateway for all providers; direct = the provider's own SDK)",
            [g[1] for g in LLM_GATEWAYS],
            1,
        )
        args.llm_gateway = LLM_GATEWAY_IDS[i]
    else:
        args.llm_gateway = "undecided"
        defaulted.append("llm-gateway=undecided (use --llm-gateway litellm|direct)")


def detect_existing_code(root):
    if any(
        (root / m).exists()
        for m in (
            "package.json",
            "pyproject.toml",
            "requirements.txt",
            "go.mod",
            "pom.xml",
            "Cargo.toml",
            "composer.json",
            "Gemfile",
        )
    ):
        return True
    for d in ("src", "app", "backend", "frontend", "server", "client", "lib"):
        dp = root / d
        if dp.is_dir() and any(f.is_file() for f in dp.rglob("*") if "node_modules" not in f.parts):
            return True
    return False


FRONT_RX = r'"(react|vue|next|nuxt|@angular/core|svelte|vite)"'
SKIP_DIRS = {"node_modules", "venv", "env", "docs", "scripts", "tests", "test", "dist", "build"}


def find_parts(root):
    """Where an existing project keeps its parts, whatever the folders are called: {python, node, front}."""
    dirs = [d for pat in ("*", "apps/*", "packages/*", "services/*") for d in sorted(root.glob(pat))
            if d.is_dir() and not d.name.startswith(".") and d.name not in SKIP_DIRS]
    parts = {}
    for d in dirs:
        rel = d.relative_to(root).as_posix()
        if (d / "pyproject.toml").exists() or (d / "requirements.txt").exists():
            parts.setdefault("python", rel)
        elif (d / "package.json").exists():
            text = (d / "package.json").read_text(encoding="utf-8", errors="replace")
            if re.search(FRONT_RX, text):
                parts.setdefault("front", rel)
            elif re.search(r'"(express|fastify|koa|hono|@nestjs/core)"', text):
                parts.setdefault("node", rel)
    return parts


def detect_repo_domains(root):
    """Scope of an existing repo from its folders and dependency files (brownfield without requirements)."""
    blob = ""
    for m in (
        "package.json",
        "requirements.txt",
        "pyproject.toml",
        "frontend/package.json",
        "backend/requirements.txt",
        "backend/pyproject.toml",
    ):
        fp = root / m
        if fp.is_file():
            blob += fp.read_text(encoding="utf-8", errors="replace").lower() + "\n"
    dom = []
    if any((root / d).is_dir() for d in ("frontend", "client", "web")) or re.search(
        r'"(react|vue|next|@angular/core|svelte)"', blob
    ):
        dom.append("frontend")
    if any((root / d).is_dir() for d in ("backend", "server", "api")) or re.search(
        r"django|fastapi|flask|express|nestjs|spring|\"koa\"", blob
    ):
        dom.append("backend")
    if re.search(r"openai|anthropic|langchain|llama|transformers|chromadb|pinecone", blob):
        dom.append("genai")
    return dom


REQ_SUFFIXES = (".md", ".txt", ".rst", ".docx", ".pdf")


REQ_NAME_HINTS = (
    "requirement",
    "spec",
    "prd",
    "brd",
    "srs",
    "scope",
    "feature",
    "user-stor",
    "user_stor",
)


NOT_REQ_NAMES = (
    "readme",
    "license",
    "licence",
    "changelog",
    "contributing",
    "agents.md",
    "claude.md",
    "notice",
    "code_of_conduct",
    "security.md",
)


_DEP_LINE = re.compile(r"^[A-Za-z0-9_.\-]+(\[[\w,\-]+\])?\s*([<>=!~]=?[^#]*)?(#.*)?$")


def _is_dependency_list(path):
    """requirements.txt that lists pip packages is not a requirements document."""
    try:
        lines = [
            x.strip()
            for x in path.read_text(encoding="utf-8", errors="replace").splitlines()
            if x.strip() and not x.strip().startswith("#")
        ]
    except OSError:
        return False
    return bool(lines) and all(_DEP_LINE.match(x) or x.startswith("-") for x in lines)


def find_requirement_files(root):
    """Documents in the project root (and docs/) that may hold requirements, best guesses first. Never generated files."""
    found = []
    for folder in (
        root,
        *(root / d for d in ("docs", "doc", "document", "documents", "requirements")),
    ):
        if not folder.is_dir():
            continue
        for f in sorted(folder.iterdir()):
            low = f.name.lower()
            if not f.is_file() or f.suffix.lower() not in REQ_SUFFIXES:
                continue
            if any(low.startswith(n) or low == n for n in NOT_REQ_NAMES):
                continue
            if f.suffix.lower() in (".md", ".txt", ".rst"):
                head = f.read_text(encoding="utf-8", errors="replace")[:20000]
                if "<!-- sdlc:" in head or (low == "requirements.txt" and _is_dependency_list(f)):
                    continue
            found.append(f)
    found.sort(key=lambda f: (not any(h in f.name.lower() for h in REQ_NAME_HINTS), str(f).lower()))
    return found


def pick_requirement_file(root):
    """Interactive: offer the documents found in the folder, else ask for a path. Returns a path string or None."""
    cands = find_requirement_files(root)
    if cands:
        rels = [str(f.relative_to(root)) for f in cands]
        i = choose(
            "   Documents found in this folder - which holds the requirements?",
            rels + ["A different path", "None of these (type text or give them later)"],
            1,
        )
        if i < len(cands):
            return str(cands[i])
        if i == len(cands) + 1:
            return None
    while True:
        pth = ask("   Path to the requirement file or folder (empty to cancel)")
        if not pth:
            return None
        got = resolve_requirement_path(pth, root)
        if got:
            return got


def resolve_requirement_path(raw, root):
    """Turn what the user typed into a readable requirement file, checked now (not after all the questions):
    quotes stripped, relative to the project, a missing extension guessed, a folder offered as a list."""
    raw = raw.strip().strip("\"'")
    p = Path(raw).expanduser()
    if not p.is_absolute():
        # relative to where the command was run first, then to the project folder
        p = next(
            (
                c
                for c in (Path.cwd() / p, root / p)
                if c.exists() or any(c.with_name(c.name + s).is_file() for s in REQ_SUFFIXES)
            ),
            root / p,
        )
    if not p.exists():
        guess = [p.with_name(p.name + s) for s in REQ_SUFFIXES if p.with_name(p.name + s).is_file()]
        if not guess:
            print(f"   Not found: {p}. Check the name (extension included) and try again.")
            return None
        p = guess[0]
        print(f"   Using {p.name}")
    if p.is_dir():
        files = [
            f
            for f in sorted(p.iterdir())
            if f.is_file() and f.suffix.lower() in (*REQ_SUFFIXES, "")
        ]
        if not files:
            print(f"   {p} has no .md .txt .rst .docx .pdf files. Try another path.")
            return None
        if len(files) == 1:
            print(f"   Using {files[0].name}")
            return str(files[0])
        return str(files[choose("   Which file in that folder?", [f.name for f in files], 1)])
    if p.suffix.lower() not in REQ_SUFFIXES and p.suffix != "":
        print(
            f"   '{p.suffix}' is not supported. Use .md .txt .rst .docx .pdf (or save it as .txt)."
        )
        return None
    return str(p)


def ask_models(ask=ask):
    """The model questions: {role: model}. The recommendation is only a default; the user chooses."""
    use = ", ".join(f"{ROLE_LABEL[r]} {m}" for r, m in RECOMMENDED.items())
    while True:
        v = ask(f"\nUse the recommended models ({use})? y/n", "y").lower()
        if v in ("y", "yes"):
            return dict(RECOMMENDED)
        if v in ("n", "no"):
            break
    picks = {}
    for role, best in RECOMMENDED.items():
        options = [best, *(m for m in ("opus", "sonnet", "haiku") if m != best), "inherit", "other"]
        print(f"\nModel for {ROLE_LABEL[role]}?")
        for i, m in enumerate(options, 1):
            label = {"inherit": "same as my session", "other": "type another model id"}.get(m, m)
            print(f"  {i}) {label}{' (recommended)' if i == 1 else ''}")
        while role not in picks:
            v = ask("Choose", "1")
            if v.isdigit() and 1 <= int(v) <= len(options):
                v = options[int(v) - 1]
            if v == "other":
                v = ask("Model id")
                if not MODEL_ID.fullmatch(v):
                    print("  One word: letters, digits and . - _ : / (not starting with -).")
                    continue
            elif v not in options:
                print("  Enter a number from the list.")
                continue
            picks[role] = v
    return picks


def gather_models(ap, args, root, interactive, ask=ask):
    """Settle each role's model: a flag, else what the project already has, else ask, else inherit.

    Returns (models for workflow.json, models for the agent files, True when the user chose just now)."""
    given = {r: getattr(args, r).strip() for r in MODEL_ROLES if getattr(args, r).strip()}
    for role, model in given.items():
        if not MODEL_ID.fullmatch(model):
            ap.error(f"--{role}: a model id is one word of letters, digits and . - _ : / (not starting with -)")
    p = root / ".claude" / "workflow.json"
    try:
        cfg = json.loads((p.read_text(encoding="utf-8", errors="replace") if p.exists() else "") or "{}")
    except ValueError as exc:
        raise ValueError(f"{p} is not valid JSON ({exc}). Fix it and run again") from exc
    saved = cfg.get("models") if isinstance(cfg.get("models"), dict) else {}
    agents = {}
    for role, name in AGENT_OF.items():
        f = root / ".claude" / "agents" / f"{name}.md"
        m = re.search(r"^model:[ \t]*(.+)$", f.read_text(encoding="utf-8", errors="replace"), re.M) if f.exists() else None
        agents[role] = m.group(1).strip() if m else "inherit"
    picked = any(str(v or "inherit") != "inherit" for v in (*saved.values(), *agents.values()))
    if interactive and not (given or picked or cfg.get("modelsChosen")):
        given = ask_models(ask)
    record, files = dict(saved), {}
    for role in MODEL_ROLES:
        old, agent = str(saved.get(role) or "inherit"), agents.get(role, "inherit")
        if role in given:
            record[role] = agent = given[role]
        else:  # keep both as they are; only fill the one that still says inherit
            record[role] = agent if old == "inherit" else old
            if agent == "inherit" and MODEL_ID.fullmatch(old):
                agent = old
        files[role] = agent
    return record, files, bool(given)


def gather_py_tool(args, root, interactive, defaulted):
    """Resolve uv or pip: flag, else what the project already uses, else ask (default uv when installed)."""
    if args.py_tool or args.no_env or getattr(args, "domains_list", None) == ["frontend"]:
        return
    have = existing_py_tool(root, args.backend_dir)
    if have:
        args.py_tool = have
        return
    default = 1 if shutil.which("uv") else 2
    if interactive:
        label = "installed" if shutil.which("uv") else "NOT installed"
        i = choose(
            "\n4b. Python packaging tool? (only used if the project has a backend)",
            [f"uv - pyproject.toml + uv sync (uv {label})", "pip - requirements.txt + .venv"],
            default,
        )
        args.py_tool = ["uv", "pip"][i]
    else:
        args.py_tool = "uv" if default == 1 else "pip"
        defaulted.append(f"py-tool={args.py_tool} (use --py-tool uv|pip, or --no-env to skip)")


def gather_inputs(ap, args, root):  # noqa: C901 - linear intake questionnaire
    """Fill every missing setup detail: ask when interactive, otherwise default and report what was defaulted."""
    interactive = sys.stdin.isatty() and not args.yes
    defaulted = []
    have_reqs = bool(
        args.requirements
        or args.text
        or (root / ".ai-sdlc/source/requirements.extracted.md").exists()
    )
    if args.requirements:  # fail fast, before any question, with a clear reason
        args.requirements = resolve_requirement_path(args.requirements, root)
        if not args.requirements:
            ap.error("--requirements: no readable requirement file (see the message above)")
        have_reqs = True
    if interactive:
        print("Setup: a few questions (press Enter for the [default]).\n")
    # 1 mode
    if not args.mode:
        guess = "brownfield" if detect_existing_code(root) else "greenfield"
        if interactive:
            i = choose(
                "1. Where is this project?",
                [
                    "New project, starting from scratch (greenfield)",
                    "Existing project, adding the workflow to it (brownfield)",
                ],
                2 if guess == "brownfield" else 1,
            )
            args.mode = ["greenfield", "brownfield"][i]
        else:
            args.mode = guess
            defaulted.append(f"mode={guess} (use --mode greenfield|brownfield)")
    # 2 requirement source
    if not have_reqs and interactive:
        i = choose(
            "\n2. Requirements for the first work?",
            [
                "A file (md, txt, docx, pdf)",
                "Type or paste text",
                "Later (I will give them per module/feature)",
            ],
            3 if args.mode == "brownfield" else 1,
        )
        if i == 0:
            args.requirements = pick_requirement_file(root)
        elif i == 1:
            print("   Paste the requirements, then a line containing only END:")
            lines = []
            while True:
                try:
                    ln = input()
                except EOFError:
                    break
                if ln.strip() == "END":
                    break
                lines.append(ln)
            args.text = "\n".join(lines).strip() or None
    elif not have_reqs:
        found = [f.name for f in find_requirement_files(root)]
        hint = f"; documents found but not used: {', '.join(found[:5])}" if found else ""
        defaulted.append(
            "no requirements given (use --requirements FILE or --text TEXT; or supply them later with /roadmap)"
            + hint
        )
    # 3 scope
    if args.domains:
        doms = [d.strip().lower() for d in args.domains.split(",") if d.strip()]
        bad = set(doms) - {"frontend", "backend", "genai"}
        if bad:
            ap.error(f"--domains accepts frontend,backend,genai; got {', '.join(sorted(bad))}")
        args.domains_list = doms
    elif interactive:
        has_reqs_now = bool(args.requirements or args.text or have_reqs)
        i = choose(
            "\n3. What does this project need?", [x[0] for x in SCOPES], 6 if has_reqs_now else 3
        )
        args.domains_list = SCOPES[i][1]
    else:
        args.domains_list = None
        defaulted.append(
            "scope detected from the requirements (use --domains backend,frontend,genai)"
        )
    gather_ai_approach(ap, args, interactive, defaulted)
    gather_llm_gateway(ap, args, interactive, defaulted)
    gather_py_tool(args, root, interactive, defaulted)
    # 4 stack, 5 pace
    if interactive and not args.stack:
        args.stack = (
            ask(
                "\n4. Technologies to record (comma separated, e.g. React,FastAPI,PostgreSQL; Enter to skip)"
            )
            or None
        )
    if not args.advance and interactive:
        args.advance = ["auto", "manual"][
            choose(
                "\n5. How should the workflow move between steps?",
                ["auto - runs on, and stops for your approvals and questions", "manual - stops after every step"],
                1,
            )
        ]
    if interactive:
        print()
    return defaulted
