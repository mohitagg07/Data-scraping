$wsh = New-Object -ComObject WScript.Shell
$recentFolder = [System.IO.Path]::Combine($env:APPDATA, 'Microsoft\Windows\Recent')
$files = Get-ChildItem -Path $recentFolder -Filter "*.lnk"

foreach ($f in $files) {
    if ($f.Name -match "sample|north|central|without") {
        try {
            $shortcut = $wsh.CreateShortcut($f.FullName)
            Write-Output "LINK: $($f.Name)"
            Write-Output "TARGET: $($shortcut.TargetPath)"
            Write-Output "EXISTS: $(Test-Path $shortcut.TargetPath)"
            Write-Output "---"
        } catch {
            Write-Output "ERROR on $($f.Name): $_"
        }
    }
}
