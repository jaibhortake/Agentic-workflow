# Install the workflow only (skills, agents, hooks, rules) into a project: no checks, CI or project files.
# Usage: .\install.ps1 [-Project <dir>] [-Tool claude|cursor|codex|agy|gemini|all|<a,b>] [-Plan <model>] [-Build <model>] [-Review <model>] [-Explore <model>]
# For everything in one step use setup_ai_sdlc.py instead. Both need Python 3.8+ and nothing else.
param([string]$Project = ".", [string]$Tool = "claude", [string]$Plan = "", [string]$Build = "", [string]$Review = "", [string]$Explore = "")
$pass = @("$PSScriptRoot\setup_ai_sdlc.py", "--skills-only", "--tool", $Tool)
if ($Plan)    { $pass += "--plan", $Plan }
if ($Build)   { $pass += "--build", $Build }
if ($Review)  { $pass += "--review", $Review }
if ($Explore) { $pass += "--explore", $Explore }
$pass += $Project
foreach ($py in "python", "python3", "py") {
  if (-not (Get-Command $py -ErrorAction SilentlyContinue)) { continue }
  & $py -c "import sys; sys.exit(sys.version_info < (3, 8))"
  if ($LASTEXITCODE -ne 0) { continue }   # the Windows Store stub also lands here
  & $py @pass
  exit $LASTEXITCODE
}
Write-Host "Python 3.8 or newer is needed: https://www.python.org/downloads/"
exit 1
