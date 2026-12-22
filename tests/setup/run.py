#!/usr/bin/env python3
"""Basic checks of setup_ai_sdlc.py and sdlc.py in temporary projects. Usage: python tests/setup/run.py"""
import contextlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BASE = Path(tempfile.mkdtemp())
fails, count = [], 0
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}


def ok(cond, what):
    global count
    count += 1
    if not cond:
        fails.append(what)
        print("FAIL", what)


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", env=ENV, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout + r.stderr


def setup(d, *a):
    return run([sys.executable, str(REPO / "setup_ai_sdlc.py"), str(d), *a], BASE)


def git(d, *a):
    return run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], d)


def project(name, files=None):
    d = BASE / name
    d.mkdir()
    for k, v in (files or {}).items():
        (d / k).parent.mkdir(parents=True, exist_ok=True)
        (d / k).write_text(v, encoding="utf-8")
    return d


def snapshot(d):
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob("*") if p.is_file() and ".git/" not in p.as_posix() and "__pycache__" not in p.parts}


# 1. a new Python + React project, twice
req = BASE / "req.md"
req.write_text("# App\n## Login\n- Users must be able to log in\n## Reports\n- Users can export a report\nUse React and FastAPI.\n", encoding="utf-8")
new = project("new")
code, out = setup(new, "--requirements", str(req), "--yes", "--no-env", "--git-init")
ok(code == 0, "new project: " + out[-400:])
before = snapshot(new)
code, out = setup(new, "--yes", "--no-env")
after = snapshot(new)
ok(code == 0 and before == after, f"second run changed: {[k for k in after if before.get(k) != after[k]] + [k for k in before if k not in after]} {out[-300:]}")
ok(setup(new, "--verify")[0] == 0, "verify new project")
ok(run(["node", "scripts/harness.mjs", "plan"], new)[0] == 0, "harness plan")
sdlc = [sys.executable, ".ai-sdlc/sdlc.py"]
ok("/setup-project" in run([*sdlc, "next"], new)[1], "next names /setup-project")

# 1b. setup is owed until setup-done says otherwise; work without a plan records nothing
(new / "CLAUDE.md").write_text("## Gotchas\n- never leave a TODO in a commit\n", encoding="utf-8")
ok(run([*sdlc, "setup-done"], new)[0] == 0 and (new / ".ai-sdlc/state/.setup-done").exists(), "setup-done writes the marker")
marker = (new / ".ai-sdlc/state/.setup-done").read_bytes()
ok("/setup-project" not in run([*sdlc, "next"], new)[1], "a TODO line does not bring setup back")
ok(setup(new, "--yes", "--no-env")[0] == 0 and (new / ".ai-sdlc/state/.setup-done").read_bytes() == marker, "a re-run keeps the marker")
for g in ("review", "verify"):
    code, out = run([*sdlc, "record", g, "--evidence", "x"], new)
    ok(code == 0 and "nothing to record" in out, "record without a plan: " + out)

# 1c. a decision nobody planned, refused plans, and a halt that was amended
half = project("half", {"CLAUDE.md": "My notes\n"})
ok(setup(half, "--yes", "--no-env", "--git-init")[0] == 0, "half setup")
ok("/setup-project" in run([*sdlc, "next"], half)[1], "a CLAUDE.md of their own does not skip setup")
run([*sdlc, "setup-done"], half)
for name, body in (("2026-01-01-old.md", "# Old\n"), ("2026-02-01-new.md", "# New\n"), ("2026-03-01-no.md", "# No\nStatus: dropped\n")):
    (half / "docs/decisions" / name).write_text(body, encoding="utf-8")
ok("/write-plan docs/decisions/2026-02-01-new.md" in run([*sdlc, "next"], half)[1], "next resumes the newest unplanned decision")
draft = half / "docs/plans/new/p.md"
head = "# Plan: P\nDecision doc: 2026-02-01-new.md and 2026-01-01-old.md\n\n"
for body, what in (("### Phase 2: b\n\n### Phase 1: a\n", "out of order"), ("### Phase 1: a\n\n### Phase 1: b\n", "repeated"),
                   ("- Open question: which database?\n\n### Phase 1: a\n", "open question")):
    draft.write_text(head + body, encoding="utf-8")
    ok(run([*sdlc, "approve", "p.md", "--words", "ok"], half)[0] != 0, "approve refuses: " + what)
