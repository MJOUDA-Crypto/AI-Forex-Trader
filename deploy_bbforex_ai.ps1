# PowerShell Script: deploy_bbforex_ai.ps1
# Purpose: Deploy EA and project files using project_map.txt, with logging and error messages

Add-Type -AssemblyName System.Windows.Forms
function Show-InfoBox { param($msg) [System.Windows.Forms.MessageBox]::Show($msg, "Deployment Report", "OK", "Information") }
function Show-ErrorBox { param($msg) [System.Windows.Forms.MessageBox]::Show($msg, "Deployment Failed", "OK", "Error") }

$projectRoot = "C:\AI-Forex-Trader"
$mapFile = Join-Path $projectRoot "project_map.txt"
$logFile = Join-Path $projectRoot "deploy_log.txt"
$mt5Path = "$env:APPDATA\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Experts"

# Load known paths
if (!(Test-Path $mapFile)) {
    Show-ErrorBox "project_map.txt not found!"
    exit 1
}

$knownLines = Get-Content $mapFile
$knownFiles = $knownLines | Where-Object { $_ -match '\.(mq5|ex5|py|json|txt|csv|pkl|onnx|yaml)$' } | ForEach-Object {
    ($_ -split "\\")[-1]
}

$copied = @()
$moved = @()
$allFiles = Get-ChildItem -Recurse -File -Path $projectRoot

foreach ($file in $allFiles) {
    $fileName = $file.Name
    if ($fileName -eq "deploy_bbforex_ai.ps1") { continue }

    if ($knownFiles -contains $fileName) {
        # Decide target path
        $targetPath = if ($file.Extension -eq ".mq5" -or $file.Extension -eq ".ex5") {
            Join-Path $mt5Path $fileName
        } else {
            Join-Path $projectRoot $file.DirectoryName.Substring($projectRoot.Length).TrimStart('\')
        }

        Copy-Item $file.FullName -Destination $targetPath -Force
        $copied += "Copied: $fileName to $targetPath"
    } else {
        $unknownPath = Join-Path $projectRoot "resources\unknown"
        if (!(Test-Path $unknownPath)) { New-Item -ItemType Directory -Path $unknownPath | Out-Null }
        Move-Item $file.FullName -Destination $unknownPath -Force
        $moved += "Moved: $fileName to unknown"
    }
}

# Write deployment log
"Deployment Time: $(Get-Date)" | Out-File -FilePath $logFile
$copied | Out-File -Append -FilePath $logFile
$moved | Out-File -Append -FilePath $logFile

#
