"""Commands for projects that are not the Python + Node scaffold: found from their manifests, or given by flags."""

from __future__ import annotations

import json

# name: (names in requirements, manifest patterns, commands, CI setup step)
STACKS = {
    "Java (Maven)": (("Java",), ("pom.xml",),
        {"build": "{mvn} -q -DskipTests package", "test": "{mvn} -q verify", "quick": "{mvn} -q test"},
        "      - uses: actions/setup-java@v5\n        with:\n          distribution: temurin\n          java-version: 21\n"),
    "Java or Kotlin (Gradle)": ((), ("build.gradle", "build.gradle.kts"),
        {"build": "{gradle} assemble", "test": "{gradle} check", "quick": "{gradle} test"},
        "      - uses: actions/setup-java@v5\n        with:\n          distribution: temurin\n          java-version: 21\n"),
    ".NET": ((".NET",), ("*.sln", "*.slnx", "*.csproj", "*/*.csproj", "src/*/*.csproj"),
        {"format": "dotnet format --verify-no-changes", "fix": "dotnet format", "build": "dotnet build -warnaserror", "test": "dotnet test"},
        "      - uses: actions/setup-dotnet@v5\n        with:\n          dotnet-version: 10.0.x\n"),
    "Go": (("Go",), ("go.mod",),
        {"lint": "go vet ./...", "build": "go build ./...", "test": "go test -race ./...", "quick": "go test -short ./...", "fix": "gofmt -w ."},
        "      - uses: actions/setup-go@v6\n        with:\n          go-version-file: go.mod\n"),
    "Rust": (("Rust",), ("Cargo.toml",),
        {"format": "cargo fmt --check", "fix": "cargo fmt", "lint": "cargo clippy --all-targets -- -D warnings", "test": "cargo test"},
        "      - uses: dtolnay/rust-toolchain@stable\n        with:\n          components: rustfmt, clippy\n"),
}
GROUPS = {"format": "format", "lint": "lint", "build": "types", "test": "test"}


def _wrapper(root, script, tool):
    return f"sh {script}" if (root / script).exists() else tool


def node_commands(root):
    """An existing Node project at the root: its own scripts, never the harness ones this setup adds."""
    p = root / "package.json"
    if not p.exists():
        return {}
    try:
        sc = json.loads(p.read_text(encoding="utf-8")).get("scripts", {})
    except ValueError:
        return {}
    out = {}
    for group, names in (("lint", ["lint"]), ("build", ["typecheck", "type-check", "build"]), ("test", ["test"])):
        for n in names:
            if sc.get(n) and "harness.mjs" not in sc[n] and "no test specified" not in sc[n]:
                out[group] = f"npm run {n}"
                break
    return out


def detect(root, stack, args):
    """Return {name, commands, markers, ci} for a non-scaffold stack, or None."""
    found = None
    for name, (_, pats, cmds, ci) in STACKS.items():
        if any(next(iter(root.glob(p)), None) for p in pats):
            found = (name, list(pats), dict(cmds), ci)
            break
    if not found:
        for name, (words, pats, cmds, ci) in STACKS.items():
            if set(words) & set(stack):
                found = (name, list(pats), dict(cmds), ci)
                break
    if not found and node_commands(root):
        found = ("Node.js", ["package.json"], node_commands(root), "")
    given = {k: getattr(args, f"{k}_cmd") for k in ("format", "lint", "build", "test", "quick") if getattr(args, f"{k}_cmd")}
    if not found and not given:
        return None
    name, pats, cmds, ci = found or ("project commands", [], {}, "")
    cmds = {k: v.replace("{mvn}", _wrapper(root, "mvnw", "mvn")).replace("{gradle}", _wrapper(root, "gradlew", "gradle"))
            for k, v in cmds.items()}
    return {"name": name, "commands": {**cmds, **given}, "markers": pats, "ci": ci}


def steps(custom):
    out, c = [], custom["commands"]
    # A pattern cannot be tested by the runner, so only plain file names become a condition.
    plain = [m for m in custom["markers"] if "*" not in m]
    when = {"when": {"anyExists": plain}} if plain and len(plain) == len(custom["markers"]) else {}
    for key, group in GROUPS.items():
        if c.get(key):
            s = {"name": f"{key} ({custom['name']})", "component": "project", "group": group, "cmd": c[key], **when}
            if key == "format" and c.get("fix"):
                s["fixCmd"] = c["fix"]
            if key == "test" and c.get("quick"):
                s["quickCmd"] = c["quick"]
            out.append(s)
    return out
