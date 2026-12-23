$startup = [Environment]::GetFolderPath("Startup")
$shortcutPath = Join-Path $startup "NOVA Monitor.lnk"

if (Test-Path $shortcutPath) {
    Remove-Item $shortcutPath -Force
    Write-Host "[NOVA] Inicio automatico desactivado." -ForegroundColor Green
} else {
    Write-Host "[NOVA] El inicio automatico ya estaba desactivado."
}
