# pre_demo_check.ps1
# Runs the integration test client to ensure register/login/export/download work.

Write-Host "Running pre-demo integration check..."
python integration_test_client.py
$exit = $LASTEXITCODE
if ($exit -eq 0) {
    Write-Host "Pre-demo check passed." -ForegroundColor Green
} else {
    Write-Host "Pre-demo check failed with exit code $exit" -ForegroundColor Red
}
