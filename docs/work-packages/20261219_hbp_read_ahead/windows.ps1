# Manual Windows PowerShell 5.1 trial. Run from a fresh local study directory.
$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
$culture = [Globalization.CultureInfo]::InvariantCulture
$references = @{}
New-Item -ItemType Directory -Name results | Out-Null

function Invoke-WatershedTrial([string]$deck, [string]$mode, [int]$round, [switch]$hold) {
    $name = "$deck-$round-$mode"
    $exe = if ($mode -eq 'control') { 'control' } else { 'reader' }
    $out = Join-Path $root "results\$name"
    $arguments = "watershed $deck\runs\pw0.run.toml results\$name --threads 8"
    if ($mode -eq 'floor') { $arguments += ' --pass-memory-mib 512' }
    if ($mode -eq 'explicit') { $arguments += ' --pass-memory-mib 1024' }

    $process = New-Object System.Diagnostics.Process
    $process.StartInfo.FileName = Join-Path $root "$exe.exe"
    $process.StartInfo.WorkingDirectory = $root
    $process.StartInfo.Arguments = $arguments
    $process.StartInfo.UseShellExecute = $false
    $process.StartInfo.RedirectStandardError = $true
    $stream = [IO.File]::Open("$out.err", 'CreateNew', 'Write')
    $handle = $null
    $peak = 0L
    $staged = $null
    try {
        $watch = [Diagnostics.Stopwatch]::StartNew()
        [void]$process.Start()
        # Preserve the original bytes even when PowerShell defaults to UTF-16.
        $copy = $process.StandardError.BaseStream.CopyToAsync($stream)
        while (!$process.WaitForExit(100)) {
            $process.Refresh()
            try {
                $peak = [Math]::Max($peak, $process.PeakWorkingSet64)
            } catch [InvalidOperationException] {
                if (!$process.HasExited) { throw }
                break
            }
            if ((!$staged -or ($hold -and !$handle)) -and (Test-Path $out)) {
                $water = Get-ChildItem -LiteralPath $out -Filter chnwb.parquet -File -Recurse -Force
                if ($water -and !$staged) {
                    $staged = $watch.Elapsed.TotalSeconds.ToString('F3', $culture)
                }
                if ($hold -and $water) {
                    # NTFS directory entries can still show zero bytes during writes.
                    $share = [IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete
                    $report = [IO.File]::Open($water.FullName, 'Open', 'Read', $share)
                    try { $bytes = $report.Length } finally { $report.Dispose() }
                    if ($bytes -gt 8192) {
                        $handle = [IO.File]::Open("$root\$deck\output\H1.hbp", 'Open', 'Read', 'None')
                    }
                }
            }
        }
        $process.WaitForExit()
        $watch.Stop()
        [void]$copy.GetAwaiter().GetResult()
        $code = $process.ExitCode
    } finally {
        if ($handle) { $handle.Dispose() }
        $stream.Dispose()
        $process.Dispose()
    }
    if (!$staged) { throw "No staged water report on $name (exit $code)" }
    if ($hold -and !$handle) { throw "Missed the file lock on $name" }
    if ($hold -and $mode -eq 'floor') {
        if ($code -ne 1 -or !(Select-String -Path "$out.err" -Pattern 'HBP hill 1 year 3:.*os error 32' -Quiet)) {
            throw "Expected a sharing violation on $name"
        }
        if ((Test-Path $out) -and (Get-ChildItem $out -Force)) { throw "Partial publication on $name" }
    } else {
        if ($code -ne 0) { throw "Exit $code from $name" }
        $files = @(Get-ChildItem "$out\interchange" -File | Sort-Object Name)
        if ($files.Count -ne 15) { throw "Unexpected report count on $name" }
        $hashes = foreach ($file in $files) {
            (Get-FileHash $file.FullName).Hash + '  interchange/' + $file.Name
        }
        $hashes += (Get-FileHash "$out.err").Hash + '  terminal.err'
        if ($mode -eq 'control' -and $round -eq 1) {
            $references[$deck] = $hashes
            $hashes | Set-Content "results\$deck.sha256" -Encoding Ascii
        } elseif (Compare-Object $references[$deck] $hashes) {
            throw "Control mismatch on $name"
        }
    }
    $seconds = $watch.Elapsed.TotalSeconds.ToString('F3', $culture)
    "$deck,$round,$mode,$staged,$seconds,$peak,$code" | Add-Content 'results\trials.csv' -Encoding Ascii
}

'deck,round,mode,staged_s,wall_s,peak_working_set_bytes,exit' | Set-Content 'results\trials.csv' -Encoding Ascii
foreach ($round in 1..3) {
    $order = @('control', 'floor', 'default')
    if ($round -eq 2) { [array]::Reverse($order) }
    foreach ($mode in $order) { Invoke-WatershedTrial nominal $mode $round }
}
Invoke-WatershedTrial nominal explicit 4
Invoke-WatershedTrial wide control 1
Invoke-WatershedTrial wide floor 1 -hold
Invoke-WatershedTrial wide floor 2
Invoke-WatershedTrial wide explicit 2 -hold
