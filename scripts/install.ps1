$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
function Confirm-CommandSuccess {
    if ($LASTEXITCODE -ne 0) { throw "Dependency command failed ($LASTEXITCODE)." }
}
foreach ($agent in 'agent-1-chat','agent-3-weather','agent-5-risk') {
    Push-Location (Join-Path $root "modules/$agent")
    try {
        if (-not (Test-Path .venv)) { uv venv --python 3.13; Confirm-CommandSuccess }
        $manifest = if (Test-Path requirements.lock) { 'requirements.lock' } else { 'requirements.txt' }
        uv pip install -r $manifest
        Confirm-CommandSuccess
    } finally { Pop-Location }
}
foreach ($folder in 'agent-1-chat/frontend','agent-4-ui') {
    Push-Location (Join-Path $root "modules/$folder")
    try { bun install --frozen-lockfile; Confirm-CommandSuccess } finally { Pop-Location }
}
Push-Location (Join-Path $root 'modules/agent-4-ui')
try {
    bun run build
    Confirm-CommandSuccess
    bun (Join-Path $root 'scripts/check-browser-scripts.ts')
    Confirm-CommandSuccess
} finally { Pop-Location }

