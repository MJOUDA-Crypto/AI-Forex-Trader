# generate_project_map.ps1
# Purpose: Generate a readable tree map of the AI-Forex-Trader folder and save to project_map.txt

Function Get-FolderMap {
    param (
        [string]$Path,
        [string]$Prefix = ""
    )
    $items = Get-ChildItem -LiteralPath $Path | Sort-Object PSIsContainer, Name
    foreach ($item in $items) {
        if ($item.PSIsContainer) {
            $line = "$Prefix+ [Folder] $($item.Name)"
            $global:projectMap += $line
            Get-FolderMap -Path $item.FullName -Prefix ("$Prefix    ")
        } else {
            $line = "$Prefix- $($item.Name)"
            $global:projectMap += $line
        }
    }
}

# Start
$global:projectMap = @()
$rootPath = "C:\AI-Forex-Trader"
$mapFile = Join-Path $rootPath "project_map.txt"

if (-Not (Test-Path $rootPath)) {
    Write-Host "Folder not found: $rootPath"
    exit 1
}

Get-FolderMap -Path $rootPath
$projectMap | Set-Content -Path $mapFile -Encoding UTF8
Write-Host "project_map.txt generated at $mapFile"
