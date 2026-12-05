# Gera dist/caretPassedText-<versao>.nvda-addon a partir da pasta addon/.
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$manifest = Get-Content "$root\addon\manifest.ini" -Raw
$version = [regex]::Match($manifest, 'version\s*=\s*"([^"]+)"').Groups[1].Value
$dist = Join-Path $root "dist"
New-Item -ItemType Directory -Force $dist | Out-Null
$zip = Join-Path $dist "caretPassedText-$version.zip"
$out = Join-Path $dist "caretPassedText-$version.nvda-addon"
Remove-Item $zip, $out -ErrorAction SilentlyContinue
Compress-Archive -Path "$root\addon\*" -DestinationPath $zip
Move-Item $zip $out
Write-Output $out
