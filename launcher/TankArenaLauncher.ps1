#requires -Version 5.1
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$script:gameRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$script:gameExe = Join-Path $script:gameRoot 'TankArenaDesktop.exe'
$script:manifestUrl = 'https://raw.githubusercontent.com/kastokoss/TankGame/main/launcher/manifest.json'
$script:rawBase = 'https://raw.githubusercontent.com/kastokoss/TankGame/main'
$script:updating = $false

$form = New-Object System.Windows.Forms.Form
$form.Text = 'Стальная арена · лаунчер'
$form.StartPosition = 'CenterScreen'
$form.ClientSize = New-Object System.Drawing.Size(480, 260)
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.MinimizeBox = $true
$form.BackColor = [System.Drawing.Color]::FromArgb(15, 24, 21)
$form.ForeColor = [System.Drawing.Color]::FromArgb(230, 238, 215)
$form.Font = New-Object System.Drawing.Font('Segoe UI', 10)

$title = New-Object System.Windows.Forms.Label
$title.Text = 'СТАЛЬНАЯ АРЕНА'
$title.Font = New-Object System.Drawing.Font('Segoe UI', 18, [System.Drawing.FontStyle]::Bold)
$title.ForeColor = [System.Drawing.Color]::FromArgb(224, 185, 87)
$title.Location = New-Object System.Drawing.Point(26, 22)
$title.Size = New-Object System.Drawing.Size(420, 38)
$form.Controls.Add($title)

$subtitle = New-Object System.Windows.Forms.Label
$subtitle.Text = 'Проверяю обновления игры при каждом запуске'
$subtitle.ForeColor = [System.Drawing.Color]::FromArgb(176, 190, 169)
$subtitle.Location = New-Object System.Drawing.Point(29, 68)
$subtitle.Size = New-Object System.Drawing.Size(420, 24)
$form.Controls.Add($subtitle)

$script:statusLabel = New-Object System.Windows.Forms.Label
$script:statusLabel.Text = 'Подключаюсь к GitHub…'
$script:statusLabel.Location = New-Object System.Drawing.Point(29, 112)
$script:statusLabel.Size = New-Object System.Drawing.Size(420, 28)
$form.Controls.Add($script:statusLabel)

$script:progressBar = New-Object System.Windows.Forms.ProgressBar
$script:progressBar.Location = New-Object System.Drawing.Point(29, 149)
$script:progressBar.Size = New-Object System.Drawing.Size(420, 12)
$script:progressBar.Style = 'Marquee'
$form.Controls.Add($script:progressBar)

$script:playButton = New-Object System.Windows.Forms.Button
$script:playButton.Text = 'Играть'
$script:playButton.Location = New-Object System.Drawing.Point(29, 185)
$script:playButton.Size = New-Object System.Drawing.Size(190, 46)
$script:playButton.Enabled = $false
$script:playButton.FlatStyle = 'Flat'
$script:playButton.BackColor = [System.Drawing.Color]::FromArgb(224, 185, 87)
$script:playButton.ForeColor = [System.Drawing.Color]::FromArgb(22, 27, 21)
$script:playButton.Font = New-Object System.Drawing.Font('Segoe UI', 11, [System.Drawing.FontStyle]::Bold)
$form.Controls.Add($script:playButton)

$script:checkButton = New-Object System.Windows.Forms.Button
$script:checkButton.Text = 'Проверить снова'
$script:checkButton.Location = New-Object System.Drawing.Point(236, 185)
$script:checkButton.Size = New-Object System.Drawing.Size(213, 46)
$script:checkButton.Enabled = $false
$script:checkButton.FlatStyle = 'Flat'
$script:checkButton.BackColor = [System.Drawing.Color]::FromArgb(32, 48, 41)
$script:checkButton.ForeColor = [System.Drawing.Color]::FromArgb(230, 238, 215)
$form.Controls.Add($script:checkButton)

