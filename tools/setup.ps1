# First step of /setup: gets uv and Python, makes tools/.venv, then hands over to tools/setup.py (all options go there: --check, or --have ...).
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File tools\setup.ps1 --check
$ErrorActionPreference = 'Stop'
$tools = $PSScriptRoot
$venv = Join-Path $tools '.venv'
$py = Join-Path $venv 'Scripts\python.exe'
$check = $args -contains '--check'

if (-not $check -and -not ($args -contains '--have') -and -not ($args -contains '--help')) {
    Write-Output 'NEEDS YOU  say first what is already installed: --have nothing, or --have "blender=D:/Apps/Blender" steam ... (names: steam, deadlock, modmanager, blender, csdk)'
    exit 2
}

function Update-SessionPath {
    $env:Path = (@([Environment]::GetEnvironmentVariable('Path', 'Machine'), [Environment]::GetEnvironmentVariable('Path', 'User'),
        "$env:LOCALAPPDATA\Microsoft\WinGet\Links", "$env:USERPROFILE\.local\bin", $env:Path) | Where-Object { $_ }) -join ';'
}

function Test-Venv {
    if (-not (Test-Path $py)) { return $false }
    $ErrorActionPreference = 'Continue'
    & $py -c "import numpy, scipy, PIL, sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)" 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}

Update-SessionPath
if (-not (Test-Venv)) {
    if ($check) {
        Write-Output 'MISSING  Python environment (tools/.venv)'
        foreach ($c in 'git', 'ffmpeg') { if (Get-Command $c -ErrorAction SilentlyContinue) { Write-Output "ok        $c" } else { Write-Output "MISSING   $c" } }
        $steam = (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction SilentlyContinue).SteamPath
        if ($steam -and (Test-Path $steam)) { Write-Output "ok        Steam: $steam" } else { Write-Output 'MISSING   Steam' }
        $b = Get-ChildItem "$env:ProgramFiles\Blender Foundation\Blender *\blender.exe" -ErrorAction SilentlyContinue | Select-Object -Last 1
        if ($b) { Write-Output "ok        Blender: $($b.FullName)" } else { Write-Output 'MISSING   Blender in its usual place' }
        Write-Output 'The rest (Deadlock, CSDK, add-ons, paths) can be checked once setup has made the Python environment.'
        exit 1
    }
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
            Write-Output 'NEEDS YOU  winget is missing: install "App Installer" from the Microsoft Store, then run /setup again'
            Start-Process 'ms-windows-store://pdp/?productid=9NBLGGH4NNS1'
            exit 1
        }
        Write-Output 'installing uv (gets Python and its packages)'
        winget install --id astral-sh.uv -e --silent --accept-package-agreements --accept-source-agreements --disable-interactivity | Out-Null
        Update-SessionPath
        if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { Write-Output 'ERROR  uv could not be installed with winget'; exit 1 }
    }
    Write-Output 'making the Python environment tools/.venv'
    $ErrorActionPreference = 'Continue'   # uv writes its progress to stderr
    if (-not (Test-Path $py)) {
        & uv venv --quiet --allow-existing --python 3.12 $venv
        if ($LASTEXITCODE -ne 0) { Write-Output 'ERROR  the Python environment could not be made'; exit 1 }
    }
    & uv pip install --quiet --python $py -r (Join-Path $tools 'requirements.txt')
    if ($LASTEXITCODE -ne 0 -or -not (Test-Venv)) { Write-Output 'ERROR  the Python packages could not be installed'; exit 1 }
}
$env:PYTHONUTF8 = '1'
$ErrorActionPreference = 'Continue'
& $py -B (Join-Path $tools 'setup.py') @args
exit $LASTEXITCODE
