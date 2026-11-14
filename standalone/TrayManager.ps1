# ConvertX Arabic System Tray Manager
# Shows a tray icon with menu options while the server is running

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$rootDir = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$appUrl = "http://localhost:9876"

$trayIcon = New-Object System.Windows.Forms.NotifyIcon
$trayIcon.Text = "ConvertX Arabic"
$trayIcon.Icon = [System.Drawing.Icon]::ExtractAssociatedIcon((Get-Process -Id $pid).MainModule.FileName)

$menu = New-Object System.Windows.Forms.ContextMenuStrip

$openItem = New-Object System.Windows.Forms.ToolStripMenuItem
$openItem.Text = "Open ConvertX Arabic"
$openItem.Add_Click({ Start-Process $appUrl })
$menu.Items.Add($openItem)

$menu.Items.Add("-")

$statusItem = New-Object System.Windows.Forms.ToolStripMenuItem
$statusItem.Text = "Server: Running"
$statusItem.Enabled = $false
$menu.Items.Add($statusItem)

$menu.Items.Add("-")

$exitItem = New-Object System.Windows.Forms.ToolStripMenuItem
$exitItem.Text = "Exit"
$exitItem.Add_Click({
    $trayIcon.Visible = $false
    $trayIcon.Dispose()
    Stop-Process -Id $pid -Force
    [System.Windows.Forms.Application]::Exit()
})
$menu.Items.Add($exitItem)

$trayIcon.ContextMenuStrip = $menu
$trayIcon.Visible = $true

$trayIcon.ShowBalloonTip(3000, "ConvertX Arabic", "Server is running at $appUrl", [System.Windows.Forms.ToolTipIcon]::Info)

[System.Windows.Forms.Application]::Run()
