#!/usr/bin/env python3
"""Project state for the agentic workflow. Standard library only.

  next | brief | status | roadmap      what to do now, and where everything stands
  approve PLAN --words "..."           the user approved it: docs/plans/new -> active, record the base commit
  phase N done|halt --evidence "..."   record one built phase, or why it stopped
  record review|verify --evidence "..." record a gate that ran and passed on the code as it is now
  draft                                start the feature record from the real git diff
  close                                check everything, archive the plan, update roadmap and index
  setup-done                           the project's facts are filled in (last step of /setup-project)
  validate                             the same checks for finished features (git hook and CI)
  extract FILE                         print a requirements file (md, txt, docx, pdf) as text

Add --plan NAME when more than one plan is active. Plans, records and the roadmap are the
documents people read; .ai-sdlc/state/ only holds what they cannot: evidence and fingerprints.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / ".ai-sdlc" / "state"
SETUP_DONE = STATE / ".setup-done"
DECISIONS = ROOT / "docs" / "decisions"
PLANS = ROOT / "docs" / "plans"
FEATURES = ROOT / "docs" / "features"
ROADMAP = ROOT / "docs" / "roadmap.md"
INDEX = ROOT / "docs" / "blast-radius-index.md"
CONFIG = ROOT / ".claude" / "workflow.json"
NOT_CODE = (".ai-sdlc/", ".claude/", ".agents/", "docs/")
LOCKS = ("package-lock.json", "uv.lock", "poetry.lock", "yarn.lock", "pnpm-lock.yaml", "Pipfile.lock", "go.sum", "Cargo.lock")
INDEXED = ["Files changed", "Components and modules", "APIs and contracts", "Database objects",
           "Config and environment", "Events, jobs and integrations"]
MUST_FILL = ["Dependents checked", "Regression risk areas", "Tests covering this feature"]
RECORD = """# {id}: {title}

What this feature touched, so the next change can see its blast radius without scanning the code.
One bullet per item as `identifier` - note. Write `none - <reason>` for an empty section. Fill it from the diff, not memory.

- Plan: `{plan}`
- Completed: {date}

## Files changed
{files}

## Not in the plan
{unplanned}

