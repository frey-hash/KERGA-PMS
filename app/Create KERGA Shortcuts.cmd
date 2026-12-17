@echo off
setlocal DisableDelayedExpansion
set "KERGA_SHORTCUT_ROOT=%~dp0"

if not exist "%KERGA_SHORTCUT_ROOT%Start KERGA.cmd" goto wrong_folder
if not exist "%KERGA_SHORTCUT_ROOT%src\main.py" goto wrong_folder

rem Use the current user's Windows folders, including a redirected Desktop.
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -Command ^
    "$ErrorActionPreference = 'Stop';" ^
    "$root = $env:KERGA_SHORTCUT_ROOT; $launcher = Join-Path $root 'Start KERGA.cmd';" ^
    "$nameFile = Join-Path $root 'app_name.txt'; $name = 'KERGA PMS';" ^
    "if (Test-Path -LiteralPath $nameFile -PathType Leaf) { $customName = (([string](Get-Content -LiteralPath $nameFile -Raw -Encoding UTF8)) -replace '\s+', ' ').Trim(); if ($customName) { $name = $customName } };" ^
    "foreach ($character in [IO.Path]::GetInvalidFileNameChars()) { $name = $name.Replace([string]$character, '-') }; $name = $name.TrimEnd([char[]]' .');" ^
    "if (!$name -or $name -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)') { $name = 'KERGA PMS' };" ^
    "$linkName = $name + '.lnk';" ^
    "$desktop = [Environment]::GetFolderPath('DesktopDirectory'); $programs = [Environment]::GetFolderPath('Programs');" ^
    "if (!$desktop -and !$programs) { throw 'Windows could not find your Desktop or Start menu folder.' };" ^
    "$shell = New-Object -ComObject WScript.Shell;" ^
    "foreach ($folder in @($desktop, $programs)) { if ($folder) { $shortcut = $shell.CreateShortcut((Join-Path $folder $linkName)); $shortcut.TargetPath = $launcher; $shortcut.WorkingDirectory = $root; $shortcut.IconLocation = (Join-Path $root 'assets\KERGA.ico') + ',0'; $shortcut.Description = 'Open ' + $name; $shortcut.Save(); Write-Host ('Created ' + $linkName + ' in ' + $folder) } };"
if errorlevel 1 goto error

echo.
echo Use the new shortcut on your desktop or search for it in the Start menu.
pause
exit /b 0

:wrong_folder
echo Put this file in the extracted folder beside Start KERGA.cmd and the src folder.
pause
exit /b 1

:error
echo.
echo Windows could not finish creating the shortcuts. See the message above.
echo To create one by hand, right-click Start KERGA.cmd, choose Send to,
echo and select Desktop ^(create shortcut^).
pause
exit /b 1
