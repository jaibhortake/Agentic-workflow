"""Read a requirements document and turn it into a stable list of requirements and feature candidates."""

from __future__ import annotations

import json
import re
import sys
import zipfile
from xml.etree import ElementTree
from pathlib import Path

NFR_RE = re.compile(
    r"performance|latency|throughput|security|privacy|accessib|availability|reliab|scalab|"
    r"compliance|audit|uptime|response time|encrypt|gdpr|wcag|maintainab|observab|backup|non-?functional",
    re.I,
)


ID_RE = re.compile(r"^\s*(?:[-*+]\s*)?\**([A-Z]{2,6}[-_]\d+)\**\s*[:.)\-–]?\s*(.*)$")


MD_ID_RE = re.compile(
    r"^\s*(?:[-*+]\s*)?\**((?:FR|NFR|REQ|US|UC)[-_ ]?\d+)\**\s*[:.)\-–]?\s*(.*)$", re.I
)


SKIP_LINE_RE = re.compile(r"^(Page \d+ of \d+|ID\s+(Requirement|Area)\b.*|Priority key:.*)$")


BULLET_RE = re.compile(r"^\s*(?:[-*+•]|\d+[.)])\s+(.*)$")


MODAL_RE = re.compile(
    r"\b(shall|must|should|needs? to|will be able to|able to|allow|support|provide|enable)\b", re.I
)


HEAD_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


GENERIC_SECTIONS = re.compile(
    r"^(introduction|overview|purpose|scope|background|glossary|appendix|references|assumptions|"
    r"constraints|out of scope|table of contents|revision|document (history|control))",
    re.I,
)


STACK = {
    "React": r"\breact(\.js)?\b",
    "Next.js": r"\bnext\.?js\b",
    "Vue": r"\bvue(\.js)?\b",
    "Angular": r"\bangular\b",
    "TypeScript": r"\btypescript\b",
    "JavaScript": r"\bjavascript\b",
    "Python": r"\bpython\b",
    "FastAPI": r"\bfastapi\b",
    "Django": r"\bdjango\b",
    "Flask": r"\bflask\b",
    "Node.js": r"\bnode\.?js\b",
    "Java": r"\bjava\b",
    ".NET": r"\.net\b|\bc#",
    "PostgreSQL": r"\bpostgres(ql)?\b",
    "MySQL": r"\bmysql\b",
    "MongoDB": r"\bmongo(db)?\b",
    "Redis": r"\bredis\b",
    "SQLite": r"\bsqlite\b",
    "Docker": r"\bdocker\b",
    "Kubernetes": r"\bkubernetes\b|\bk8s\b",
    "AWS": r"\baws\b",
    "Azure": r"\bazure\b",
    "GCP": r"\bgcp\b|google cloud",
    "LLM": r"\bllm\b|openai|anthropic|\bclaude\b|\bgpt\b|gemini|langchain|llamaindex|large language",
    "RAG": r"\brag\b|retrieval|embedding|vector",
}


FRONT_T = {"React", "Next.js", "Vue", "Angular"}


BACK_T = {"Python", "FastAPI", "Django", "Flask", "Node.js", "Java", ".NET"}


GEN_T = {"LLM", "RAG"}


def read_requirements(path: Path) -> str:
    suf = path.suffix.lower()
    if suf in {".md", ".txt", ".rst", ""}:  # no extension: treated as plain text
        return path.read_text(encoding="utf-8", errors="replace")
    if suf == ".docx":
        with zipfile.ZipFile(path) as z:
            root = ElementTree.fromstring(z.read("word/document.xml"))
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        W = "{%s}" % ns["w"]
        out = []
        for p in root.iter(W + "p"):
            text = "".join(t.text or "" for t in p.iter(W + "t")).strip()
            if not text:
                continue
            style = p.find("w:pPr/w:pStyle", ns)
            sval = style.get(W + "val", "") if style is not None else ""
            m = re.match(r"Heading\s*(\d)", sval, re.I)
            if m:
                out.append("#" * int(m.group(1)) + " " + text)
            elif p.find("w:pPr/w:numPr", ns) is not None or sval.lower().startswith(
                "listparagraph"
            ):
                out.append("- " + text)
            else:
                out.append(text)
        return "\n".join(out)
    if suf == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("PDF input needs: python -m pip install pypdf") from exc
        return "\n".join((pg.extract_text() or "") for pg in PdfReader(str(path)).pages)
    raise RuntimeError(
        f"Unsupported requirement format '{path.suffix}' ({path}). Supported: .md .txt .rst .docx .pdf, or a text file with no extension"
    )


def norm(t):
    return re.sub(r"\W+", " ", t.lower()).strip()


def join_text(a, b):
    if not b:
        return a
    if not a:
        return b
    return a + ("" if a.endswith("-") else " ") + b


def split_priority(s):
    """Split a trailing M / S / C priority token (PDF tables) off a line."""
    m = re.match(r"^(?:(.*\S)\s+)?([MSC])$", s)
    return (m.group(1) or "", m.group(2)) if m else (s, None)


