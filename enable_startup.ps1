$ErrorActionPreference = "Stop"
$pythonw = Join-Path $PSScriptRoot ".venv\Scripts\pythonw.exe"
$script = Join-Path $PSScriptRoot "nova_monitor.py"

if (-not (Test-Path $pythonw)) {
    Write-Host "[NOVA] No se encontro el entorno virtual. Ejecuta install.bat primero." -ForegroundColor Red
    exit 1
}
if (-not (Test-Path $script)) {
    Write-Host "[NOVA] No se encontro nova_monitor.py." -ForegroundColor Red
    exit 1
}

$startup = [Environment]::GetFolderPath("Startup")
$shortcutPath = Join-Path $startup "NOVA Monitor.lnk"
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $pythonw
$shortcut.Arguments = '"' + $script + '"'
$shortcut.WorkingDirectory = $PSScriptRoot
$shortcut.Description = "Start NOVA Monitor with Windows"
$shortcut.Save()

Write-Host "[NOVA] Inicio automatico activado." -ForegroundColor Green
Write-Host "NOVA se iniciara al iniciar sesion en Windows."
