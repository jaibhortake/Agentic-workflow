"""Test and check harness, CI, git hooks and the Python and Node project skeleton."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import stacks

FILES = Path(__file__).resolve().parent / "files"

EXCL = "--extend-exclude .ai-sdlc"  # generated AI-SDLC tooling is not project code


def harness_config(h):
    steps = []
    back = h["back"]
    in_back = {} if back == "." else {"cwd": back}
    in_back_files = (
        []
        if back == "."
        else [
            f"{back}/pyproject.toml",
            f"{back}/requirements.txt",
            f"{back}/pytest.ini",
            f"{back}/tests",
        ]
    )
    py_when = {
        "anyExists": [
            "requirements.txt",
            "pyproject.toml",
            "pytest.ini",
            "setup.cfg",
            *in_back_files,
        ]
    }
    ruff_steps = 2 if h["use_ruff"] else 0
    if h["has_py"]:
        steps += [
            {
                "name": "ruff format",
                "component": "backend",
                "group": "format",
                **in_back,
                "cmd": f"{h['ruff']} format --check . {EXCL}",
                "fixCmd": f"{h['ruff']} format . {EXCL}",
                "when": py_when,
            },
            {
                "name": "ruff lint",
                "component": "backend",
                "group": "lint",
                **in_back,
                "cmd": f"{h['ruff']} check . {EXCL}",
                "when": py_when,
            },
            {
                "name": "backend tests",
                "component": "backend",
                "group": "test",
                "cmd": h["pytest"],
                **in_back,
                "quickCmd": f'{h["pytest"]} -m "not slow and not e2e" -q',
                "noTestsExit": [5],
                "when": py_when,
            },
        ][2 - ruff_steps :]
    if h["node_back"]:
        steps.append(
            {
                "name": "backend tests",
                "component": "backend",
                "group": "test",
                "type": "npm",
                "cwd": back,
                "script": "test",
                "quickScript": "test:quick",
                "when": {"exists": [f"{back}/package.json"]},
            }
        )
    if h["custom"]:
        steps += stacks.steps(h["custom"])
    if h["has_front"]:
        steps += [
            {
                "name": "typescript",
                "component": "frontend",
                "group": "types",
                "cwd": h["front"],
                "cmd": "npx tsc -b",
                "when": {"exists": [f"{h['front']}/tsconfig.json"]},
            },
            {
                "name": "frontend tests",
                "component": "frontend",
                "group": "test",
                "type": "npm",
                "cwd": h["front"],
                "script": "test",
                "quickScript": "test:quick",
                "when": {"exists": [f"{h['front']}/package.json"]},
            },
        ]
    if h["existing"]:
        steps += [
            {"name": f"lint ({d})", "component": part, "group": "lint", "type": "npm", "cwd": d, "script": "lint"}
            for d, part, on in ((back, "backend", h["node_back"]), (h["front"], "frontend", h["has_front"]))
            if on and '"lint"' in (h["root"] / d / "package.json").read_text(encoding="utf-8", errors="replace")
        ]
    steps += [
        {
            "name": "gitleaks (secrets in history)",
            "component": "repo",
            "group": "secrets",
            "cmd": "gitleaks git --redact --no-banner --verbose",
            "requires": "gitleaks",
            "installHint": "Install: https://github.com/gitleaks/gitleaks#installing",
            "when": {"exists": [".git"]},
        },
        {
            "name": "feature records",
            "component": "repo",
            "group": "docs",
            "cmd": "@PYTHON@ .ai-sdlc/sdlc.py validate",
            "when": {"exists": [".ai-sdlc/sdlc.py"]},
        },
    ]
    return {
        "version": 1,
        "_help": "Edit steps freely. when.exists = all paths must exist; when.anyExists = at least one. "
        "requireTests=false lets a project with no tests yet pass with a loud WARNING; set true once tests exist.",
        "requireTests": False,
        "steps": steps,
    }


def package_scripts(h):
    r = "node scripts/harness.mjs"
    sc = {
        "test": f"{r} test --mode full",
        "test:quick": f"{r} test --mode quick",
        "test:backend": f"{r} test --mode full --only backend",
        "test:frontend": f"{r} test --mode full --only frontend",
        "check:backend": f"{r} check --mode full --only backend",
        "check:frontend": f"{r} check --mode full --only frontend",
        "check:repo": f"{r} check --mode full --only repo",
        "check": f"{r} check --mode full",
        "check:quick": f"{r} check --mode quick",
        "check:format": f"{r} format",
        "check:lint": f"{r} lint",
        "check:types": f"{r} types",
        "check:secrets": f"{r} secrets",
        "check:docs": f"{r} docs",
        "format": f"{r} format --fix",
        "harness:plan": f"{r} plan",
    }
    if h["has_py"] and h["back"] != ".":
        sc["setup:backend"] = "python scripts/setup_backend.py"
    return sc


def merge_package_json(root, name, scripts, out):
    p = root / "package.json"
    existed = p.exists()
    try:
        data = json.loads(p.read_text(encoding="utf-8")) if existed else {}
    except json.JSONDecodeError:
        print("WARNING: package.json is not valid JSON; npm scripts not added.")
        return []
    if not existed:
        data = {
            "name": re.sub(r"[^a-z0-9._-]+", "-", name.lower()).strip("-") or "project",
            "private": True,
            "version": "0.1.0",
        }
    sc, kept = data.setdefault("scripts", {}), []
    for k, v in scripts.items():
        cur = sc.get(k)
        if cur is None or (k == "test" and "no test specified" in cur) or cur == v:
            sc[k] = v
        else:
            sc[f"harness:{k}"] = v
            kept.append(k)
    text = json.dumps(data, indent=2) + "\n"
    if existed and p.read_text(encoding="utf-8").replace("\r\n", "\n") == text:
        out.kept.append("package.json")
    else:
        p.write_bytes(text.encode("utf-8"))
        (out.updated if existed else out.created).append("package.json")
    return kept


def add_frontend_quick_script(root, front, out):
    p = root / front / "package.json"
    if not p.exists():
        return
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return
    sc = data.setdefault("scripts", {})
    t = sc.get("test", "")
    if "test:quick" in sc or not t:
        return
    if "vitest" in t:
        sc["test:quick"] = 'vitest run --exclude "**/e2e/**" --exclude "**/*.e2e.*"'
    elif "jest" in t:
        sc["test:quick"] = "jest --testPathIgnorePatterns e2e"
    else:
        return
    p.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    out.updated.append(f"{front}/package.json")


RUFF_TOML = """# Lint profile (SonarQube-style rules: complexity, size, print, broad excepts). Tighten as the project matures.
line-length = 100
extend-exclude = [".ai-sdlc"]

