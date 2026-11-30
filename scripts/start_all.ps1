# Starts every AgriConnect service locally (free, no keys). Run:  powershell -ExecutionPolicy Bypass -File scripts\start_all.ps1
# Stops anything already listening on the service ports first, then starts: PostgreSQL 5433, API 8000, web 3000, Kannada TTS 8001, Chronos forecast 8002.
$root = Split-Path -Parent $PSScriptRoot
function Stop-Port($p) { $c = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1; if ($c) { Stop-Process -Id $c.OwningProcess -Force; Start-Sleep 1 } }
function Start-Svc($dir, $cmd, $log) { Start-Process cmd.exe -ArgumentList "/c", "cd /d `"$dir`" && $cmd > `"$root\.tools\$log.log`" 2> `"$root\.tools\$log.err`"" -WindowStyle Hidden }

# database
if (-not (Get-NetTCPConnection -LocalPort 5433 -State Listen -ErrorAction SilentlyContinue)) {
  & "$root\.tools\pgsql\bin\pg_ctl.exe" -D "$root\.tools\pgdata" -l "$root\.tools\pg.log" start | Out-Null; Start-Sleep 4
}
foreach ($p in 8000, 3000, 8001, 8002) { Stop-Port $p }
$env:ALLOW_DEV_RESET = "1"      # DEMO MODE: dev reset / profile switcher (header-protected) and on-screen simulated OTP
$env:OTP_SHOW_CODE = "1"
$env:DEMO_RELAX_LIMITS = "1"     # scripted E2E signs in hundreds of times from one address
$py = "$root\.venv\Scripts\python.exe"
Start-Svc "$root\backend" "$py -m uvicorn app.main:app --port 8000" "api"
Start-Svc "$root\frontend" "npx next start -p 3000" "web"
Start-Svc "$root\tts" "$root\.tools\translate\venv\Scripts\python.exe -m uvicorn service:app --port 8001" "tts"
Start-Svc "$root\forecast_service" "$root\.tools\translate\venv\Scripts\python.exe -m uvicorn service:app --port 8002" "chronos"
Start-Sleep 25
foreach ($u in "http://localhost:8000/api/health", "http://localhost:3000/login", "http://localhost:8001/health", "http://localhost:8002/health") {
  try { "{0} -> {1}" -f $u, (Invoke-WebRequest $u -UseBasicParsing -TimeoutSec 8).StatusCode } catch { "$u -> not up yet (heavy models can take another minute)" }
}
