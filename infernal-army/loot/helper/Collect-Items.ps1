<#
Collect Items: a small helper for the "Full tab" price list in the Infernal Army guide.

Run it: right-click this file and pick "Run with PowerShell". Close the window to stop it.

What it does: while its window is open it looks at the clipboard four times a second. When you copy an item in
Path of Exile 2 (hover it and press Ctrl+C) it adds the text to a list. "Copy all" puts the whole list on the
clipboard, ready to paste into the guide's Price check page.

What it does not do: it sends no keys or clicks, never reads the game, the screen or any file, and never goes online.
Clipboard text that is not a copied item is ignored and not kept.
#>
param([switch]$NoWindow)  # -NoWindow only loads the functions (used by the tests)

$script:Items = New-Object System.Collections.Generic.List[string]
$script:Last = ''

function Test-ItemText([string]$Text) {
    return ($Text -match '(?m)^Item Class:\s*\S') -and ($Text -match '(?m)^Rarity:\s*\S')
}

# Returns the item's name when the text is a new item, 'again' for one already listed, or '' for anything else.
function Add-ItemText([string]$Text) {
    if ([string]::IsNullOrEmpty($Text) -or $Text -ceq $script:Last) { return '' }
    $script:Last = $Text
    if (-not (Test-ItemText $Text)) { return '' }
    $clean = $Text.Replace("`r", '').Trim()
    # more than one item means it is a list this helper made: don't collect it again
    if ([regex]::Matches($clean, '(?m)^Item Class:').Count -ne 1) { return '' }
    if ($script:Items.Contains($clean)) { return 'again' }
    $script:Items.Add($clean)
    $m = [regex]::Match($clean, '(?m)^Rarity:.*\n(.+)$')
    if ($m.Success) { return $m.Groups[1].Value.Trim() }
    return 'item'
}

function Get-AllItems {
    return ($script:Items -join "`r`n`r`n") + "`r`n"
}

if ($NoWindow) { return }

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$form = New-Object System.Windows.Forms.Form
$form.Text = 'Collect items'
$form.ClientSize = New-Object System.Drawing.Size(270, 118)
$form.FormBorderStyle = 'FixedSingle'
$form.MaximizeBox = $false
$form.TopMost = $true
$form.BackColor = [System.Drawing.Color]::FromArgb(20, 17, 16)
$form.ForeColor = [System.Drawing.Color]::FromArgb(239, 231, 220)

$count = New-Object System.Windows.Forms.Label
$count.Location = New-Object System.Drawing.Point(12, 10)
$count.Size = New-Object System.Drawing.Size(246, 24)
$count.Font = New-Object System.Drawing.Font('Segoe UI', 12)
$count.Text = '0 items'
$form.Controls.Add($count)

$info = New-Object System.Windows.Forms.Label
$info.Location = New-Object System.Drawing.Point(12, 38)
$info.Size = New-Object System.Drawing.Size(246, 22)
$info.AutoEllipsis = $true
$info.Text = 'Hover an item and press Ctrl+C'
$form.Controls.Add($info)

$copy = New-Object System.Windows.Forms.Button
$copy.Location = New-Object System.Drawing.Point(12, 72)
$copy.Size = New-Object System.Drawing.Size(120, 34)
$copy.FlatStyle = 'Flat'
$copy.Text = 'Copy all'
$form.Controls.Add($copy)

$reset = New-Object System.Windows.Forms.Button
$reset.Location = New-Object System.Drawing.Point(138, 72)
$reset.Size = New-Object System.Drawing.Size(120, 34)
$reset.FlatStyle = 'Flat'
$reset.Text = 'Start over'
$form.Controls.Add($reset)

function Update-Count {
    $n = $script:Items.Count
    if ($n -eq 1) { $count.Text = '1 item' } else { $count.Text = "$n items" }
}

# Anything already on the clipboard was copied before the helper started: skip it.
try { $script:Last = [System.Windows.Forms.Clipboard]::GetText() } catch { }

$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 250
$timer.Add_Tick({
    # another program can hold the clipboard for a moment: the next tick tries again
    try { $text = [System.Windows.Forms.Clipboard]::GetText() } catch { return }
    $r = Add-ItemText $text
    if ($r -eq 'again') { $info.Text = 'Already in the list' }
    elseif ($r) { $info.Text = "Added: $r"; Update-Count }
})

$copy.Add_Click({
    if ($script:Items.Count -eq 0) { $info.Text = 'Nothing copied yet'; return }
    $all = Get-AllItems
    try {
        [System.Windows.Forms.Clipboard]::SetText($all)
        $script:Last = $all
        $info.Text = 'Copied. Paste it in the guide (Ctrl+V)'
    } catch { $info.Text = 'The clipboard was busy, try again' }
})

$reset.Add_Click({
    $script:Items.Clear()
    Update-Count
    $info.Text = 'Hover an item and press Ctrl+C'
})

$form.Add_Shown({ $timer.Start() })
$form.Add_FormClosed({ $timer.Stop() })
[void]$form.ShowDialog()