[lint]
select = ["E", "F", "I", "B", "C90", "T20", "BLE"]

[lint.mccabe]
max-complexity = 15
"""


RUFF_GATEWAY_EXTRA = """
# LiteLLM is the only way to call a model: provider SDKs may be imported only in the gateway module.
[lint.flake8-tidy-imports.banned-api]
"openai".msg = "Call models through app/shared/llm.py (the LiteLLM gateway)."
"anthropic".msg = "Call models through app/shared/llm.py (the LiteLLM gateway)."
"google.generativeai".msg = "Call models through app/shared/llm.py (the LiteLLM gateway)."
"google.genai".msg = "Call models through app/shared/llm.py (the LiteLLM gateway)."

[lint.per-file-ignores]
"app/shared/llm.py" = ["TID251"]
"""


LLM_GATEWAY_PY = (
    '"""The only module that calls a model provider (LiteLLM). Import `complete` from here."""\n\n'
    "from litellm import completion\n\n\n"
    "def complete(model: str, messages: list[dict], timeout: float = 60, **kwargs):\n"
    "    return completion(model=model, messages=messages, timeout=timeout, **kwargs)\n"
)


PYTEST_INI = """[pytest]
markers =
    slow: slow test, excluded from `npm run test:quick`
    e2e: end-to-end test, excluded from `npm run test:quick`
"""


PYTEST_INI_BACKEND = """[pytest]
pythonpath = .
testpaths = tests
markers =
    slow: slow test, excluded from `npm run test:quick`
    e2e: end-to-end test, excluded from `npm run test:quick`