function Get-Sha256([string]$Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Get-GameFileUrl([string]$Source, [string]$Version) {
    if ($Source -notmatch '^[A-Za-z0-9._/-]+$' -or $Source.Contains('..')) {
        throw 'В манифесте указан недопустимый путь к файлу.'
    }
    $escapedPath = (($Source -split '/') | ForEach-Object { [Uri]::EscapeDataString($_) }) -join '/'
    $escapedVersion = [Uri]::EscapeDataString($Version)
    return "$script:rawBase/$escapedPath?version=$escapedVersion"
}

function Invoke-UpdateCheck {
    if ($script:updating) { return }
    $script:updating = $true
    $script:playButton.Enabled = $false
    $script:checkButton.Enabled = $false
    $script:progressBar.Style = 'Marquee'
    $script:statusLabel.Text = 'Проверяю версию на GitHub…'
    $form.Refresh()
    $stageDir = Join-Path $script:gameRoot '.tankarena-update-staging'
    try {
        $manifestUri = $script:manifestUrl + '?t=' + [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
        $manifest = Invoke-RestMethod -Uri $manifestUri -TimeoutSec 25 -Headers @{ 'Cache-Control' = 'no-cache' }
        if (-not $manifest.version -or -not $manifest.files -or $manifest.files.Count -lt 1) {
            throw 'Манифест обновлений пуст или повреждён.'
        }
        if (Test-Path -LiteralPath $stageDir) {
            Remove-Item -LiteralPath $stageDir -Recurse -Force
        }
        New-Item -ItemType Directory -Path $stageDir -Force | Out-Null
        $pending = @()
        foreach ($asset in $manifest.files) {
            $target = [string]$asset.target
            $source = [string]$asset.source
            $expected = ([string]$asset.sha256).ToLowerInvariant()
            if ($target -notmatch '^[A-Za-z0-9._-]+$' -or $target -eq '.' -or $target -eq '..') {
                throw 'В манифесте указан недопустимый файл установки.'
            }
            if ($expected -notmatch '^[a-f0-9]{64}$') {
                throw "Для $target отсутствует корректная контрольная сумма."
            }
            $destination = Join-Path $script:gameRoot $target
            if ((Test-Path -LiteralPath $destination -PathType Leaf) -and (Get-Sha256 $destination) -eq $expected) {
                continue
            }
            $pending += [pscustomobject]@{ Source = $source; Target = $target; Hash = $expected; Destination = $destination }
        }
        if ($pending.Count -eq 0) {
            $script:statusLabel.Text = "Игра актуальна · версия $($manifest.version)"
        } else {
            $webClient = New-Object System.Net.WebClient
            $webClient.Headers.Add('User-Agent', 'TankArenaLauncher/1.0')
            foreach ($asset in $pending) {
                $script:statusLabel.Text = "Скачиваю $($asset.Target)…"
                $form.Refresh()
                $stagedFile = Join-Path $stageDir $asset.Target
                $webClient.DownloadFile((Get-GameFileUrl $asset.Source ([string]$manifest.version)), $stagedFile)
                if ((Get-Sha256 $stagedFile) -ne $asset.Hash) {
                    throw "Проверка файла $($asset.Target) не пройдена."
                }
            }
            foreach ($asset in $pending) {
                Move-Item -LiteralPath (Join-Path $stageDir $asset.Target) -Destination $asset.Destination -Force
            }
            $script:statusLabel.Text = "Обновлено · версия $($manifest.version)"
        }
        [System.IO.File]::WriteAllText((Join-Path $script:gameRoot '.tankarena-version'), [string]$manifest.version, [System.Text.Encoding]::UTF8)
    } catch {
        if ((Test-Path -LiteralPath $script:gameExe) -and (Test-Path -LiteralPath (Join-Path $script:gameRoot 'tank-game.html'))) {
            $script:statusLabel.Text = 'GitHub недоступен — можно запустить установленную версию.'
        } else {
            $script:statusLabel.Text = 'Не удалось скачать игру. Проверьте подключение к интернету.'
        }
    } finally {
        if (Test-Path -LiteralPath $stageDir) {
            Remove-Item -LiteralPath $stageDir -Recurse -Force -ErrorAction SilentlyContinue
        }
        $script:progressBar.Style = 'Blocks'
        $script:progressBar.Value = 100
        $script:playButton.Enabled = Test-Path -LiteralPath $script:gameExe
        $script:checkButton.Enabled = $true
        $script:updating = $false
        if (-not (Test-Path -LiteralPath $script:gameExe)) {
            $script:statusLabel.Text = 'Распакуйте архив полностью: не найден файл игры.'
        }
    }
}

$script:playButton.Add_Click({
    if (Test-Path -LiteralPath $script:gameExe) {
        Start-Process -FilePath $script:gameExe -WorkingDirectory $script:gameRoot
        $form.Close()
    }
})
$script:checkButton.Add_Click({ Invoke-UpdateCheck })
$form.Add_Shown({ Invoke-UpdateCheck })
[void]$form.ShowDialog()
