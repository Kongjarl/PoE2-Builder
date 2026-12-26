<# :
@echo off
rem Double-click this file to start. Windows blocks downloaded .ps1 files, so this is a .cmd: the lines up to "exit"
rem start PowerShell on the rest of this same file. That allows this one script for this one run and changes no setting.
rem conhost: the classic console can be hidden, a Windows Terminal window would stay open.
set "IA_FILE=%~f0"
start "" conhost.exe powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "& ([scriptblock]::Create([IO.File]::ReadAllText($env:IA_FILE)))"
exit /b
#>
<#
Infernal Army overlay: your guide and item prices on top of Path of Exile 2.

Run it: double-click this file. If Windows warns about an unknown publisher, pick Run. Set the game to Windowed Fullscreen.
Close it with the X in the overlay.

What it reads: the game's own log file (logs\Client.txt) for your zone and level, and the clipboard once each time you
copy an item in the game with Ctrl+C. For the path on the passive tree, where the mouse is when you press F9.
What it does not do: it sends no keys or clicks to the game, never opens the game's process or files, and never looks at the screen.
Online it only loads two data files: item prices and guide updates from github.com/Kongjarl/PoE2-Builder.
Settings are saved in %APPDATA%\InfernalArmyOverlay.

Not affiliated with or endorsed by Grinding Gear Games.
Made by infernal-army/overlay/src/build_overlay.py. Don't edit this file, edit the ones in src.
#>
param(
    [switch]$NoWindow,                                      # only load the code (used by the tests)
    [string]$DataDir = $(if ($env:IA_DATADIR) { $env:IA_DATADIR } else { "$env:APPDATA\InfernalArmyOverlay" }),
    [string]$Log = $env:IA_LOG,                             # another Client.txt
    [string]$Prices = $env:IA_PRICES                        # a saved prices.json; also turns off all downloads
)
$ErrorActionPreference = 'Stop'

$code = @'
{{CODE}}
'@

$guide = @'
{{GUIDE}}
'@

if (-not $NoWindow) { Write-Host 'Starting the Infernal Army overlay...' }
trap {
    # shown instead of a window that closes at once; the block below has its own
    if (-not $NoWindow) { Write-Host "The overlay did not start: $($_.Exception)" -ForegroundColor Red; [void](Read-Host 'Send this text to Claude. Press Enter to close') }
    break
}
Add-Type -TypeDefinition $code -Language CSharp -ReferencedAssemblies PresentationFramework, PresentationCore, WindowsBase, System.Xaml, System.Web.Extensions, System.Core, System.Windows.Forms, System.Drawing
if ($NoWindow) { return }

$mutex = New-Object System.Threading.Mutex($false, 'InfernalArmyOverlay')
$mine = $false
try { $mine = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $mine = $true }
if (-not $mine) { Write-Host 'The overlay is already running.'; Start-Sleep -Seconds 3; return }

try {
    $app = New-Object IaOverlay.App($guide, $DataDir, $(if ($Log) { $Log } else { [NullString]::Value }), $(if ($Prices) { $Prices } else { [NullString]::Value }))
    # everything works: put this console window away
    $console = Add-Type -PassThru -Name Console -Namespace IaOverlay -MemberDefinition '[DllImport("kernel32.dll")] public static extern IntPtr GetConsoleWindow(); [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);'
    [void]$console::ShowWindow($console::GetConsoleWindow(), 0)
    try { $app.Run() } catch { [void]$console::ShowWindow($console::GetConsoleWindow(), 5); throw }
} catch {
    Write-Host "The overlay stopped: $($_.Exception)" -ForegroundColor Red
    Read-Host 'Send this text to Claude. Press Enter to close'
} finally { $mutex.ReleaseMutex() }