"""


GITIGNORE = (
    "node_modules/\n.venv/\n__pycache__/\n.pytest_cache/\n.ruff_cache/\n.env\ndist/\ncoverage/\n"
)


def lefthook_yml(h):
    # Git hooks run outside the check runner, so they put the project's own .venv first themselves.
    venv = "" if h["runner"] == "uv" else 'PATH="$PWD/.venv/Scripts:$PWD/.venv/bin:$PATH" '
    ruff = venv + h["ruff"]
    py_jobs = ""
    rt = "" if h["back"] == "." else f'\n            root: "{h["back"]}/"'
    if h["use_ruff"]:
        py_jobs = f"""
    - name: format
      group:
        parallel: true
        jobs:
          - name: ruff format
            glob: "*.py"{rt}
            run: {ruff} format --force-exclude {EXCL} {{staged_files}}
            stage_fixed: true
"""
    check_py = (
        f"""          - name: ruff check
            glob: "*.py"{rt}
            run: {ruff} check --force-exclude {EXCL} {{staged_files}}

"""
        if h["use_ruff"]
        else ""
    )
    check_ts = (
        """          - name: frontend types
            run: node scripts/harness.mjs types

"""
        if h["has_front"]
        else ""
    )
    return f"""# Git hooks. Installed by `python setup_ai_sdlc.py --one-click` or manually: npm install -D lefthook && npx lefthook install
# Skip once with: LEFTHOOK=0 git commit ...   (CI still runs everything.)
#
# Before each commit: format staged files, lint, types, secrets and the feature records.
# Before each push: the quick test mode. The full suite + all checks run in CI on every push.

pre-commit:
  piped: true
  jobs:{py_jobs}
    - name: check
      group:
        parallel: true
        jobs:
{check_py}{check_ts}          - name: feature records
            run: node scripts/harness.mjs docs

          - name: secrets
            run: >-
              if ! command -v gitleaks > /dev/null; then
              echo "The secrets check needs gitleaks. Install it from https://github.com/gitleaks/gitleaks#installing and try again.";
              exit 1; fi;
              gitleaks git --pre-commit --staged --redact --no-banner --verbose

pre-push:
  jobs:
    - name: quick tests
      run: node scripts/harness.mjs test --mode quick
"""


GITLEAKS_VERSION = "8.30.1"


GITLEAKS_SHA = "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"


def ci_yml(h):
    services = ""
    if h["postgres"]:
        image = "pgvector/pgvector:pg16" if h["pgvector"] else "postgres:16"
        services = f"""
    services:
      postgres:
        image: {image}
        env:
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: app_test
        ports:
          - 5432:5432
        options: >-
          --health-cmd "pg_isready -U postgres"
          --health-interval 5s
          --health-timeout 5s
          --health-retries 10

    env:
      DATABASE_URL: postgresql://postgres:postgres@localhost:5432/app_test
      DB_HOST: localhost
      DB_PORT: 5432
      DB_USER: postgres
      DB_PASSWORD: postgres
      DB_NAME: app_test
"""
    cache = ""
    if h["front_lock"] and h["has_front"]:
        cache = f"\n          cache: npm\n          cache-dependency-path: {h['front']}/package-lock.json"
    if h["runner"] == "uv":
        py_setup = "      - uses: astral-sh/setup-uv@v10.4.2\n"
        py_install = """      - name: Install the backend packages
        run: |
          uv venv
          if [ -f requirements.txt ]; then uv pip install -r requirements.txt
          elif [ -f pyproject.toml ]; then uv pip install -e .
          fi
          uv pip install pytest ruff
"""
    else:
        py_setup = '      - uses: actions/setup-python@v5\n        with:\n          python-version: "3.12"\n'
        py_install = """      - name: Install the backend packages
        run: |
          python -m pip install --upgrade pip
          if [ -f requirements.txt ]; then python -m pip install -r requirements.txt
          elif [ -f pyproject.toml ]; then python -m pip install -e .
          fi
          python -m pip install pytest ruff
"""
    if not h["has_py"]:
        py_setup = py_install = ""
    elif h["back"] != ".":
        py_install = py_install.replace(
            "        run: |", f"        working-directory: {h['back']}\n        run: |"
        )
    fe_install = "".join(
        f"""      - name: Install the {d} packages
        run: |
          if [ -f {d}/package-lock.json ]; then (cd {d} && npm ci)
          elif [ -f {d}/package.json ]; then (cd {d} && npm install)
          fi
