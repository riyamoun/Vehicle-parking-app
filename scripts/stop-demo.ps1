# stop-demo.ps1
# Stops docker services (if docker present) and kills local Python processes started by start-demo.

param(
    [switch]$WithDocker
)

if ($WithDocker) {
    if (Get-Command docker -ErrorAction SilentlyContinue) {
        Write-Host "Stopping docker services..."
        docker compose down
    } else {
        Write-Host "Docker not found. Nothing to stop." -ForegroundColor Yellow
    }
}

# Try to kill python processes that might be running the app/worker (best-effort)
Get-Process -Name python -ErrorAction SilentlyContinue | ForEach-Object { 
    try { Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue } catch {}
}
Write-Host "Stopped demo processes (best-effort)."