def parse_explicit(lines):
    """Rows that start with their own ID (ACC-1, MSG-4, NFR-1 ...). IDs are kept exactly as written in the source."""
    items, section, cur = [], "", None
    for line in lines:
        s = line.strip()
        if SKIP_LINE_RE.match(s):
            continue
        h = HEAD_RE.match(line)
        if h:
            section = h.group(2).strip()
            continue
        m = ID_RE.match(line)
        if m:
            body, prio = split_priority(m.group(2).strip())
            rid = m.group(1).upper().replace("_", "-")
            cur = {
                "explicit": rid,
                "text": body,
                "section": section,
                "priority": prio,
                "kind": "NFR" if rid.startswith("NFR") else "FR",
            }
            items.append(cur)
        elif cur and cur["priority"] is None:
            body, cur["priority"] = split_priority(s)
            cur["text"] = join_text(cur["text"], body)
    return items


def parse_implicit(lines):
    """Prose requirements (markdown/docx without IDs): sentences with modal verbs, bullets."""
    items, section = [], ""
    for line in lines:
        h = HEAD_RE.match(line)
        if h:
            section = h.group(2).strip()
            continue
        explicit, body = None, None
        m = MD_ID_RE.match(line)
        if m:
            explicit, body = (
                m.group(1).upper().replace(" ", "-").replace("_", "-"),
                m.group(2).strip(),
            )
            if "-" not in explicit:
                explicit = re.sub(r"(\D+)(\d+)", r"\1-\2", explicit)
            explicit = re.sub(r"-(\d+)$", lambda mm: "-%03d" % int(mm.group(1)), explicit)
        else:
            b = BULLET_RE.match(line)
            cand = (b.group(1) if b else line).strip()
            if (b and len(cand) >= 12) or (MODAL_RE.search(cand) and 20 <= len(cand) <= 400):
                body = cand
        if not body:
            continue
        kind = (
            "NFR"
            if (NFR_RE.search(section) or NFR_RE.search(body) or (explicit or "").startswith("NFR"))
            else "FR"
        )
        items.append({"explicit": explicit, "text": body, "section": section, "kind": kind})
    return items


def parse_requirements(text):
    """Return list of dicts {explicit, text, section, kind, priority}. Explicit IDs win over prose heuristics."""
    lines = [raw.rstrip() for raw in text.splitlines() if raw.strip()]
    return parse_explicit(lines) or parse_implicit(lines)


def detect_stack(text, override):
    found = [n for n, rx in STACK.items() if re.search(rx, text, re.I)]
    if override:
        found = sorted(set(found) | {s.strip() for s in override.split(",") if s.strip()})
    fs = set(found)
    domains = []
    if fs & FRONT_T or re.search(r"\bfront-?end\b|\bweb app", text, re.I):
        domains.append("frontend")
    if fs & BACK_T or re.search(r"\bback-?end\b|\bapi\b", text, re.I):
        domains.append("backend")
    if fs & GEN_T:
        domains.append("genai")
    if not domains:
        domains = ["frontend", "backend", "genai"]  # nothing detected: keep all, user can delete
    return found, domains


def merge_registry(root, items):
    """Stable IDs across re-runs. Returns registry dict persisted in .ai-sdlc/requirements.json."""
    path = root / ".ai-sdlc" / "requirements.json"
    reg = (
        json.loads(path.read_text(encoding="utf-8"))
        if path.exists()
        else {"requirements": [], "features": []}
    )
    by_norm = {norm(r["text"]): r for r in reg["requirements"]}
    by_id = {r["id"]: r for r in reg["requirements"]}
    seen, counter = set(), {"FR": 0, "NFR": 0}
    for r in reg["requirements"]:
        m = re.match(r"(N?FR)-(\d+)", r["id"])
        if m:
            counter[m.group(1)] = max(counter[m.group(1)], int(m.group(2)))
    for it in items:
        ex = by_norm.get(norm(it["text"])) or (
            by_id.get(it["explicit"]) if it["explicit"] else None
        )
        if ex is None:
            rid = it["explicit"]
            if not rid or rid in by_id:
                counter[it["kind"]] += 1
                rid = f"{it['kind']}-{counter[it['kind']]:03d}"
            mm = re.match(r"(N?FR)-(\d+)$", rid)
            if mm:
                counter[mm.group(1)] = max(counter[mm.group(1)], int(mm.group(2)))
            ex = {"id": rid}
            reg["requirements"].append(ex)
            by_id[rid] = ex
        ex.update(
            {
                "text": it["text"],
                "section": it["section"],
                "kind": it["kind"],
                "priority": it.get("priority"),
                "status": "ACTIVE",
            }
        )
        seen.add(ex["id"])
    for r in reg["requirements"]:
        if r["id"] not in seen and items:
            r["status"] = "NOT-IN-LATEST-SOURCE"
    # feature candidates: one per non-generic, non-NFR section that has FRs
    known = {f["name"]: f for f in reg["features"]}
    n = len(reg["features"])
    sections = []
    for r in reg["requirements"]:
        s = r.get("section", "")
        if (
            s
            and r["kind"] == "FR"
            and not GENERIC_SECTIONS.match(s)
            and not NFR_RE.search(s)
            and s not in sections
        ):
            sections.append(s)
    for s in sections:
        if s not in known:
            n += 1
            reg["features"].append({"id": f"FEAT-{n:03d}", "name": s})
    for f in reg["features"]:
        f["requirements"] = [
            r["id"]
            for r in reg["requirements"]
            if r.get("section") == f["name"] and r["status"] == "ACTIVE"
        ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(reg, indent=2) + "\n", encoding="utf-8")
    return reg