draft.write_text(head + "```\nOpen question: quoted\n### Phase 1: quoted\n```\n### Phase 1: a\n", encoding="utf-8")
ok(run([*sdlc, "approve", "p.md", "--words", "ok"], half)[0] == 0, "approve ignores fenced text")
ok("amend" in run([*sdlc, "phase", "1", "halt", "--evidence", "no such table"], half)[1], "a halt asks for an amendment")
plan = half / "docs/plans/active/p.md"
plan.write_text(plan.read_text(encoding="utf-8") + "\n## Amendment Log\n### A1\n", encoding="utf-8")
ok("/build-phase docs/plans/active/p.md 1" in run([*sdlc, "next"], half)[1], "an amended plan goes back to the build")
ok("/write-plan" not in run([*sdlc, "next"], half)[1], "planned decisions are not offered again")

# 1d. models: flags reach both places, a re-run keeps them, --yes alone leaves inherit
def chosen_models(d):
    cfg = json.loads((d / ".claude/workflow.json").read_text(encoding="utf-8"))
    lines = [re.search(r"^model: (.+)$", (d / f".claude/agents/{a}.md").read_text(encoding="utf-8"), re.M).group(1)
             for a in ("builder", "reviewer", "explorer")]
    return cfg, lines


cfg, lines = chosen_models(half)
ok(set(cfg["models"].values()) == {"inherit"} and set(lines) == {"inherit"} and "modelsChosen" not in cfg, "--yes leaves inherit")
ok(setup(half, "--yes", "--no-env", "--plan", "opus", "--build", "sonnet", "--explore", "haiku")[0] == 0, "model flags")
want = ({"plan": "opus", "build": "sonnet", "review": "inherit", "explore": "haiku"}, ["sonnet", "inherit", "haiku"])
cfg, lines = chosen_models(half)
ok((cfg["models"], lines) == want and cfg["modelsChosen"] is True, f"flags are written to both places: {cfg['models']} {lines}")
ok(setup(half, "--yes", "--no-env")[0] == 0 and (chosen_models(half)[0]["models"], chosen_models(half)[1]) == want, "a re-run keeps the models")
ok(setup(half, "--yes", "--no-env", "--build", "-x y")[0] != 0, "a bad model id is refused")

sys.path.insert(0, str(REPO))
from scaffold.intake import build_parser, gather_models


def choose_models(d, *answers):
    feed, ap = iter(answers), build_parser()
    with contextlib.redirect_stdout(io.StringIO()):
        return gather_models(ap, ap.parse_args([]), d, True, ask=lambda prompt, default="": next(feed) or default)


blank = project("blank")
ok(choose_models(blank, "")[0] == {"plan": "opus", "build": "sonnet", "review": "opus", "explore": "haiku"}, "Enter takes the recommended set")
record, files, chose = choose_models(blank, "n", "", "4", "5", "-bad", "5", "my.model:1", "2")
ok(record == {"plan": "opus", "build": "inherit", "review": "my.model:1", "explore": "opus"} and chose and files["review"] == "my.model:1", f"each role can be chosen: {record}")
ok(choose_models(half)[2] is False, "models already chosen are not asked again")

# 1e. decisions older than the workflow are not offered; a later one is, even after setup-done runs again
arch = project("arch", {"docs/decisions/2020-01-01-adr.md": "# Old record\n"})
ok(setup(arch, "--yes", "--no-env")[0] == 0, "arch setup")
run([*sdlc, "setup-done"], arch)
ok("adr.md" not in run([*sdlc, "next"], arch)[1], "an old decision record is not offered")
(arch / "docs/decisions/2026-05-01-idea.md").write_text("# Idea\n", encoding="utf-8")
run([*sdlc, "setup-done"], arch)
ok("/write-plan docs/decisions/2026-05-01-idea.md" in run([*sdlc, "next"], arch)[1], "a brainstorm in progress survives a second setup-done")
(arch / "CLAUDE.md").write_text("x\n" * 80, encoding="utf-8")
ok("loads in every session" not in run([*sdlc, "brief"], arch)[1], "80 lines are fine")
(arch / "CLAUDE.md").write_text("x\n" * 81, encoding="utf-8")
ok("CLAUDE.md is 81 lines" in run([*sdlc, "brief"], arch)[1], "brief reports a long CLAUDE.md")

