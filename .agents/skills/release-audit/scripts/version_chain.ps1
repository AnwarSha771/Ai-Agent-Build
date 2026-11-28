<#
.SYNOPSIS
    Cross-installation Windows wrapper for version_chain.py.
    Avoids WindowsApps Microsoft Store Python stubs by locating a real Python binary.
#>
$ErrorActionPreference = 'Stop'

$scriptPath = Join-Path $PSScriptRoot 'version_chain.py'

function Resolve-RealPython {
    foreach ($cmdName in @('python', 'python3')) {
        $cmd = Get-Command $cmdName -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($cmd -and $cmd.Source -and ($cmd.Source -notlike '*\WindowsApps\*')) {
            return $cmd.Source
        }
    }

    $searchGlobs = @(
        "$env:LOCALAPPDATA\Programs\Python\Python*\python.exe",
        "C:\Program Files\Python*\python.exe",
        "C:\Python*\python.exe"
    )
    $found = Get-ChildItem -Path $searchGlobs -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending |
        Select-Object -First 1
    if ($found) {
        return $found.FullName
    }

    throw "No working Python interpreter found (skipped WindowsApps Store stubs). Install Python 3.10+ or add it to PATH."
}

$pythonExe = Resolve-RealPython
& $pythonExe $scriptPath @args
exit $LASTEXITCODE