"""
        for d in h["node_dirs"]
    )
    custom_setup = h["custom"]["ci"] if h["custom"] else ""

    def job(name, comment, cmd, py=True, fe=True, cond=""):
        svc = services if py else ""
        pyi = py_setup + py_install if py else ""
        fei = fe_install if fe else ""
        return f"""
  # {comment}
  {name}:
{cond}    runs-on: ubuntu-latest
    timeout-minutes: 45
{svc}
    steps:
      - uses: actions/checkout@v7
        with:
          # Every commit, so gitleaks can read the whole history.
          fetch-depth: 0

      # Before anything else, so a leaked secret fails the run straight away.
      # Pinned version + SHA256; update both deliberately.
      - name: Install gitleaks
        env:
          VERSION: {GITLEAKS_VERSION}
          SHA256: {GITLEAKS_SHA}
        run: |
          mkdir -p "$RUNNER_TEMP/gitleaks"
          cd "$RUNNER_TEMP/gitleaks"
          curl -fsSL -o gitleaks.tar.gz \\
            "https://github.com/gitleaks/gitleaks/releases/download/v${{VERSION}}/gitleaks_${{VERSION}}_linux_x64.tar.gz"
          echo "${{SHA256}}  gitleaks.tar.gz" | sha256sum --check --strict
          tar -xzf gitleaks.tar.gz gitleaks
          echo "$RUNNER_TEMP/gitleaks" >> "$GITHUB_PATH"

      - name: Look for secrets in every commit
        run: gitleaks git --redact --no-banner --verbose

      - uses: actions/setup-node@v7
        with:
          node-version: 24{cache}

{custom_setup}{pyi}{fei}
      - name: {cmd}
        run: {cmd}
"""

    sonar = (
        """
  # Authoritative quality gate. Skipped (run stays green) until SONAR_TOKEN (secret) and
  # SONAR_HOST_URL (variable) exist under Settings > Secrets and variables > Actions.
  sonarqube:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    env:
      SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
      SONAR_HOST_URL: ${{ vars.SONAR_HOST_URL }}
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0
      - name: SonarQube scan
        if: ${{ env.SONAR_TOKEN != '' && env.SONAR_HOST_URL != '' }}
        uses: SonarSource/sonarqube-scan-action@v8.5.1
        with:
          args: -Dsonar.qualitygate.wait=true
"""
        if h["sonar"]
        else ""
    )

    head = """# CI: on every push and pull request, look for secrets first, then run the harness.
#   quick = `npm run check:quick`  (format, lint, types, secrets, docs gates, FAST tests only)
#   check = `npm run check`        (the same checks + ALL tests incl. slow/e2e) - the authoritative gate
# Both run in parallel. Same commands you run locally; the logic lives in scripts/harness.mjs + .ai-sdlc/harness.json.
# Let Dependabot bump the action versions below.
# Tests that call a live model or external service must be mocked or marked `slow`/`e2e`.

name: CI

on:
  push:
    branches: ["**"]
  pull_request:

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

permissions:
  contents: read

jobs:"""
    if h["has_py"] and h["has_front"] and h["back"] != ".":
        return head_split(h) + split_jobs(job, h) + sonar
    return (
        head
        + job("check", "Full gate: every check and every test.", "node scripts/harness.mjs check --mode full")
        + job("quick", "Quick gate: fast signal, no slow/e2e tests.", "node scripts/harness.mjs check --mode quick")
        + sonar
    )


CHANGES_JOB = """
  # Which part changed? Backend and frontend are independent: an unchanged part is skipped (a skipped
  # job counts as passing for required checks). Shared files (harness, package.json, workflows) run both.
  changes:
    runs-on: ubuntu-latest
    outputs:
      backend: ${{ steps.f.outputs.backend }}
      frontend: ${{ steps.f.outputs.frontend }}
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0
      - id: f
        run: |
          if [ "${{ github.event_name }}" = "pull_request" ]; then base="origin/${{ github.base_ref }}"; else base="${{ github.event.before }}"; fi
          files=$(git diff --name-only "$base" HEAD 2>/dev/null || true)
          if [ -z "$files" ]; then BACK=true; FRONT=true; else
            shared='^(scripts/|package.json|package-lock.json|.ai-sdlc/harness.json|.github/workflows/)'
            BACK=false; FRONT=false
            echo "$files" | grep -qE '^BACKDIR/' && BACK=true
            echo "$files" | grep -qE '^FRONTDIR/' && FRONT=true
            echo "$files" | grep -qE "$shared" && BACK=true && FRONT=true
          fi
          echo "backend=$BACK" >> "$GITHUB_OUTPUT"
          echo "frontend=$FRONT" >> "$GITHUB_OUTPUT"
