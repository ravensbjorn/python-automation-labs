$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\Ravensbjorn-Android-Control-Center"

if (Test-Path $InstallDir) {
    $confirm = Read-Host "Remove Ravensbjorn Android Control Center? (y/n)"
    if ($confirm -eq "y") {
        Remove-Item $InstallDir -Recurse -Force
        Write-Host "Uninstalled."
    }
} else {
    Write-Host "Installation not found."
}
