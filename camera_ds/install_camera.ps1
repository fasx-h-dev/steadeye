# Steadeye Camera - one-time setup (needs administrator rights). Used by developers; the installer does the same.
# Copyright (C) 2026 Faisal Alfatehi. Part of Steadeye (GPL-2.0-or-later).
#
# Copies the camera DLLs (64-bit and 32-bit, so 32-bit video apps see the camera too) to
# C:\ProgramData\Steadeye\camera_ds\ and registers them. Also removes the older Windows-11-only
# prototype camera (CLSID 1DBC040B-...) if it is still registered, so only one "Steadeye Camera" exists.
# Usage (admin):  install_camera.ps1 -Dll64 <x64 softcam.dll> -Dll32 <Win32 softcam.dll>     or  -Uninstall
param([string]$Dll64 = "", [string]$Dll32 = "", [switch]$Uninstall)
$ErrorActionPreference = "Stop"
$target = Join-Path $env:ProgramData "Steadeye\camera_ds"
$d64 = Join-Path $target "x64\softcam.dll"
$d32 = Join-Path $target "x86\softcam.dll"
$log = Join-Path $env:ProgramData "Steadeye\camera_setup.log"
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
function Log($m) { "$(Get-Date -Format s)  $m" | Out-File -Append -Encoding utf8 $log }
$rs64 = "$env:WINDIR\System32\regsvr32.exe"
$rs32 = "$env:WINDIR\SysWOW64\regsvr32.exe"
function Reg($exe, $dll, $un) { $a = if ($un) { "/s /u `"$dll`"" } else { "/s `"$dll`"" }; (Start-Process $exe -ArgumentList $a -Wait -PassThru).ExitCode }

try {
    # remove the old Windows-11-only prototype camera, if present
    $old = Join-Path $env:ProgramData "Steadeye\camera\SteadeyeCameraSource.dll"
    if (Test-Path $old) { Reg $rs64 $old $true | Out-Null; Remove-Item $old -Force -ErrorAction SilentlyContinue; Log "removed old prototype camera" }

    if ($Uninstall) {
        if (Test-Path $d64) { Reg $rs64 $d64 $true | Out-Null; Remove-Item $d64 -Force }
        if (Test-Path $d32) { Reg $rs32 $d32 $true | Out-Null; Remove-Item $d32 -Force }
        Log "uninstalled"; exit 0
    }
    foreach ($pair in @(@($Dll64, $d64, $rs64), @($Dll32, $d32, $rs32))) {
        $src, $dst, $exe = $pair
        if (-not $src) { continue }
        if (-not (Test-Path $src)) { throw "camera DLL not found: $src" }
        New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
        if (Test-Path $dst) { Reg $exe $dst $true | Out-Null }
        Copy-Item $src $dst -Force
        $code = Reg $exe $dst $false
        if ($code -ne 0) { throw "regsvr32 failed ($code) for $dst" }
        Log "installed $dst"
    }
    exit 0
}
catch { Log "ERROR: $_"; exit 1 }
