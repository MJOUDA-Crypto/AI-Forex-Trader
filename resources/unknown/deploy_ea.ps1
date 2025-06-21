# === CONFIGURATION ===
$ProjectRoot = "C:\AI-Forex-Trader"
$MT5TerminalPath = "$env:APPDATA\MetaQuotes\Terminal"
$MT5SubFolder = Get-ChildItem $MT5TerminalPath | Where-Object { Test-Path "$($_.FullName)\MQL5" } | Select-Object -First 1
$MT5Path = "$($MT5SubFolder.FullName)\MQL5"
$EAName = "Main.mq5"
$EAFolder = "AI_Trader"
$MetaEditorPath = "C:\Program Files\MetaTrader 5\terminal64.exe"

# === CREATE FOLDERS IF NEEDED ===
$TargetEAPath = "$MT5Path\Experts\$EAFolder"
$TargetLibPath = "$TargetEAPath\lib"
$TargetFilesPath = "$MT5Path\Files"

New-Item -ItemType Directory -Force -Path $TargetEAPath | Out-Null
New-Item -ItemType Directory -Force -Path $TargetLibPath | Out-Null
New-Item -ItemType Directory -Force -Path $TargetFilesPath | Out-Null

# === COPY FILES ===
Write-Host "🟡 Copying EA and modules..."
Copy-Item "$ProjectRoot\EA\$EAName" "$TargetEAPath\" -Force
Copy-Item "$ProjectRoot\EA\lib\*.mqh" "$TargetLibPath\" -Force

Write-Host "🟡 Copying signal and model files..."
Copy-Item "$ProjectRoot\signals\*" "$TargetFilesPath\" -Force
Copy-Item "$ProjectRoot\models\*" "$TargetFilesPath\" -Force

# === COMPILE EA ===
Write-Host "🟡 Compiling $EAName..."
Start-Process -Wait -FilePath "$MetaEditorPath" -ArgumentList "/compile:$TargetEAPath\$EAName"

# === DONE ===
Write-Host "✅ Deployment complete. EA is compiled and ready in MT5."
