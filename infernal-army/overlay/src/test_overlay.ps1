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

$a = New-Object Windows.Point(100, 50); $b = New-Object Windows.Point(40, 850)
$f = [IaOverlay.Fit]::Two($a, (New-Object Windows.Point(30, 15)), $b, (New-Object Windows.Point(18, 175)))
Check 'two points give the zoom' ('{0:0.###} {1:0.#} {2:0.#}' -f $f.k, $f.x, $f.y) ('{0:0.###} {1:0.#} {2:0.#}' -f 0.2, 10, 5)
Check 'two wrong points are refused' ($null -eq [IaOverlay.Fit]::Two($a, (New-Object Windows.Point(30, 15)), $b, (New-Object Windows.Point(200, 20)))) $true
$h = New-State; [void]$h.Line((Area 46 'MapHideoutShoreline_Claimable')); Check 'claiming a hideout is not a map' $h.Cur.maps $false

$w = New-State; [void]$w.Line((L ': T (Witch) is now level 9'))
$one = [IaOverlay.Plan]::Of($g, 1, $w.Cur.taken); Check 'without passives in the log the stage before counts' "$($one.known) $($one.have.Count)" 'False 6'
$ids = @($g.stages[0].path | ForEach-Object { $g.tree.ids[$_] })
foreach ($x in $ids) { [void]$w.Line((L "Successfully allocated passive skill id: $x, name: X")) }
[void]$w.Line((L '#Someone: ] Successfully unallocated passive')); [void]$w.Line((L "Successfully unallocated passive skill id: $($ids[0]), name: X"))
$one = [IaOverlay.Plan]::Of($g, 1, $w.Cur.taken); Check 'passives from the log' "$($one.known) $($one.have.Count)" 'True 5'
[void]$w.Line((L "Successfully allocated passive skill id: $($ids[0]), name: X"))
$one = [IaOverlay.Plan]::Of($g, 1, $w.Cur.taken)
Check 'the way starts next to what you have' (@($g.tree.links | ForEach-Object -Begin { $k = 0; $prev = 0; $hit = 0 } -Process { if ($k++ % 2) { if (($one.next[0] -eq $_ -and $one.have.Contains($prev)) -or ($one.next[0] -eq $prev -and $one.have.Contains($_))) { $hit++ } } else { $prev = $_ } } -End { $hit -gt 0 })) 'True'
Check 'and ends at the first big one' ($one.next[$one.next.Count - 1] -eq $one.big[0]) $true

