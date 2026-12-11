# Usage: .\install.ps1 [skill ...]    (no arguments installs every skill)
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Skills,
    [string]$SkillsDir = (Join-Path $HOME '.claude\skills')
)

$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot 'skills'
$available = (Get-ChildItem -Directory $source).Name
if (-not $Skills) { $Skills = $available }

# Validate every name before copying anything.
foreach ($name in $Skills) {
    if ($available -notcontains $name) {
        throw "Unknown skill: $name. Available: $($available -join ', ')"
    }
}

New-Item -ItemType Directory -Force -Path $SkillsDir | Out-Null
Write-Host "Installing to: $SkillsDir"

foreach ($name in $Skills) {
    $destination = Join-Path $SkillsDir $name
    New-Item -ItemType Directory -Force -Path $destination | Out-Null
    Copy-Item -Recurse -Force (Join-Path $source "$name\*") $destination
    Write-Host "  $name"
}
