# start-demo.ps1
# Start Redis (via Docker) and Celery worker if Docker is available, otherwise start Flask only.

param(
    [switch]$WithDocker
)

function Start-Flask {
    Write-Host "Starting Flask app..."
    Start-Process -NoNewWindow -FilePath python -ArgumentList "app.py"
}

if ($WithDocker) {
    if (Get-Command docker -ErrorAction SilentlyContinue) {
        Write-Host "Starting Redis and Celery via docker-compose..."
        docker compose up -d redis
        docker compose up -d celery_worker
        Start-Flask
    } else {
        Write-Host "Docker not found. Starting Flask only. Use -WithDocker to attempt Docker start." -ForegroundColor Yellow
        Start-Flask
    }
} else {
    Start-Flask
}