# what a real level 70 character's log says, in order (+ taken, - refunded)
$real70 = '+spells18 +spells15 +spell_criticals2__ +spell_criticals1 +witch_sorceress_notable1 +elemental14 +cold2 +cold34 +sorcerer_start2 +elemental15 +intelligence15 +intelligence35_ +spells53 +spells57 +spells55 +intelligence16 +intelligence86 +minion_defence20 +minion_defence18 +minion_defence13 +minion_offence25 +minion_offence21_ +intelligence83 +intelligence37 +intelligence38 +intelligence2 +minion_offence18 +minion_offence19 +minion_defence21 +intelligence49 +attributes53 +auras8 +auras6 +auras19 +attributes14 +attributes13 +attributes83 +intelligence41__ +minion_reservation6 +minion_reservation7_ +minion_reservation2___ +intelligence51 +minion_offence7 +minion_offence9 +minion_offence10_ +minion_offence11 +minion_offence12_ +minion_offence14 +minion_offence17 +minion_offence39 +minion_reservation8 +minion_reservation10 +minion_offence41 +minion_offence42 +minion_offence46 +minion_offence48 +attributes33 +intelligence48 +attributes78 +intelligence47 +minion_defence31 +minion_defence33 +minion_defence35 +minion_reservation1 +minion_reservation5 +minion_reservation4 +intelligence17 +energy_shield11 +minion_defence9 +intelligence18 +energy_shield37 +intelligence19 +witch_sorceress_notable2 +minion_offence26 +minion_offence20 +minion_defence15 +intelligence84 +energy_shield12 -energy_shield12 +energy_shield10_ -intelligence19 -intelligence18 +energy_shield12 +energy_shield16 +energy_shield35 +jewel_slot2006 +minion_reservation14 +energy_shield42__ +energy_shield43 +energy_shield38 +stun_threshold_from_energy_shield8 +stun_threshold_from_energy_shield12 +intelligence71 +minion_offence6 +minion_offence5 +minion_offence3 +minion_offence40'.Split(' ') | ForEach-Object { L "Successfully $(if ($_[0] -eq '-') { 'un' })allocated passive skill id: $($_.Substring(1)), name: X" }
$c = New-State; [void]$c.Line((L ': T (Witch) is now level 2')); foreach ($x in $real70) { [void]$c.Line($x) }
$r5 = [IaOverlay.Plan]::Of($g, 4, $c.Cur.taken)
Check 'real log: taken, to take, to refund' "$($r5.have.Count) $($r5.path.Count - $r5.have.Count) $($r5.gone.Count)" '86 27 5'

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
    Add-Log (@((L ': Second (Witch) is now level 2')) + $real70 + (L '[SCENE] Set Source [The Ziggurat Refuge]') + (L ': Second (Infernalist) is now level 70'), (Area 80 'MapBluff'), (L '[SCENE] Set Source [Bluff]')); Wait 1500
    Shot 'r0'; for ($i = 0; $i -lt 3; $i++) { Press 0x76; Shot "r$($i + 1)" }
    # the path over a stand-in for the game's tree: grey dots where the game would draw its passives
    $tr = $g.tree; $k = 0.062; $ox = 1000 - 15300 * $k; $oy = 60
    function At($i) { [int]($tr.nodes[$i][0] * $script:k + $script:ox), [int]($tr.nodes[$i][1] * $script:k + $script:oy) }
    $script:k = $k; $script:ox = $ox; $script:oy = $oy
    $game.Add_Paint({ param($o, $e) foreach ($q in $tr.nodes) { $r = $(if ($q[2] -gt 0) { 4 } else { 2 }); $e.Graphics.FillEllipse([System.Drawing.Brushes]::Gray, [int]($q[0] * $script:k + $script:ox) - $r, [int]($q[1] * $script:k + $script:oy) - $r, 2 * $r, 2 * $r) } })
    $game.Refresh(); Wait 300
    # a passive that is new at this stage, and the ring's pixel 9 or 5 to its left
    $plan = [IaOverlay.Plan]::Of($g, $g.steps[[IaOverlay.Follow]::StepFor($g, (& { $z = New-State; [void]$z.Line((Area 80 'MapBluff')); [void]$z.Line((L ': T (Witch) is now level 70')); $z.Cur }))].stage, $c.Cur.taken)
    $new = $plan.big[$plan.big.Count - 1]
    function Ringed { $c = At $new; foreach ($d in 8, 9, 10) { $p = Pixel ($c[0] - $d) $c[1]; if ($p.R -gt 200 -and $p.G -lt 170 -and $p.B -lt 90) { return $true } }; $false }
    function Point-At($i) { $c = At $i; [void][T]::SetCursorPos($c[0], $c[1]); Wait 120 }
    Press 0x78; Shot 'p1-hint'
    Point-At $tr.anchors[0]; Press 0x78; Check 'nothing drawn after one point the first time' (Ringed) $false
    Point-At $tr.anchors[1]; Press 0x78; Shot 'p2-path'; Check 'the path sits on the passives' (Ringed) $true
    $before = $script:Clicks; Click 700 500; Check 'clicks go through the path' ($script:Clicks - $before) 1
    Press 0x78; Check 'F9 removes it' (Ringed) $false
    $script:ox += 40; $script:oy += 25; $game.Refresh(); Wait 300
    Press 0x78; Point-At $tr.anchors[0]; Press 0x78; Check 'one point is enough the next time' (Ringed) $true
    $script:k *= 0.9; $game.Refresh(); Wait 300; Point-At $tr.anchors[0]; Press 0x78; Check 'pointing away from the second passive removes it' (Ringed) $false
    Press 0x78; Press 0x78; Point-At $tr.anchors[1]; Press 0x78; Shot 'p3-new-zoom'; Check 'a second point fixes a new zoom' (Ringed) $true
    [void][T]::SetCursorPos(700, 700); Press 0x78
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