"""


def head_split(h):
    return """# CI, one job per independent part. Same commands you run locally; logic is in scripts/harness.mjs + .ai-sdlc/harness.json.
#   repo     = secrets + feature records (always)      -> npm run check:repo
#   backend  = format, lint, ALL backend tests (only when BACKDIR/ changed)   -> npm run check:backend
#   frontend = types, ALL frontend tests (only when FRONTDIR/ changed)        -> npm run check:frontend
# Make repo, backend and frontend required status checks (a skipped part passes).
# Let Dependabot bump the action versions below.
# Tests that call a live model or external service must be mocked or marked `slow`/`e2e`.

name: CI

on:
  push:
    branches: ["**"]
  pull_request:

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

permissions:
  contents: read

jobs:""" + CHANGES_JOB.replace("BACKDIR", h["back"]).replace("FRONTDIR", h["front"])


def split_jobs(job, h):
    need = "    needs: changes\n    if: needs.changes.outputs.{k} == 'true'\n"
    return (
        job(
            "repo",
            "Always: secrets in history and the documentation gates.",
            "npm run check:repo",
            py=False,
            fe=False,
        )
        + job(
            "backend",
            "Backend only.",
            "npm run check:backend",
            fe=False,
            cond=need.format(k="backend"),
        )
        + job(
            "frontend",
            "Frontend only.",
            "npm run check:frontend",
            py=False,
            cond=need.format(k="frontend"),
        )
    )


def sonar_props(name):
    key = re.sub(r"[^A-Za-z0-9_.:-]+", "-", name)
    return (
        f"sonar.projectKey={key}\nsonar.projectName={name}\nsonar.sources=.\n"
        "sonar.exclusions=**/node_modules/**,**/.venv/**,**/dist/**,**/coverage/**,**/__pycache__/**\n"
        "sonar.tests=.\nsonar.test.inclusions=**/tests/**,**/*.test.*,**/*.spec.*\n"
    )


def git_setup(root, url, notes):
    if not shutil.which("git"):
        notes.append("git not found: git init skipped. The review gates need git to see what changed.")
        return
    if not (root / ".git").exists():
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=False)
        notes.append("git init done.")
    if not url:
        return
    has = subprocess.run(["git", "remote", "get-url", "origin"], cwd=root, capture_output=True, text=True)
    if has.returncode == 0:
        notes.append(f"git origin already set ({has.stdout.strip()}); left unchanged.")
    else:
        subprocess.run(["git", "remote", "add", "origin", url], cwd=root, check=False)
        notes.append(f"git origin set to {url}.")


def one_click_install(root, notes):
    """npm install -D lefthook, lefthook install, show the harness plan. Only runs on --one-click."""
    sh = sys.platform == "win32"

    def run(cmd):
        return subprocess.run(cmd, cwd=root, shell=sh, check=False).returncode

    if not shutil.which("npm"):
        notes.append(
            "npm not found: lefthook not installed (install Node.js, then: npm install -D lefthook && npx lefthook install)."
        )
        return
    if run("npm install -D lefthook") != 0:
        notes.append("`npm install -D lefthook` failed; run it manually.")
        return
    if (root / ".git").exists():
        notes.append(
            "lefthook hooks installed."
            if run("npx lefthook install") == 0
            else "`npx lefthook install` failed; run it manually."
        )
    else:
        notes.append("Not a git repo: run `npx lefthook install` after git init.")
    if not shutil.which("gitleaks"):
        notes.append(
            "gitleaks is not installed: `npm run check` and the commit hook will FAIL until you install it (https://github.com/gitleaks/gitleaks#installing)."
        )
    print("\nHarness plan for this machine:")
    run("node scripts/harness.mjs plan")


def py_dir(root, back="backend"):
    """Where the Python manifest, tool config and venv live: the backend folder (default),
    or the project root for an existing project that already keeps pyproject/requirements there."""
    if (root / back).is_dir():
        return back
    if (root / "pyproject.toml").exists() or (root / "requirements.txt").exists():
        return "."
    return back


def existing_py_tool(root, back="backend"):
    base = root / py_dir(root, back)
    pp = base / "pyproject.toml"
    if (base / "uv.lock").exists() or (
        pp.exists() and "[tool.uv" in pp.read_text(encoding="utf-8", errors="replace")
    ):
        return "uv"
    if (base / "requirements.txt").exists() or (base / "Pipfile").exists():
        return "pip"
    if pp.exists():
        return "uv" if shutil.which("uv") else "pip"
    return None


PY_DEPS = {
    "FastAPI": ["fastapi", "uvicorn"],
    "Django": ["django"],
    "Flask": ["flask"],
    "PostgreSQL": ["psycopg[binary]"],
    "SQLAlchemy": ["sqlalchemy"],
    "RAG": ["chromadb"],
}


def _run(cmd, root, notes, what, timeout=600):
    try:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        notes.append(f"{what} failed ({exc}); run it manually: {' '.join(cmd)}")
        return False
    if r.returncode != 0:
        notes.append(
            f"{what} failed (exit {r.returncode}); run it manually: {' '.join(cmd)}  -> {(r.stderr or r.stdout).strip()[-200:]}"
        )
        return False
    return True


def setup_python_env(root, args, stack, out, notes):
    """Create the Python manifest in the backend folder if missing (never overwrite) and its virtual environment."""
    rel = py_dir(root, args.backend_dir)
    base = root / rel
    pre = "" if rel == "." else rel + "/"
    base.mkdir(parents=True, exist_ok=True)
    if rel != "." and (root / ".venv").exists():
        notes.append(
            f"A .venv exists in the project root but the Python environment lives in {rel}/.venv. Run `deactivate`, delete the root .venv, and work from {rel}: `cd {rel}`, `uv sync` once, then `uv run pytest` (no activation needed)."
        )
    tool = args.py_tool or ("uv" if shutil.which("uv") else "pip")
    args.py_tool = tool
    deps = sorted(
        {d for s in stack for d in PY_DEPS.get(s, [])}
        | ({"litellm"} if getattr(args, "llm_gateway", None) == "litellm" else set())
    )
    slug = re.sub(r"[^a-z0-9]+", "-", root.name.lower()).strip("-") or "app"
    if tool == "uv":
        if not (base / "pyproject.toml").exists():
            dep_lines = "".join(f'  "{d}",\n' for d in deps)
            out.write(
                f"{pre}pyproject.toml",
                f'[project]\nname = "{slug}-backend"\nversion = "0.1.0"\nrequires-python = ">=3.10"\n'
                f'dependencies = [\n{dep_lines}]\n\n[dependency-groups]\ndev = ["pytest", "ruff"]\n',
            )
        if args.no_env:
            notes.append(
                "Environment not created (--no-env): run `npm run setup:backend` when ready."
            )
            return
        if not shutil.which("uv"):
            notes.append(
                f"uv is not installed (https://docs.astral.sh/uv/): install it, then run `uv sync` in {rel}"
            )
            return
        if not (base / "uv.lock").exists() or not (base / ".venv").exists():
            _run(["uv", "sync"], base, notes, "uv sync")
        notes.append(
            f"Python environment: `uv sync` done in {rel}. Work from that folder (`cd {rel}`) and run tools with `uv run pytest` / `uv run ruff check .`: no activation needed. Do not create a second .venv in the project root. If you ever need to recreate it, run `npm run setup:backend` from the project root."
        )
        return
    if not (base / "requirements.txt").exists():
        out.write(f"{pre}requirements.txt", "".join(f"{d}\n" for d in deps + ["pytest", "ruff"]))
    if args.no_env:
        notes.append("Environment not created (--no-env): run `npm run setup:backend` when ready.")
        return
    venv = base / ".venv"
    if not venv.exists() and not _run(
        [sys.executable, "-m", "venv", ".venv"], base, notes, "venv creation"
    ):
        return
    py = venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if _run(
        [str(py), "-m", "pip", "install", "-r", "requirements.txt"], base, notes, "pip install"
    ):
        act = (
            rf"{rel}\.venv\Scripts\activate"
            if sys.platform == "win32"
            else f"source {rel}/.venv/bin/activate"
        )
        notes.append(
            f"Python environment: {rel}/.venv created and requirements installed; activate with `{act}`"
        )


BACKEND_MAIN = (
    "# Backend entry point: create and run the app here (framework per docs/project/techstack.md).\n"
    "# Keep this file to wiring only; business code lives in app/features/<feature>/.\n"
)


BACKEND_README = """# Backend