# 2. the whole life of one feature
git(new, "add", "-A")
git(new, "commit", "-qm", "setup")
(new / "docs/plans/new/login.md").write_text("# Plan: Login\nFeature: FEAT-001\n\n### Phase 1: API\nFiles: backend/app/login.py\n- [ ] test\n\n### Phase 2: Lock\nFiles: backend/app/lock.py\n", encoding="utf-8")
road = new / "docs/roadmap.md"
road.write_text(road.read_text(encoding="utf-8") + "| 1 | FEAT-001 | Login | FR-001 | - | PLANNED |\n| 2 | FEAT-002 | Reports | FR-002 | FEAT-001 | PLANNED |\n", encoding="utf-8")
ok(run([*sdlc, "approve", "login.md", "--words", "approved"], new)[0] == 0, "approve")
ok((new / "docs/plans/active/login.md").exists(), "plan is active")
ok(run([*sdlc, "phase", "2", "done", "--evidence", "x"], new)[0] != 0, "phase 2 before 1 is refused")
ok(run([*sdlc, "record", "review", "--evidence", "x"], new)[0] != 0, "review before the build is refused")
(new / "backend/app/login.py").write_text("x = 1\n", encoding="utf-8")
(new / "backend/app/extra.py").write_text("x = 1\n", encoding="utf-8")
for n in "12":
    ok(run([*sdlc, "phase", n, "done", "--evidence", "T1 exit 0"], new)[0] == 0, "phase " + n)
ok(run([*sdlc, "record", "verify", "--evidence", "x"], new)[0] != 0, "verify before review is refused")
ok(run([*sdlc, "record", "review", "--evidence", "0/0/0"], new)[0] == 0, "record review")
(new / "backend/app/login.py").write_text("x = 2\n", encoding="utf-8")
ok("owed again" in run([*sdlc, "next"], new)[1], "a code change makes review owed again")
for g in ("review", "verify"):
    ok(run([*sdlc, "record", g, "--evidence", "ok"], new)[0] == 0, "record " + g)
git(new, "add", "-A")
git(new, "commit", "-qm", "work")
ok("/close-feature" in run([*sdlc, "next"], new)[1], "a commit alone keeps the gates")
ok(run([*sdlc, "draft"], new)[0] == 0, "draft")
rec = next((new / "docs/features").glob("FEAT-001-*.md"))
ok(run([*sdlc, "close"], new)[0] != 0, "close with TODOs is refused")
text = rec.read_text(encoding="utf-8")
ok("`backend/app/extra.py`" in text.split("## Not in the plan")[1], "the unplanned file is flagged")
text = text.replace("TODO: ", "")
for h in ("Dependents checked", "Regression risk areas", "Tests covering this feature"):
    text = text.replace(f"## {h}\n", f"## {h}\n- none - new code\n")
rec.write_text(text, encoding="utf-8")
code, out = run([*sdlc, "close"], new)
ok(code == 0, "close: " + out)
ok("| DONE |" in road.read_text(encoding="utf-8"), "roadmap row is DONE")
ok("backend/app/login.py" in (new / "docs/blast-radius-index.md").read_text(encoding="utf-8"), "index is rebuilt")
ok(run([*sdlc, "validate"], new)[0] == 0, "validate")

