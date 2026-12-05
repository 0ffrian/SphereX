#!/bin/sh
# Thin wrapper: the check itself is scripts/check-memory.mjs (rules in docs/agent-memory.md).
# Exit codes: 0 within budget, 1 over budget or a likely secret, 2 cannot run.
if ! command -v node >/dev/null 2>&1; then
  echo "check-memory: node not found (Node 24 or later is needed)." >&2
  exit 2
fi
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec node "$here/check-memory.mjs" "$@"
