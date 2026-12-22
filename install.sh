#!/usr/bin/env bash
# Install the workflow only (skills, agents, hooks, rules) into a project: no checks, CI or project files.
# Usage: ./install.sh [project-dir] [--tool claude|cursor|codex|agy|gemini|all|<a,b>] [--plan <model>] [--build <model>] [--review <model>] [--explore <model>]
# For everything in one step use setup_ai_sdlc.py instead. Both need Python 3.8+ and nothing else.
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for py in python3 python py; do
  "$py" -c "import sys; sys.exit(sys.version_info < (3, 8))" >/dev/null 2>&1 && exec "$py" "$SRC/setup_ai_sdlc.py" --skills-only "$@"
done
echo "Python 3.8 or newer is needed: https://www.python.org/downloads/" >&2
exit 1
