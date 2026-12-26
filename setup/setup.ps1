# Installs the Highlight tagger into one folder. Started by Setup.bat.
# Everything goes in that folder. Running it again updates the program and keeps games, tags and clips.
param([string]$To, [string]$Desktop = [Environment]::GetFolderPath('Desktop'))
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = 'Tls12'

# Official builds, pinned. A download that does not match its checksum is thrown away.
$UV = @{ url = 'https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip'
         sha = '4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f'; files = 'uv.exe' }
$FF = @{ url = 'https://github.com/GyanD/codexffmpeg/releases/download/9.0.2/ffmpeg-9.0.2-full_build.zip'
         sha = '759d0a9831c436a0eb331ad36f236c06cb04aaa0005da46571f0e9d3d9206f6b'; files = 'ffmpeg.exe', 'ffprobe.exe' }
$VC = 'https://aka.ms/vs/17/release/vc_redist.x64.exe'

function Step($n, $text) { Write-Host "`n$n/5 $text" -ForegroundColor Yellow }

function Get-Web($url, $file) {
    & curl.exe -fL --retry 3 --progress-bar -o $file $url
    if ($LASTEXITCODE) { throw "The download failed. Check your internet connection, then run Setup again. ($url)" }
}

function Install-Tool($tool, $bin) {
    if (-not ($tool.files | Where-Object { -not (Test-Path -LiteralPath (Join-Path $bin $_)) })) { Write-Host "  Already here: $($tool.files -join ', ')"; return }
    $zip = Join-Path $bin 'download.zip'
    Write-Host "  Downloading $(Split-Path $tool.url -Leaf)"
    Get-Web $tool.url $zip
    if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $tool.sha) {
        Remove-Item -LiteralPath $zip
        throw 'A download arrived damaged and was removed. Run Setup again.'
    }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $z = [IO.Compression.ZipFile]::OpenRead($zip)
    try {
        foreach ($name in $tool.files) {
            $e = $z.Entries | Where-Object { $_.Name -eq $name } | Select-Object -First 1
            if (-not $e) { throw "$name was not in the download." }
            # unpacked under another name first, so an interrupted run is never mistaken for a finished one
            $part = Join-Path $bin "$name.part"
            [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $part, $true)
            Move-Item -LiteralPath $part -Destination (Join-Path $bin $name) -Force
        }
    } finally { $z.Dispose() }
    Remove-Item -LiteralPath $zip
}

try {
    Write-Host 'Highlight tagger setup' -ForegroundColor Yellow
    Write-Host 'Needs about 2 GB of space and an internet connection. Each game you add later takes about 2 GB more.'
    if (-not [Environment]::Is64BitOperatingSystem -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'This needs a 64-bit Windows PC with an Intel or AMD processor.' }
    if (-not (Get-Command curl.exe -ErrorAction SilentlyContinue)) { throw 'This needs Windows 11, or Windows 10 with its updates installed.' }

    if (-not $To) {
        $usual = Join-Path $env:USERPROFILE 'Highlight tagger'
        Write-Host "`nIt will be installed in: $usual"
        $To = Read-Host 'Press Enter to accept, or type another folder'
        if (-not $To.Trim()) { $To = $usual }
    }
    $To = [IO.Path]::GetFullPath($To.Trim().Trim('"'))
    $mark = Join-Path $To 'tagger\server.py'
    if ((Test-Path -LiteralPath $To) -and -not (Test-Path -LiteralPath $mark) -and (Get-ChildItem -LiteralPath $To -Force | Select-Object -First 1)) {
        throw "$To already has other files in it. Run Setup again and choose a new folder."
    }
    $drive = New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($To))
    if ($drive.AvailableFreeSpace -lt 3GB) { throw "There is less than 3 GB free on $($drive.Name). Free some space or choose another drive." }

    Step 1 'Copying the program'
    $bin = Join-Path $To 'bin'
    New-Item -ItemType Directory -Force -Path $bin | Out-Null
    Copy-Item -Path (Join-Path $PSScriptRoot '..\*') -Destination $To -Recurse -Force
    Get-ChildItem -LiteralPath $To -File | Unblock-File
    foreach ($d in 'tagger', 'tools', 'setup', 'fast-volleyball-tracking-inference\src') { Get-ChildItem -LiteralPath (Join-Path $To $d) -Recurse -File | Unblock-File }

    Step 2 'Getting the video tools (about 260 MB)'
    Install-Tool $UV $bin
    Install-Tool $FF $bin

    Step 3 'Checking Windows'
    $sys = Join-Path $env:SystemRoot 'System32'
    if ((Test-Path "$sys\msvcp140.dll") -and (Test-Path "$sys\vcruntime140_1.dll")) { Write-Host '  Nothing missing' }
    else {
        Write-Host '  Adding the Microsoft Visual C++ runtime. Windows will ask for your permission.'
        $vcFile = Join-Path $bin 'vc_redist.x64.exe'
        Get-Web $VC $vcFile
        $sig = Get-AuthenticodeSignature -LiteralPath $vcFile
        if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation') { Remove-Item -LiteralPath $vcFile; throw 'The Microsoft download could not be verified and was removed. Run Setup again.' }
        $p = Start-Process -FilePath $vcFile -ArgumentList '/install', '/passive', '/norestart' -Wait -PassThru
        Remove-Item -LiteralPath $vcFile
        if ($p.ExitCode -notin 0, 1638, 3010) { throw "The Microsoft runtime was not installed (code $($p.ExitCode)). Run Setup again and choose Yes when Windows asks." }
    }

    Step 4 'Getting Python and the ball tracker''s parts (a few minutes)'
    $env:PATH = "$bin;$env:PATH"
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $bin 'python'
    $env:UV_PYTHON_PREFERENCE = 'only-managed'
    $env:UV_PYTHON_INSTALL_REGISTRY = '0'
    $ownCache = -not $env:UV_CACHE_DIR
    if ($ownCache) { $env:UV_CACHE_DIR = Join-Path $bin 'cache' }
    $tracker = Join-Path $To 'fast-volleyball-tracking-inference'
    # uv.lock pins every package and its checksum
    $ErrorActionPreference = 'Continue'
    & (Join-Path $bin 'uv.exe') sync --frozen --no-config --python 3.14 --project $tracker
    $code = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if ($code) { throw 'Some parts could not be installed. Check your internet connection, then run Setup again.' }
    if ($ownCache -and (Test-Path -LiteralPath (Join-Path $bin 'cache'))) { Remove-Item -LiteralPath (Join-Path $bin 'cache') -Recurse -Force }

    Step 5 'Testing it'
    & (Join-Path $tracker '.venv\Scripts\python.exe') (Join-Path $To 'setup\check.py')
    if ($LASTEXITCODE) { throw 'The test did not pass. The message above says which part.' }
    & (Join-Path $To 'setup\shortcut.ps1') -Videos -Desktop $Desktop

    Write-Host "`nReady." -ForegroundColor Green
    Write-Host '  1. Open "Highlight tagger" on your desktop and choose Add video.'
    Write-Host '  2. When it is ready, open it from the home screen to tag players and export clips.'
    Write-Host "To remove it later, delete the two desktop icons and this folder: $To"
} catch {
    Write-Host "`nSetup stopped: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
