param([switch]$Offline)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$web = Join-Path $root 'modules/agent-4-ui'
if (-not (Test-Path (Join-Path $web '.next/BUILD_ID'))) { throw 'Run scripts/install.ps1 first.' }
if (-not $Offline) {
    $store = Join-Path $env:LOCALAPPDATA 'VARUNA/service-secrets.json'
    if (Test-Path -LiteralPath $store) {
        $saved = Get-Content -LiteralPath $store -Raw | ConvertFrom-Json
        foreach ($key in 'GROQ_API_KEY','GEMINI_API_KEY','NVIDIA_API_KEY','OPENWEATHER_API_KEY') {
            $entry = $saved.PSObject.Properties[$key]
            if (-not [Environment]::GetEnvironmentVariable($key,'Process') -and $entry -and $entry.Value) {
                $secure = ConvertTo-SecureString -String $entry.Value
                [Environment]::SetEnvironmentVariable($key,[System.Net.NetworkCredential]::new('', $secure).Password,'Process')
            }
        }
        if (-not $env:OLLAMA_URL) { $env:OLLAMA_URL = 'http://127.0.0.1:11434' }
    }
}
if ($Offline) {
    foreach ($key in 'GROQ_API_KEY','GEMINI_API_KEY','NVIDIA_API_KEY','OLLAMA_URL','OPENWEATHER_API_KEY') {
        [Environment]::SetEnvironmentVariable($key,$null,'Process')
    }
    $env:WEATHER_DEMO_MODE = 'true'
}
$env:WEATHER_URL = 'http://127.0.0.1:18003/api/v1/weather'
$env:RISK_URL = 'http://127.0.0.1:18005/api/v1/risk'
$node = (Get-Command node.exe -ErrorAction Stop).Source
$services = @(
    @{Name='chat'; Agent='agent-1-chat'; Module='backend.main:app'; Port=18001; Health='/api/v1/chat/health'},
    @{Name='weather'; Agent='agent-3-weather'; Module='api.main:app'; Port=18003; Health='/api/v1/weather/health'},
    @{Name='risk'; Agent='agent-5-risk'; Module='api.main:app'; Port=18005; Health='/api/v1/risk/health'},
    @{Name='web'; Agent='agent-4-ui'; Port=3000; Health='/health'}
)
$owned = @{}
$retry = @{}
$misses = @{}
Add-Type -AssemblyName System.Net.Http
$client = [System.Net.Http.HttpClient]::new()
$client.Timeout = [TimeSpan]::FromSeconds(4)
function Test-VarunaService($Service) {
    try {
        $response = $client.GetAsync("http://127.0.0.1:$($Service.Port)$($Service.Health)").GetAwaiter().GetResult()
        try { return $response.IsSuccessStatusCode } finally { $response.Dispose() }
    } catch { return $false }
}
function Start-VarunaService($Service) {
    $dir = Join-Path $root "modules/$($Service.Agent)"
    if ($Service.Name -eq 'web') {
        return Start-Process -WindowStyle Hidden -WorkingDirectory $dir -FilePath $node -ArgumentList 'node_modules/next/dist/bin/next','start','-H','127.0.0.1','-p',$Service.Port -PassThru
    }
    $python = Join-Path $dir '.venv/Scripts/python.exe'
    return Start-Process -WindowStyle Hidden -WorkingDirectory $dir -FilePath $python -ArgumentList '-m','uvicorn',$Service.Module,'--host','127.0.0.1','--port',$Service.Port,'--no-access-log' -PassThru
}
Write-Host 'VARUNA supervisor running. Open http://127.0.0.1:3000/ when ready. Ctrl+C stops services started here.'
try {
    while ($true) {
        foreach ($service in $services) {
            $name = $service.Name
            if (Test-VarunaService $service) { $misses[$name] = 0; continue }
            $worker = $owned[$name]
            if ($worker -and -not $worker.HasExited) {
                $misses[$name] = 1 + [int]$misses[$name]
                if ($misses[$name] -lt 4) { continue }
                Stop-Process -InputObject $worker -ErrorAction SilentlyContinue
                continue
            }
            if ($retry[$name] -and [DateTime]::UtcNow -lt $retry[$name]) { continue }
            if (Get-NetTCPConnection -LocalPort $service.Port -State Listen -ErrorAction SilentlyContinue) {
                Write-Warning "$name port $($service.Port) is occupied and its health check failed."
                $retry[$name] = [DateTime]::UtcNow.AddSeconds(30)
                continue
            }
            $retry[$name] = [DateTime]::UtcNow.AddSeconds(10)
            $misses[$name] = 0
            try {
                $owned[$name] = Start-VarunaService $service
                Write-Host "$name started (PID $($owned[$name].Id))."
            } catch {
                Write-Warning "Unable to start $name. Check its dependencies and launcher configuration."
            }
        }
        Start-Sleep -Seconds 3
    }
} finally {
    $client.Dispose()
    $owned.Values | Where-Object { -not $_.HasExited } | Stop-Process
}

