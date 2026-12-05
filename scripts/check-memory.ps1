# Thin wrapper: the check itself is scripts/check-memory.mjs (rules in docs/agent-memory.md).
# Exit codes: 0 within budget, 1 over budget or a likely secret, 2 cannot run.
# Run it with: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check-memory.ps1
$node = Get-Command node -ErrorAction SilentlyContinue
if (-not $node) {
  [Console]::Error.WriteLine('check-memory: node not found (Node 24 or later is needed).')
  exit 2
}
& node (Join-Path $PSScriptRoot 'check-memory.mjs') @args
exit $LASTEXITCODE
