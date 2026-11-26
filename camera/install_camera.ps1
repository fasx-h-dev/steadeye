# Steadeye Camera - one-time setup (needs administrator rights).
# Copyright (C) 2026 Faisal Alfatehi. Part of Steadeye (GPL-2.0-or-later).
#
# Windows only lets a virtual camera's code be registered for the whole computer (HKLM), and the code must sit
# in a folder the Windows camera service can read. This script:
#   1. copies the camera DLL to C:\ProgramData\Steadeye\camera\SteadeyeCameraSource.dll
#   2. registers it (regsvr32)
# Usage (admin):  install_camera.ps1 -Dll <path to the built DLL>      or      install_camera.ps1 -Uninstall
param(
    [string]$Dll = "",
    [switch]$Uninstall
)
$ErrorActionPreference = "Stop"
$target = Join-Path $env:ProgramData "Steadeye\camera"
$dest = Join-Path $target "SteadeyeCameraSource.dll"
$log = Join-Path $env:ProgramData "Steadeye\camera_setup.log"
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
function Log($m) { "$(Get-Date -Format s)  $m" | Out-File -Append -Encoding utf8 $log }

try {
    if ($Uninstall) {
        if (Test-Path $dest) {
            & "$env:WINDIR\System32\regsvr32.exe" /s /u $dest | Out-Null
            Remove-Item $dest -Force
        }
        Log "uninstalled"
        exit 0
    }
    if (-not $Dll) { $Dll = Join-Path $PSScriptRoot "SteadeyeCameraSource.dll" }
    if (-not (Test-Path $Dll)) { throw "camera DLL not found: $Dll" }
    New-Item -ItemType Directory -Force $target | Out-Null
    if (Test-Path $dest) { & "$env:WINDIR\System32\regsvr32.exe" /s /u $dest | Out-Null }
    Copy-Item $Dll $dest -Force
    $p = Start-Process "$env:WINDIR\System32\regsvr32.exe" -ArgumentList "/s `"$dest`"" -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "regsvr32 failed with code $($p.ExitCode)" }
    Log "installed $dest"
    exit 0
}
catch {
    Log "ERROR: $_"
    exit 1
}