## Components and modules
## APIs and contracts
## Database objects
## Config and environment
## Events, jobs and integrations
## Dependents checked
## Regression risk areas
## Tests covering this feature
## Known limitations and follow-ups
"""


def die(msg):
    sys.exit("STOP: " + msg)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read(p):
    return p.read_text(encoding="utf-8") if p.exists() else ""


def write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))


def rel(p):
    return p.relative_to(ROOT).as_posix()


def git(*args, env=None):
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", "-c", "core.safecrlf=false", *args], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def is_code(f):
    """Prose docs owe no review; everything else in the project does."""
    return not f.startswith(NOT_CODE) and not f.lower().endswith((".md", ".mdx", ".rst"))


def fingerprint():
    """A hash of every code file as it is on disk, committed or not. None without git."""
    index = git("rev-parse", "--git-path", "index")
    if index is None:
        return None
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d) / "index"
        real = ROOT / index.strip()
        if real.exists():
            shutil.copy2(real, tmp)
        env = {**os.environ, "GIT_INDEX_FILE": str(tmp)}
        if git("add", "-A", env=env) is None:
            return None
        rows = [r for r in (git("ls-files", "-s", env=env) or "").splitlines() if is_code(r.split("\t", 1)[1])]
    return hashlib.sha1("\n".join(rows).encode("utf-8")).hexdigest()


def changed_files(s):
    """Code changed since the plan was approved. None when git cannot say."""
    if not s.get("base"):
        return None
    d = git("diff", "--name-only", s["base"])
    if d is None:
        return None
    files = set(d.splitlines()) | set((git("ls-files", "--others", "--exclude-standard") or "").splitlines())
    return sorted(f for f in files if f and is_code(f) and f not in s.get("already_dirty", []))


# ---- plans and their state -------------------------------------------------
def plans(where):
    return sorted(p for p in (PLANS / where).glob("*.md")) if (PLANS / where).is_dir() else []


def unfenced(plan):
    """The plan without its fenced blocks: quoted text is not part of the plan."""
    return re.sub(r"^[ \t]*```.*?^[ \t]*```", "", read(plan), flags=re.M | re.S)


def plan_hash(plan):
    return hashlib.sha1(read(plan).encode("utf-8")).hexdigest()


def phases(plan):
    return [(int(n), t.strip()) for n, t in re.findall(r"^### Phase (\d+)\s*[:\-–]?\s*(.*)$", unfenced(plan), re.M)]


def load(slug):
    p = STATE / f"{slug}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def save(s):
    write(STATE / f"{s['slug']}.json", json.dumps(s, indent=2, ensure_ascii=False) + "\n")


def pick(a):
    act = plans("active")
    if a.plan:
        act = [p for p in act if a.plan in p.name]
    if len(act) != 1:
        die("no active plan matches" if not act else "several plans are active, add --plan: " + ", ".join(p.stem for p in act))
    s = load(act[0].stem)
    if s is None:
        die(f"{rel(act[0])} was never approved through this tool. Run: approve {act[0].name} --words \"<the user's words>\"")
    return act[0], s


def left(plan, s):
    return [(n, t) for n, t in phases(plan) if s["phases"].get(str(n), {}).get("status") != "done"]


def gate(s, name):
    """'' when the gate passed on the code as it is now, else what is owed."""
    g = s.get(name)
    if not g:
        return f"/{name} has not been recorded"
    if g.get("code") != fingerprint():
        return f"code changed since /{name} passed, so it is owed again"
    return ""


def cmd_approve(a):
    name = Path(a.target).name
    src = PLANS / "new" / name
    if not src.exists():
        die(f"docs/plans/new/{name} not found")
    if not a.words.strip():
        die("--words needs the user's own approval, quoted")
    numbers = [n for n, _ in phases(src)]
    if not numbers:
        die("the plan has no '### Phase N: name' headings")
    if numbers != sorted(set(numbers)):
        die(f"phase numbers are repeated or out of order: {numbers}")
    asked = re.search(r"^[ \t]*(?:[-*][ \t]+)?\**Open question\**:.*$", unfenced(src), re.M | re.I)
    if asked:
        die("the plan still has an unanswered question: " + asked.group(0).strip())
    title = re.search(r"^# (?:Plan:\s*)?(.+)$", read(src), re.M)
    named = re.search(r"^\W*Feature\W+(FEAT-\d{3,})", read(src), re.M)
    fid = a.feature or (named.group(1) if named else next_id())
    dest = PLANS / "active" / name
    if dest.exists():
        die(f"{rel(dest)} already exists")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dest))
    dirty = (git("diff", "--name-only", "HEAD") or "") + (git("ls-files", "--others", "--exclude-standard") or "")
    save({"slug": src.stem, "id": fid, "title": title.group(1).strip() if title else src.stem,
          "approved": {"at": now(), "words": a.words}, "base": (git("rev-parse", "HEAD") or "").strip(),
          "already_dirty": sorted({f for f in dirty.splitlines() if is_code(f)}), "phases": {}})
    set_roadmap(fid, "IN PROGRESS")
    print(f"{fid} approved: {rel(dest)}. The decision document is now frozen.")
    if any(is_code(f) for f in dirty.splitlines()):
        print("NOTE: uncommitted code from before this plan is left out of its change list. Commit it first for an exact record.")
    cmd_next(a)


def cmd_phase(a):
    plan, s = pick(a)
    names = dict(phases(plan))
    if a.number not in names:
        die(f"phase {a.number} is not in the plan (it has {sorted(names)})")
    if not a.evidence.strip():
        die("--evidence needs the run, its rung, exit code and counts, or the reason for the halt")
    if a.result == "done":
        before = [n for n, _ in left(plan, s) if n < a.number]
        if before:
            die(f"phase {before[0]} is not done yet")
    s["phases"][str(a.number)] = {"status": a.result, "evidence": a.evidence, "at": now()}
    if a.result == "halt":
        s["phases"][str(a.number)]["plan"] = plan_hash(plan)
    save(s)
    print(f"Phase {a.number} ({names[a.number]}): {a.result}")
    cmd_next(a)


def cmd_record(a):
    if not plans("active"):
        print(f"No active plan, so /{a.gate} has nothing to record here.")
        return
    plan, s = pick(a)
    if not a.evidence.strip():
        die("--evidence needs the sign-off or report line: run, rung, exit code, counts")
    if left(plan, s):
        die(f"phase {left(plan, s)[0][0]} is not done yet")
    if a.gate == "verify" and gate(s, "review"):
        die(gate(s, "review"))
    s[a.gate] = {"at": now(), "evidence": a.evidence, "code": fingerprint()}
    save(s)
    print(f"/{a.gate} recorded for {s['id']}")
    cmd_next(a)


# ---- feature records, roadmap, index ---------------------------------------
def items(text, heading):
    m = re.search(r"^## " + re.escape(heading) + r"[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    out = []
    for ln in m.group(1).splitlines() if m else []:
        b = re.match(r"\s*[-*]\s+(?:`([^`]+)`|(\S.*?))(?:\s+-\s+(.*))?$", ln)
        if b:
            out.append(((b.group(1) or b.group(2)).strip(), b.group(3) or ""))
    return out


def record_path(s):
    slug = re.sub(r"[^a-z0-9]+", "-", s["title"].lower()).strip("-")[:50]
    old = sorted(FEATURES.glob(f"{s['id']}-*.md")) if FEATURES.is_dir() else []
    return old[0] if old else FEATURES / f"{s['id']}-{slug}.md"


def unplanned(plan, files):
    text = read(plan)
    return [f for f in files if f not in text and not f.endswith(LOCKS)]


def check_record(s, plan):
    p = record_path(s)
    if not p.exists():
        return [f"{s['id']}: {rel(p)} is missing (run: draft)"]
    text, errs = read(p), []
    listed = dict(items(text, "Files changed"))
    for h in ["Files changed", *MUST_FILL]:
        if not items(text, h):
            errs.append(f"{rel(p)}: '{h}' is empty (write 'none - <reason>')")
    if "TODO" in text:
        errs.append(f"{rel(p)}: a TODO is still open")
    if plan is not None:
        files = changed_files(s) or []
        missing = [f for f in files if f not in listed]
        if missing:
            errs.append(f"{rel(p)}: changed files not listed: " + ", ".join(missing[:10]))
        why = dict(items(text, "Not in the plan"))
        extra = [f for f in unplanned(plan, files) if not why.get(f, "").strip()]
        if extra:
            errs.append(f"{rel(p)}: files the plan does not name need a reason under 'Not in the plan': " + ", ".join(extra[:10]))
    return errs


def cmd_draft(a):
    plan, s = pick(a)
    p = record_path(s)
    if p.exists():
        die(f"{rel(p)} exists; edit it")
    files = changed_files(s)
    if files is None:
        print("NOTE: git could not list the changes; fill 'Files changed' by hand.")
        files = []
    extra = unplanned(plan, files)
    write(p, RECORD.format(id=s["id"], title=s["title"], plan=f"docs/plans/done/{plan.name}", date=now()[:10],
                           files="\n".join(f"- `{f}` - TODO: what and why" for f in files) or "- none - TODO: reason",
                           unplanned="\n".join(f"- `{f}` - TODO: why it was needed" for f in extra) or "- none - every file is named in the plan"))
    print(f"Drafted {rel(p)} from the diff ({len(files)} files, {len(extra)} not in the plan). Replace every TODO, then run: close")


def cmd_close(a):
    plan, s = pick(a)
    owed = [f"phase {n} ({t}) is not done" for n, t in left(plan, s)]
    owed += [e for e in (gate(s, "review"), gate(s, "verify")) if e]
    owed += check_record(s, plan)
    if owed:
        die("not finished:\n  - " + "\n  - ".join(owed))
    dest = PLANS / "done" / plan.name
    if dest.exists():
        die(f"{rel(dest)} already exists")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(plan), str(dest))
    s["closed"] = now()
    save(s)
    set_roadmap(s["id"], "DONE")
    rebuild_index()
    print(f"{s['id']} closed: {rel(dest)}, {rel(record_path(s))}, {rel(INDEX)}")
    cmd_next(a)


def rebuild_index():
    rows, by = [], {h: {} for h in INDEXED}
    for p in sorted(FEATURES.glob("FEAT-*.md")):
        text, fid = read(p), re.match(r"FEAT-\d+", p.name).group(0)
        rows.append(f"| {fid} | [{p.stem[len(fid) + 1:]}](features/{p.name}) |")
        for h in INDEXED:
            for k, _ in items(text, h):
                if not k.lower().startswith("none"):
                    by[h].setdefault(k, []).append(fid)
    out = ["# Blast-radius index", "", "Generated from `docs/features/` by `sdlc.py close`. Do not edit.",
           "Read it before searching the code: find the features that touched a file, API or table, then open their records.",
           "", "| Feature | Record |", "|---|---|", *rows]
    for h in INDEXED:
        if by[h]:
            out += ["", f"## {h}", "", *[f"- `{k}`: {', '.join(v)}" for k, v in sorted(by[h].items())]]
    write(INDEX, "\n".join(out) + "\n")


def roadmap():
    """Rows of: | Order | Feature ID | Module | Requirements | Depends on | Status |"""
    out = []
    for ln in read(ROADMAP).splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) >= 6 and re.fullmatch(r"FEAT-\d{3,}", c[1]):
            out.append({"id": c[1], "name": c[2], "reqs": c[3], "deps": re.findall(r"FEAT-\d{3,}", c[4]), "status": c[5].upper()})
    return out


def set_roadmap(fid, status):
    lines = read(ROADMAP).split("\n")
    for i, ln in enumerate(lines):
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) >= 6 and c[1] == fid:
            c[5] = status
            lines[i] = "| " + " | ".join(c) + " |"
            write(ROADMAP, "\n".join(lines))


def cmd_setup_done(a):
    if not SETUP_DONE.exists():  # first run only: decisions older than the workflow are records, not work to plan
        write(SETUP_DONE, "\n".join([now(), *sorted(d.name for d in DECISIONS.glob("*.md"))]) + "\n")
    print("Setup recorded.")
    cmd_next(a)


def unplanned_decisions():
    """Decision documents no plan names, newest first; 'Status: dropped' opts one out."""
    if not DECISIONS.is_dir():
        return []
    text = "".join(read(p) for where in ("new", "active", "done") for p in plans(where))
    older = read(SETUP_DONE).splitlines()[1:]
    return [d for d in sorted(DECISIONS.glob("*.md"), reverse=True)
            if d.name not in older and d.name not in text and not re.search(r"^Status:[ \t]*dropped", read(d), re.M | re.I)]


def next_id():
    used = [int(n) for n in re.findall(r"FEAT-(\d{3,})", read(ROADMAP))]
    used += [int(n) for f in STATE.glob("*.json") for n in re.findall(r"FEAT-(\d{3,})", read(f))]
    return f"FEAT-{max(used, default=0) + 1:03d}"


# ---- what to do now --------------------------------------------------------
def next_step():
    for plan in plans("active"):
        s = load(plan.stem)
        if s is None:
            return f"approve {rel(plan)} with sdlc.py so its evidence can be recorded"
        todo = left(plan, s)
        if todo:
            n, t = todo[0]
            halt = s["phases"].get(str(n), {})
            if halt.get("status") == "halt":
                if halt.get("plan") and halt["plan"] != plan_hash(plan):
                    return f"/build-phase {rel(plan)} {n}  ({t}; the plan changed since the halt)"
                return f"/write-plan: amend {rel(plan)}, phase {n} halted: {halt['evidence']}"
            return f"/build-phase {rel(plan)} {n}  ({t}; {len(todo)} phase(s) left)"
        for g in ("review", "verify"):
            if gate(s, g):
                return f"/{g}  ({gate(s, g)})"
        return f"/close-feature  ({s['id']} passed review and verify)"
    if plans("new"):
        return ("waiting for your approval: read " + ", ".join(rel(p) for p in plans("new"))
                + ', then reply "approved" or say what to change')
    if not SETUP_DONE.exists():
        return "/setup-project  (the project's facts are not filled in yet)"
    for d in unplanned_decisions():
        return f"/write-plan {rel(d)}  (decided, not planned yet)"
    rows = roadmap()
    done = {r["id"] for r in rows if r["status"] == "DONE"}
    for r in rows:
        if r["status"] != "DONE" and set(r["deps"]) <= done:
            return f"/workflow {r['id']}  ({r['name']}; requirements: {r['reqs'] or 'see roadmap'})"
    if not rows and '"id"' in read(ROOT / ".ai-sdlc/requirements.json"):
        return "/roadmap  (split the requirements into ordered modules)"
    return "/workflow <what you want built>"


def cmd_next(a):
    try:
        manual = json.loads(read(CONFIG) or "{}").get("advance") == "manual"
    except ValueError:
        manual = False
        print("NOTE: .claude/workflow.json is not valid JSON; defaults are used.")
    print("NEXT: " + next_step() + ("\nadvance is manual: name this step to the user and wait." if manual else ""))


def cmd_status(a):
    for where in ("active", "new"):
        for p in plans(where):
            s, total = load(p.stem) if where == "active" else None, len(phases(p))
            print(f"{where:7}{s['id'] if s else '-':9} {p.stem}  " +
                  (f"{total - len(left(p, s))}/{total} phases, " + (gate(s, "review") or gate(s, "verify") or "gates passed") if s else f"{total} phases"))
    cmd_next(a)


def cmd_brief(a):
    if (ROOT / "docs/handoff.md").exists():
        print("docs/handoff.md holds unfinished work: read it first.")
    if (ROOT / "WORKING-MEMORY.md").exists():
        print("WORKING-MEMORY.md is this build's memory: read it first.")
    claude = ROOT / "CLAUDE.md"
    size = len(claude.read_text(encoding="utf-8", errors="replace").splitlines()) if claude.exists() else 0
    if size > 80:
        print(f"CLAUDE.md is {size} lines and loads in every session: move detail to docs/ or .claude/rules/.")
    cmd_status(a)


def cmd_roadmap(a):
    rows = roadmap()
    for r in rows:
        print(f"{r['status']:12} {r['id']}  {r['name']}" + (f"  (after {', '.join(r['deps'])})" if r["deps"] else ""))
    if not rows:
        print("No modules yet: run /roadmap")
    bad = [f"{r['id']} depends on {d}, which is not on the roadmap" for r in rows for d in r["deps"] if d not in {x["id"] for x in rows}]
    if bad:
        die("; ".join(bad))


def cmd_validate(a):
    errs = []
    for f in sorted(STATE.glob("*.json")):
        s = load(f.stem)
        if s.get("closed"):
            errs += check_record(s, None)
    if errs:
        die("\n  - ".join(["finished features with incomplete records:", *errs]))
    print("Feature records: OK")


def cmd_extract(a):
    sys.path.insert(0, str(Path(__file__).parent))
    from requirements import read_requirements
    print(read_requirements(Path(a.target)))


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("next", "brief", "status", "roadmap", "approve", "phase", "record", "draft", "close", "setup-done",
                 "validate", "extract"):
        p = sub.add_parser(name)
        p.set_defaults(fn=globals()["cmd_" + name.replace("-", "_")])
        p.add_argument("--plan")
        if name == "approve":
            p.add_argument("target")
            p.add_argument("--words", required=True)
            p.add_argument("--feature")
        if name == "extract":
            p.add_argument("target")
        if name == "phase":
            p.add_argument("number", type=int)
            p.add_argument("result", choices=["done", "halt"])
        if name == "record":
            p.add_argument("gate", choices=["review", "verify"])
        if name in ("phase", "record"):
            p.add_argument("--evidence", required=True)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
