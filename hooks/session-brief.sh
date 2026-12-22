#!/usr/bin/env bash
# SessionStart hook: tell the agent where the work stands. Silent when the project has no .ai-sdlc/sdlc.py.
cd "${CLAUDE_PROJECT_DIR:-.}"
[ -f .ai-sdlc/sdlc.py ] || exit 0
for py in python3 python py; do
  "$py" -c "" >/dev/null 2>&1 && exec "$py" .ai-sdlc/sdlc.py brief
done
echo "Python was not found, so .ai-sdlc/sdlc.py cannot run. Tell the user."
