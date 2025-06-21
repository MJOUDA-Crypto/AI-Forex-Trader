# PowerShell Script: generate_project_map.ps1
# Purpose: Recursively list all files and folders and output to project_map.txt

param(
    [string]$Path = "."
)

# Set output file path
$mapFile = Join-Path $Path "resources\project_map.txt"

# Ensure output directory exists
$outputDir = Split-Path $mapFile
if (-not (Test-Path $outputDir)) {
    New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
}

# Collect all items recursively and format output
try {
    Get-ChildItem -Path $Path -Recurse | ForEach-Object {
        $relative = $_.FullName.Substring($Path.Length).TrimStart('\')
        "$($_.LastWriteTime.ToString('yyyy-MM-dd HH:mm'))  $relative"
    } | Out-File -FilePath $mapFile -Encoding UTF8

    Write-Host "`nSuccess: project_map.txt generated at $mapFile`n"
} catch {
    Write-Host "`nError: Failed to generate map. $_`n"
}
