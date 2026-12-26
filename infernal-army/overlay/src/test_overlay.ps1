<#
Tests the built overlay on Windows (run by .github/workflows/overlay.yml, in Windows PowerShell 5.1 like on Mads's PC).
1. The log reader, step finder and prices, without a window.
2. The real thing: a stand-in game window, a growing log file, copied items, clicks. Screenshots go to -Shots.
#>
param([string]$Shots = "$PWD\shots")
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$file = Join-Path $here '..\Infernal-Army-Overlay.cmd'
. ([scriptblock]::Create([IO.File]::ReadAllText($file))) -NoWindow
$script:Failed = 0
function Check($Name, $Got, $Want) {
    if ("$Got" -ceq "$Want") { Write-Host "ok   $Name" } else { $script:Failed++; Write-Host "FAIL $Name`n     got  '$Got'`n     want '$Want'" }
}
$tmp = Join-Path ([IO.Path]::GetTempPath()) ('overlay-' + [guid]::NewGuid()); [void](New-Item -ItemType Directory $tmp)
[void](New-Item -ItemType Directory -Force $Shots); $Shots = (Resolve-Path $Shots).Path

# ---------- 1. logic ----------
$g = [IaOverlay.Guide]::Parse($guide)
$n = 0
function L([string]$Text) { $script:n++; "2026/12/26 10:00:00 $script:n cffb0734 [INFO Client 1234] $Text" }
function Area([int]$Lvl, [string]$Id) { "2026/12/26 10:00:00 1 2caa1679 [DEBUG Client 1234] Generating level $Lvl area `"$Id`" with seed 123" }
function New-State([string]$Pin = '') { New-Object IaOverlay.LogState($g.zoneActs, $Pin) }
function Step($St) { $g.steps[[IaOverlay.Follow]::StepFor($g, $St.Cur)].when }

$s = New-State
Check 'empty log starts at step 1' (Step $s) $g.steps[0].when
[void]$s.Line((Area 1 'G1_1')); [void]$s.Line((L '[SCENE] Set Source [(null)]')); [void]$s.Line((L '[SCENE] Set Source [Act 1]'))
Check 'loading names are not zones' $s.Cur.zone ''
[void]$s.Line((L '[SCENE] Set Source [Clearfell]')); [void]$s.Line((L ': Testchar (Witch) is now level 2'))
Check 'zone' $s.Cur.zone 'Clearfell'
Check 'name' $s.Cur.name 'Testchar'
Check 'zones before the first level-up are kept' $s.Cur.seen.Contains('clearfell') $true
[void]$s.Line((L ': Testchar (Witch) is now level 6'))
Check 'level 6 step' (Step $s) 'Level 6 · Act 1'
[void]$s.Line((L '#Someone: hi : Testchar (Witch) is now level 99')); [void]$s.Line((L '@From X: [SCENE] Set Source [Keth]'))
Check 'chat cannot fake a level' $s.Cur.lvl 6
Check 'chat cannot fake a zone' $s.Cur.zone 'Clearfell'
[void]$s.Line((L ': Friend (Monk) is now level 40')); [void]$s.Line((L ': Testchar (Infernalist) is now level 17'))
Check 'party member does not take over' "$($s.Cur.name) $($s.Cur.lvl)" 'Testchar 17'
[void]$s.Line((Area 16 'G2_1'))
Check 'act 2 step' (Step $s) 'Act 2 · first ascendancy trial'
$missed = @($g.quests | Where-Object { [IaOverlay.Follow]::Missed($_, $s.Cur) } | ForEach-Object name)
Check 'Beira is done, Candlemass is missed' "$($missed -contains 'Beira of the Rotten Pack') $($missed -contains 'Candlemass, the Living Rite')" 'False True'
[void]$s.Line((Area 65 'MapBluff')); [void]$s.Line((L ': Testchar (Infernalist) is now level 70'))
[void]$s.Line((Area 65 'HideoutShoreline')); Check 'no area level in a hideout' $s.Cur.areaLvl 0
Check 'an act the log never saw is not called missed' @($g.quests | Where-Object { $_.act -eq 2 -and [IaOverlay.Follow]::Missed($_, $s.Cur) }).Count 0
Check 'maps step' (Step $s) 'Early maps · level 75 to 90'
[void]$s.Line((L ': Testchar (Infernalist) is now level 96'))
Check 'level 96 step' (Step $s) 'Level 96 · endgame'
[void]$s.Line((L ': Second (Ranger) is now level 2'))
Check 'a new character takes over with a clean list' "$($s.Cur.name) $($s.Cur.seen.Count)" 'Second 0'
$p = New-State 'Friend'; [void]$p.Line((L ': Testchar (Witch) is now level 9')); [void]$p.Line((L ': Friend (Monk) is now level 40')); [void]$p.Line((L ': Testchar (Witch) is now level 10'))
Check 'a picked character stays' $p.Cur.name 'Friend'

$pf = Join-Path $here '..\..\loot\prices.js'
$js = [IO.File]::ReadAllText($pf); $json = $js.Substring($js.IndexOf('{')).Trim().TrimEnd(';')
$P1 = [IaOverlay.Prices]::Parse('{"league":"T","at":"2026-12-26T09:21Z","div":{"ex":300,"chaos":25},"items":{"Exalted Orb":0.00333333333333333,"Divine Orb":1,"Uncut Skill Gem (Level 19)":0.5},"uniques":{"Agnar":[["Vampiric Longsword",3,3006,0],["Runemastered Vampiric Longsword",2.4,3,0]],"Voices":[["Sapphire",437,41,1]],"Other":[["Sapphire",2,41,0]]}}')
function Item($Rarity, $Name, $Base, $Rest = '') { "Item Class: X`r`nRarity: $Rarity`r`n$Name$(if ($Base) { "`r`n$Base" })`r`n--------`r`nItem Level: 80`r`n--------`r`n$Rest" }
function Quote($Text) { [IaOverlay.Quote]::For([IaOverlay.Item]::Parse($Text), $P1) }
Check 'stack' (Quote (Item 'Currency' 'Exalted Orb' '' "Stack Size: 1,200/5000")).price '4 div'
Check 'one exalt' (Quote (Item 'Currency' 'Exalted Orb' '')).price '1 ex'
Check 'gem level' (Quote (Item 'Currency' 'Uncut Skill Gem' '' 'Level: 19')).price '150 ex'
Check 'unique' (Quote (Item 'Unique' 'Agnar' 'Vampiric Longsword')).price '3 div'
Check 'unique base' (Quote (Item 'Unique' 'Agnar' 'Runemastered Vampiric Longsword')).note 'Typical price, your rolls can change it, only 3 listed'
Check 'corrupted' ((Quote (Item 'Unique' 'Agnar' 'Vampiric Longsword' 'Corrupted')).note -like '*price of an uncorrupted one') $true
Check 'unidentified' (Quote (Item 'Unique' 'Sapphire' '' 'Unidentified')).price '2 div to 437 div'
Check 'rare' (Quote (Item 'Rare' 'Doom Loop' 'Ruby Ring')).found $false
Check 'not an item' ([IaOverlay.Item]::Is('hello Rarity: x')) $false
Check 'a list is not an item' ([IaOverlay.Item]::Is((Item 'Rare' 'A' 'B') + "`r`n" + (Item 'Rare' 'C' 'D'))) $false
$real = [IaOverlay.Prices]::Parse($json)
Check 'real price file' ($real.items['Divine Orb']) 1
[IO.File]::WriteAllText("$tmp\prices.json", $json)
Check 'link round trip' ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String((([IaOverlay.App]::ItemUrl("Rarity: Ünique ab")) -replace '^.*#item=' -replace '-', '+' -replace '_', '/').PadRight(24, '=')))) 'Rarity: Ünique ab'

# ---------- 2. the window ----------
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices; using System.Text;
public static class T {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int x, int y, uint d, IntPtr e);
    [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, IntPtr e);
}
'@
$log = "$tmp\Client.txt"
[IO.File]::WriteAllLines($log, @((Area 1 'G1_1'), (L '[SCENE] Set Source [Clearfell]'), (L ': Testchar (Witch) is now level 2'), (L ': Testchar (Witch) is now level 14'), (Area 11 'G1_7'), (L '[SCENE] Set Source [Hunting Grounds]')))
function Add-Log([string[]]$Lines) {
    $f = New-Object IO.FileStream($log, 'Append', 'Write', 'ReadWrite'); $w = New-Object IO.StreamWriter($f); foreach ($x in $Lines) { $w.Write($x + "`r`n") }; $w.Dispose()
}
$game = New-Object System.Windows.Forms.Form
$game.Text = 'Path of Exile 2'; $game.FormBorderStyle = 'None'; $game.Bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $game.StartPosition = 'Manual'
$game.BackColor = [System.Drawing.Color]::FromArgb(52, 60, 50)
$script:Clicks = 0; $game.Add_MouseDown({ $script:Clicks++ })
$game.Show()
function Wait([int]$Ms) { $t = [Environment]::TickCount + $Ms; while ([Environment]::TickCount -lt $t) { [System.Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 15 } }
function Shot([string]$Name) {
    $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $bmp = New-Object System.Drawing.Bitmap($b.Width, $b.Height)
    $gr = [System.Drawing.Graphics]::FromImage($bmp); $gr.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size); $bmp.Save("$Shots\$Name.png"); $gr.Dispose(); $bmp.Dispose()
}
function Pixel($X, $Y) { $bmp = New-Object System.Drawing.Bitmap(1, 1); $gr = [System.Drawing.Graphics]::FromImage($bmp); $gr.CopyFromScreen($X, $Y, 0, 0, $bmp.Size); $c = $bmp.GetPixel(0, 0); $gr.Dispose(); $bmp.Dispose(); $c }
function Click($X, $Y) { [void][T]::SetCursorPos($X, $Y); Wait 80; [T]::mouse_event(2, 0, 0, 0, [IntPtr]::Zero); [T]::mouse_event(4, 0, 0, 0, [IntPtr]::Zero); Wait 350 }
function Press([byte]$Vk) { [T]::keybd_event($Vk, 0, 0, [IntPtr]::Zero); [T]::keybd_event($Vk, 0, 2, [IntPtr]::Zero); Wait 700 }
function Copy-Item2([string]$Text) { [System.Windows.Forms.Clipboard]::SetText($Text); Wait 700 }
function Covered { (Pixel 40 100).R -lt 45 }   # the overlay's dark bar instead of the game's green

# the overlay's saved place, so clicks land where the test expects
[IO.File]::WriteAllText("$tmp\settings.json", '{"x":16,"y":90,"size":1,"opacity":0.92}')
# Started like on Mads's PC: a file marked as downloaded, in a folder with awkward characters, under the policy that blocks
# downloaded scripts. The .cmd starts PowerShell and is gone, so the overlay's process is looked up.
$dl = "$tmp\Mads' hentede filer & ting (1)"; [void](New-Item -ItemType Directory $dl); $cmd = "$dl\Infernal-Army-Overlay (1).cmd"; Copy-Item $file $cmd
Set-Content -LiteralPath $cmd -Stream Zone.Identifier -Value "[ZoneTransfer]`r`nZoneId=3"
try { Set-ExecutionPolicy -Scope CurrentUser RemoteSigned -Force } catch { } # it complains that this shell itself has another policy
$env:PSExecutionPolicyPreference = $null  # or it would inherit this test's Bypass
function Start-Overlay {
    Start-Process cmd.exe -ArgumentList "/c `"`"$cmd`"`""
    for ($i = 0; $i -lt 50; $i++) {
        Wait 200; $c = @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -like '*env:IA_FILE*' -and $_.ProcessId -ne $script:Old })
        if ($c.Count) { $script:Old = $c[0].ProcessId; return [Diagnostics.Process]::GetProcessById($c[0].ProcessId) }
    }
    throw 'the .cmd did not start the overlay'
}
$env:IA_DATADIR = $tmp; $env:IA_LOG = $log; $env:IA_PRICES = "$tmp\prices.json"
$ov = Start-Overlay
try {
    $deadline = (Get-Date).AddSeconds(60)
    while (-not (Covered) -and (Get-Date) -lt $deadline -and -not $ov.HasExited) { Wait 300 }
    [void][T]::SetForegroundWindow($game.Handle); Wait 2500
    Check 'the game is in front' ([T]::GetForegroundWindow() -eq $game.Handle) $true
    Check 'the overlay shows over the game' (Covered) $true
    Shot '1-step-act1'
    Add-Log @((Area 33 'G3_3'), (L '[SCENE] Set Source [Jungle Ruins]'), (L ': Testchar (Infernalist) is now level 36')); Wait 2500
    Shot '2-step-act3'
    foreach ($t in 'gems', 'tree', 'gear', 'quests', 'prices') { Press 0x76; Shot "3-tab-$t" }
    $before = $script:Clicks; Click 60 330
    Check 'clicks on the text reach the game' ($script:Clicks - $before) 1
    $before = $script:Clicks; Click 52 150; Shot '4-after-tab-click'
    Check 'clicks on the bar do not' ($script:Clicks - $before) 0
    Click 361 111; Shot '4-settings'; Click 361 111
    Check 'the game keeps the keyboard' ([T]::GetForegroundWindow() -eq $game.Handle) $true
    [void][T]::SetCursorPos(600, 300)
    Copy-Item2 (Item 'Currency' 'Exalted Orb' '' 'Stack Size: 1,200/5000'); Shot '5-price-currency'
    $u = @($real.uniques.GetEnumerator() | Where-Object { $_.Value.Count -eq 1 -and $_.Value[0][3] -eq 0 })[0]
    Copy-Item2 (Item 'Unique' $u.Key $u.Value[0][0]); Shot '6-price-unique'
    Copy-Item2 (Item 'Rare' 'Doom Loop' 'Ruby Ring'); Shot '7-price-rare'
    [void][T]::SetCursorPos(900, 650); Wait 500; Check 'the popup closes when the mouse moves away' ((Pixel 640 330).G -gt 50) $true
    for ($i = 0; $i -lt 5; $i++) { Press 0x76 }; Shot '8-price-list'
    Add-Log @((Area 80 'MapBluff'), (L ': Testchar (Infernalist) is now level 96')); Wait 1800
    foreach ($t in 'step', 'gems', 'tree', 'gear', 'quests') { Press 0x76; Shot "9-endgame-$t" }
    Press 0x75; Check 'F6 hides it' (Covered) $false
    Press 0x75; Check 'F6 shows it again' (Covered) $true
    $other = New-Object System.Windows.Forms.Form; $other.Text = 'Notepad'; $other.StartPosition = 'Manual'; $other.Bounds = New-Object System.Drawing.Rectangle(600, 400, 300, 200); $other.Show(); $other.Activate(); Wait 1200
    Check 'it hides when another program is in front' (Covered) $false
    $other.Close(); [void][T]::SetForegroundWindow($game.Handle); Wait 1200
    Check 'and comes back with the game' (Covered) $true
    Check 'still running' $ov.HasExited $false
    # once more with downloads on: the picture should show prices of the last hours (not checked, needs the network)
    $ov.Kill(); $ov.WaitForExit()
    $env:IA_PRICES = $null; $ov = Start-Overlay
    Wait 9000; [void][T]::SetForegroundWindow($game.Handle); Wait 900; Copy-Item2 (Item 'Currency' 'Divine Orb' '' 'Stack Size: 3/10'); Shot 'x-online'
    Check 'still running with downloads' $ov.HasExited $false
} finally {
    if (-not $ov.HasExited) { $ov.Kill() }
    $game.Close()
}
if ($script:Failed) { Write-Host "$script:Failed failed"; exit 1 }
Write-Host 'all passed'
