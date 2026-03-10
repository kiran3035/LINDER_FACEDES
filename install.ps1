$packages = "packages/schemas", "packages/config", "packages/logging", "packages/auth", "packages/storage", "packages/connectors", "packages/parser", "packages/normalizer", "packages/dedupe", "packages/scoring", "packages/ai", "packages/alerts", "apps/api", "apps/worker"
foreach ($pkg in $packages) {
    Write-Host "Installing $pkg..."
    d:\LINDER_FACEDES\.venv\Scripts\python.exe -m pip install -e $pkg
}
Write-Host "All done!"