Everything for the backend lives in this folder: code, tests, packaging, tool config and the virtual environment.

```
main.py            entry point (wiring only)
app/
  shared/          code used by two or more features (db, security, errors, logging)
  features/
    <feature>/     one folder per feature (see .claude/rules/project-structure.md)
tests/
  features/<feature>/   tests mirror the feature folders
```

Commands (run from this folder, or use `npm run check` / `npm run test` at the project root):
- Install: see `pyproject.toml` (uv) or `requirements.txt` (pip)
- Tests: `pytest`   Lint/format: `ruff check .` and `ruff format .`
"""


FRONTEND_README = """# Frontend

Everything for the UI lives in this folder: code, tests, packaging and tool config.

```
src/
  app/             routing, providers, app shell
  shared/          UI kit, API client, helpers used by two or more features
  features/
    <feature>/     one folder per feature (see .claude/rules/project-structure.md)
```

Add the framework per `docs/project/techstack.md` (once the stack is confirmed), then keep the `test` and `test:quick` scripts in `package.json`.
"""


def write_layout(out, root, args, domains):
    """Skeleton for a new project: one backend folder and one frontend folder, each self-contained, feature folders inside.
    Skipped for a part whose folder already holds code, so existing projects are never reshaped."""
    back, front = args.backend_dir, args.frontend_dir
    slug = re.sub(r"[^a-z0-9]+", "-", root.name.lower()).strip("-") or "app"
    env = "# Copy to .env (never commit .env). Fill in real values locally.\n"
    if args.node_back and not (root / back / "package.json").exists():
        pkg = {"name": f"{slug}-backend", "private": True, "version": "0.1.0", "scripts": {}}
        out.write(f"{back}/package.json", json.dumps(pkg, indent=2), keep_always=True)
        for d in ("src/shared", "src/features", "tests/features"):
            out.write(f"{back}/{d}/.gitkeep", "", keep_always=True)
        out.write(f"{back}/.env.example", env, keep_always=True)
    if args.has_py and py_dir(root, back) == back:
        b = root / back
        if not (b / "app").exists() and not (b / "src").exists():
            out.write(f"{back}/main.py", BACKEND_MAIN, keep_always=True)
            for f in (
                "app/__init__.py",
                "app/shared/__init__.py",
                "app/features/__init__.py",
                "tests/__init__.py",
                "tests/features/__init__.py",
            ):
                out.write(f"{back}/{f}", "", keep_always=True)
            if getattr(args, "llm_gateway", None) == "litellm":
                out.write(f"{back}/app/shared/llm.py", LLM_GATEWAY_PY, keep_always=True)
            out.write(f"{back}/README.md", BACKEND_README, keep_always=True)
            out.write(f"{back}/.env.example", env + "DATABASE_URL=\n", keep_always=True)
    if args.has_front and not (root / front / "src").exists():
        pkg = {"name": f"{slug}-frontend", "private": True, "version": "0.1.0", "scripts": {}}
        out.write(f"{front}/package.json", json.dumps(pkg, indent=2), keep_always=True)
        for d in ("src/app", "src/shared", "src/features"):
            out.write(f"{front}/{d}/.gitkeep", "", keep_always=True)
        out.write(f"{front}/README.md", FRONTEND_README, keep_always=True)
        out.write(f"{front}/.env.example", env + "VITE_API_URL=\n", keep_always=True)


def ignore_venv(root):
    gi = root / ".gitignore"
    cur = gi.read_text(encoding="utf-8") if gi.exists() else ""
    if ".venv" not in cur:
        gi.write_text(cur.rstrip("\n") + ("\n" if cur else "") + ".venv/\n", encoding="utf-8")


def write_python_configs(out, root, rel=".", gateway=None):
    base = root / rel
    pre = "" if rel == "." else rel + "/"
    pp = (
        (base / "pyproject.toml").read_text(encoding="utf-8", errors="replace")
        if (base / "pyproject.toml").exists()
        else ""
    )
    if not ((base / "ruff.toml").exists() or (base / ".ruff.toml").exists() or "[tool.ruff" in pp):
        toml = RUFF_TOML
        if gateway == "litellm":
            toml = toml.replace('"BLE"]', '"BLE", "TID"]') + RUFF_GATEWAY_EXTRA
        out.write(f"{pre}ruff.toml", toml)
    if not (
        (base / "pytest.ini").exists()
        or "[tool.pytest" in pp
        or (base / "setup.cfg").exists()
        or (base / "tox.ini").exists()
    ):
        out.write(f"{pre}pytest.ini", PYTEST_INI if rel == "." else PYTEST_INI_BACKEND)


def uses_ruff(root, back):
    """An existing project is linted with ruff only if it already uses it."""
    names = ("ruff.toml", ".ruff.toml", "pyproject.toml", "requirements.txt", "requirements-dev.txt", ".pre-commit-config.yaml")
    return any("ruff" in n or "ruff" in (d / n).read_text(encoding="utf-8", errors="replace")
               for d in {root, root / back} for n in names if (d / n).exists())


def write_harness(out, root, args, stack, custom, notes):
    runner = args.py_runner
    if runner == "auto":
        runner = "uv" if args.py_tool == "uv" else "python"
    back, front = py_dir(root, args.backend_dir) if args.has_py else args.backend_dir, args.frontend_dir
    h = dict(
        back=back,
        front=front,
        root=root,
        existing=args.existing,
        use_ruff=args.has_py and (not args.existing or uses_ruff(root, back)),
        has_py=args.has_py,
        has_front=args.has_front,
        node_back=args.node_back,
        node_dirs=[d for d, on in ((back, args.node_back), (front, args.has_front)) if on]
        + (["."] if custom and custom["name"] == "Node.js" else []),
        custom=custom,
        runner=runner,
        ruff="uv run --with ruff ruff" if runner == "uv" else "python -m ruff",
        pytest="uv run --with pytest python -m pytest" if runner == "uv" else "python -m pytest",
        postgres="PostgreSQL" in stack,
        pgvector="RAG" in stack,
        front_lock=(root / front / "package-lock.json").exists(),
        sonar=not args.no_sonar,
    )
    out.write("scripts/harness.mjs", (FILES / "harness.mjs").read_text(encoding="utf-8"))
    if h["has_py"] and back != ".":
        text = (FILES / "setup_backend.py").read_text(encoding="utf-8")
        out.write("scripts/setup_backend.py", text.replace("BACKDIR", back))
    out.write(".ai-sdlc/harness.json", json.dumps(harness_config(h), indent=2))
    kept = merge_package_json(root, root.name, package_scripts(h), out)
    if kept:
        notes.append(
            "package.json already had these scripts, so yours were kept and ours were added as harness:<name>: " + ", ".join(kept)
        )
    if h["has_front"] and not args.existing:
        add_frontend_quick_script(root, front, out)
    for name, content, line in (("lefthook.yml", lefthook_yml(h), "node scripts/harness.mjs test --mode quick"),
                                (".github/workflows/ci.yml", ci_yml(h), "node scripts/harness.mjs check --mode full")):
        out.write(name, content)
        # One we generated, or one that already runs the checks, names scripts/harness.mjs.
        if name in out.kept and "scripts/harness.mjs" not in (root / name).read_text(encoding="utf-8", errors="replace"):
            notes.append(f"Your {name} was kept. Add this line to it so it runs the checks: {line}")
    out.write("docs/harness.md", (FILES / "harness.md").read_text(encoding="utf-8"))
    if h["sonar"]:
        out.write("sonar-project.properties", sonar_props(root.name))
    if h["has_py"] and not args.existing:
        write_python_configs(out, root, back, args.llm_gateway)