# 3. an existing Java project with its own settings and scripts
mine = {"permissions": {"allow": ["Bash(ls)"]}, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo mine"}]}]}}
java = project("java", {"pom.xml": "<project/>", "src/main/java/A.java": "class A {}", "CLAUDE.md": "My notes\n",
                        "package.json": '{"scripts": {"test": "echo own"}}', ".claude/settings.json": json.dumps(mine)})
code, out = setup(java, "--yes")
ok(code == 0, "java: " + out[-400:])
steps = json.loads((java / ".ai-sdlc/harness.json").read_text(encoding="utf-8"))["steps"]
ok(any(s.get("cmd", "").startswith("mvn") for s in steps), "maven commands are in the checks")
ok("setup-java" in (java / ".github/workflows/ci.yml").read_text(encoding="utf-8"), "CI sets up Java")
ok(not (java / "backend").exists(), "no Python skeleton in a Java project")
s = json.loads((java / ".claude/settings.json").read_text(encoding="utf-8"))
hooks = json.dumps(s)
ok("echo mine" in hooks and "plan-gate.sh" in hooks and s["permissions"] == mine["permissions"], "settings are merged")
ok(json.loads((java / "package.json").read_text(encoding="utf-8"))["scripts"]["test"] == "echo own", "own npm script is kept")
ok("My notes" in (java / "CLAUDE.md").read_text(encoding="utf-8"), "own CLAUDE.md is kept")
ok("was kept" not in setup(java, "--yes")[1], "no note about files we generated")

# own CI and git hooks are kept, with the line to add
ci = project("ci", {"lefthook.yml": "pre-push:\n", ".github/workflows/ci.yml": "on: push\n", "main.py": "x=1\n"})
code, out = setup(ci, "--yes", "--no-env")
ok(code == 0 and "harness.mjs check --mode full" in out and "harness.mjs test --mode quick" in out, "kept CI is reported: " + out[-600:])
ok((ci / ".github/workflows/ci.yml").read_text(encoding="utf-8") == "on: push\n", "own CI is untouched")

# hooks work from a subfolder, and old relative commands are moved on, not doubled
settings = ci / ".claude/settings.json"
data = settings.read_text(encoding="utf-8")
old_form = data.replace('\\"$CLAUDE_PROJECT_DIR\\"/', "")
ok(old_form != data and "CLAUDE_PROJECT_DIR" not in old_form, "settings use the project folder")
settings.write_text(old_form, encoding="utf-8")
ok(setup(ci, "--yes", "--no-env")[0] == 0 and json.loads(settings.read_text(encoding="utf-8")) == json.loads(data), "upgrade does not duplicate hooks")
command = next(h["command"] for g in json.loads(data)["hooks"]["PreToolUse"] for h in g["hooks"] if "plan-gate" in h["command"])
(ci / "sub").mkdir()
r = subprocess.run([shutil.which("bash"), "-c", command], cwd=ci / "sub", env={**ENV, "CLAUDE_PROJECT_DIR": str(ci)}, capture_output=True, text=True,
                   input=json.dumps({"tool_name": "Write", "tool_input": {"file_path": (ci / "src/app.py").as_posix(), "content": "x"}}))
ok(r.returncode == 2, f"a hook run from a subfolder still blocks a source edit: {r.returncode} {r.stderr[-200:]}")

# a half-built project with its own folder names
mid = project("mid", {"server/requirements.txt": "flask\npytest\n", "server/app.py": "x=1\n", "server/tests/test_a.py": "def test_a():\n    assert True\n",
                      "client/package.json": '{"scripts": {"test": "echo ok", "lint": "echo ok"}, "dependencies": {"react": "19"}}'})
mine_before = snapshot(mid)
code, out = setup(mid, "--yes")
now_ = snapshot(mid)
ok(code == 0 and all(now_[k] == v for k, v in mine_before.items()), "existing files are untouched: " + out[-400:])
ok(not [k for k in now_ if k.startswith(("backend/", "frontend/", "server/", "client/")) and k not in mine_before], "nothing is added to the project's own code folders")
steps = json.loads((mid / ".ai-sdlc/harness.json").read_text(encoding="utf-8"))["steps"]
ok({s.get("cwd") for s in steps} >= {"server", "client"}, "its own folders are checked")
ok("uv run" not in json.dumps(steps), "a pip project is not switched to uv")
ok("ruff" not in json.dumps(steps), "no new linter is forced on existing code")

# 4. an older /sdlc-* setup
old = project("old", {".claude/skills/sdlc-feature/SKILL.md": "old", "main.py": "x=1\n"})
ok(setup(old, "--yes", "--no-env")[0] != 0, "an older setup stops the run")
ok(setup(old, "--yes", "--no-env", "--replace-old")[0] == 0 and (old / ".ai-sdlc/old/.claude/skills/sdlc-feature/SKILL.md").exists(), "older setup is moved, not deleted")

# 5. the repository itself
VENDORED = ("test-driven-development", "systematic-debugging")
for f in sorted(REPO.rglob("*")):
    rel = f.relative_to(REPO).as_posix()
    if not f.is_file() or rel.startswith(".git/") or any(v in rel for v in VENDORED) or f.suffix not in (".md", ".py", ".sh", ".ps1", ".json", ".mjs"):
        continue
    t = f.read_text(encoding="utf-8")
    ok(not re.search(r"^(<{7}|>{7}) ", t, re.M), rel + ": conflict marker")
    if rel != "tests/setup/run.py":
        ok(not re.search(r"sawflow\.yml|3p-review|caveman|agentic-workflow:", t), rel + ": old name")
    if f.suffix == ".md":
        for link in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", re.sub(r"```.*?```", "", t, flags=re.S)):
            if not re.match(r"[a-z]+:|<", link) and "[" not in link:
                ok((f.parent / link).exists(), f"{rel}: broken link {link}")
    if f.name == "SKILL.md":
        m = re.match(r"---\nname: (\S+)\ndescription: (.+)\n", t.replace("\r\n", "\n"))
        ok(m and m.group(1) == f.parent.name, rel + ": frontmatter")
        ok(m and (m.group(2)[0] in "\"'" or ": " not in m.group(2)), rel + ": quote the description")


def writable(fn, path, _):
    os.chmod(path, stat.S_IWRITE)
    fn(path)


shutil.rmtree(BASE, onerror=writable)
print(f"setup: {count - len(fails)} passed, {len(fails)} failed")
sys.exit(1 if fails else 0)
