# Copy the plugin as it is submitted to opnsense/plugins into a local clone of the plugins fork.
#
#   .\upstream\export-plugin.ps1 -PluginsRepo ..\opnsense-plugins [-Category net]
#
# Exported: Makefile, pkg-descr, package scripts and src/. Not exported: compat/ (only for OPNsense
# versions without the live log extension point), tests/, docs/, install/ and the plugin's own
# translation catalog (translations of plugins are maintained in opnsense/lang).

param(
    [Parameter(Mandatory = $true)][string]$PluginsRepo,
    [string]$Category = 'net'
)

$ErrorActionPreference = 'Stop'
$source = Split-Path -Parent $PSScriptRoot
$repo = Resolve-Path $PluginsRepo
if (-not (Test-Path (Join-Path $repo 'Mk/plugins.mk'))) {
    throw "$repo is not a clone of opnsense/plugins (Mk/plugins.mk missing)"
}
$target = Join-Path $repo "$Category/liverulenav"

if (Test-Path $target) {
    Remove-Item -Recurse -Force $target
}
New-Item -ItemType Directory -Force $target | Out-Null
foreach ($file in 'Makefile', 'pkg-descr', '+POST_INSTALL.post', '+PRE_DEINSTALL.pre') {
    Copy-Item (Join-Path $source $file) $target
}
Copy-Item -Recurse (Join-Path $source 'src') (Join-Path $target 'src')

$locale = Join-Path $target 'src/share/locale'
if (Test-Path $locale) {
    Remove-Item -Recurse -Force $locale
}
$share = Join-Path $target 'src/share'
if ((Test-Path $share) -and -not (Get-ChildItem $share -Force)) {
    Remove-Item -Force $share
}
Get-ChildItem $target -Recurse -Force -Directory -Filter '__pycache__' | Remove-Item -Recurse -Force

Write-Host "exported to $target"
Get-ChildItem $target -Recurse -File | ForEach-Object { $_.FullName.Substring($target.Length + 1) }
