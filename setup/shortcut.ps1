# Put the Highlight tagger on the desktop.  shortcut.ps1 [-Videos] [-Desktop FOLDER]
#   -Videos   also add an icon to drop new videos on
param([switch]$Videos, [string]$Desktop = [Environment]::GetFolderPath('Desktop'))
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$shell = New-Object -ComObject WScript.Shell

function Add-Icon($name, $bat, $about, $window) {
    $s = $shell.CreateShortcut((Join-Path $Desktop "$name.lnk"))
    $s.TargetPath = Join-Path $root $bat
    $s.WorkingDirectory = $root
    $s.IconLocation = (Join-Path $root 'tagger\icon.ico') + ',0'
    $s.Description = $about
    $s.WindowStyle = $window
    $s.Save()
    Write-Host "  Added to your desktop: $name"
}

# 7 = minimised, so the page is what you see
Add-Icon 'Highlight tagger' '2 - Tag players.bat' 'Tag players and export volleyball highlights' 7
if ($Videos) { Add-Icon 'Add volleyball videos' '1 - Drop videos here.bat' 'Drop game videos on this icon to find their highlights' 1 }
