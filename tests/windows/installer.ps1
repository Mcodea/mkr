# Recette de l'installateur ORIAS (MSI par utilisateur, non signé) : installation propre, démarrage, mise à niveau, refus de rétrogradation,
# désinstallation, conservation des données de l'utilisateur. Chaque contrôle échoue explicitement ; rien n'est supposé.
param(
    [Parameter(Mandatory = $true)][string]$MsiOld,
    [Parameter(Mandatory = $true)][string]$MsiNew,
    [Parameter(Mandatory = $true)][string]$LogDirectory
)
$ErrorActionPreference = 'Stop'
# msiexec refuses paths mixing / and \ (code 1619): normalise.
$MsiOld = (Resolve-Path $MsiOld).Path
$MsiNew = (Resolve-Path $MsiNew).Path
New-Item -ItemType Directory -Force -Path $LogDirectory | Out-Null
$installDir = Join-Path $env:LOCALAPPDATA 'Programs\ORIAS'
$dataDir = Join-Path $env:LOCALAPPDATA 'MKR'
$exe = Join-Path $installDir 'Mkr.Desktop.exe'
$shortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'ORIAS.lnk'

function Run-Msi($arguments, $logName) {
    $log = Join-Path $LogDirectory $logName
    $p = Start-Process msiexec.exe -ArgumentList (@('/qn', '/norestart', '/l*v', "`"$log`"") + $arguments) -Wait -PassThru
    return $p.ExitCode
}
function Installed-Version() {
    # The "Installed apps" entry lives under HKCU for a per-user package; HKLM (both views) is also searched and reported, never assumed.
    foreach ($root in @('HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall',
                        'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall')) {
        $entry = Get-ChildItem $root -ErrorAction SilentlyContinue | Where-Object { (Get-ItemProperty $_.PSPath).DisplayName -eq 'ORIAS' } | Select-Object -First 1
        if ($null -ne $entry) { Write-Output "(entrée de désinstallation : $root)" | Out-Host; return (Get-ItemProperty $entry.PSPath).DisplayVersion }
    }
    return $null
}
function Start-Installed($label) {
    # The installed application must start with its own runtimes: PATH is reduced to the Windows system folders (no Python, no dotnet found through PATH).
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = $exe
    $info.UseShellExecute = $false
    $info.EnvironmentVariables['PATH'] = "$env:SystemRoot\system32;$env:SystemRoot"
    foreach ($variable in @('DOTNET_ROOT', 'DOTNET_ROOT(x86)', 'PYTHONHOME', 'PYTHONPATH')) { $info.EnvironmentVariables.Remove($variable) }
    $info.EnvironmentVariables['MKR_LANGUAGE'] = 'fr'
    $process = [System.Diagnostics.Process]::Start($info)
    $until = [DateTime]::UtcNow.AddSeconds(45)
    while ([DateTime]::UtcNow -lt $until) {
        if ($process.HasExited) { throw "$label : l'application installée s'est arrêtée (code $($process.ExitCode))." }
        $process.Refresh()
        if ($process.MainWindowTitle -like 'ORIAS*') { break }
        Start-Sleep -Milliseconds 500
    }
    if ($process.MainWindowTitle -notlike 'ORIAS*') { Stop-Process -Id $process.Id -Force; throw "$label : fenêtre ORIAS non apparue (titre : '$($process.MainWindowTitle)')." }
    Write-Output "$label : démarrage de l'application installée réussi (fenêtre « $($process.MainWindowTitle) »)."
    Stop-Process -Id $process.Id -Force
    $process.WaitForExit()
}

if (Test-Path $installDir) { throw "Poste non vierge : $installDir existe déjà." }
# Data of the user, created before any installation: it must survive everything below.
New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
$marker = Join-Path $dataDir 'marqueur-utilisateur.txt'
'données utilisateur de la recette' | Set-Content $marker -Encoding utf8
$markerHash = (Get-FileHash $marker -Algorithm SHA256).Hash

# 1. Clean install of the old version.
$code = Run-Msi @('/i', "`"$MsiOld`"") 'install-ancienne.log'
if ($code -ne 0) { throw "Installation propre : msiexec a renvoyé $code." }
if (!(Test-Path $exe)) { throw "Installation propre : $exe absent." }
foreach ($part in @('python\python.exe', 'engine\mkr_engine.py', 'build-info.json')) {
    if (!(Test-Path (Join-Path $installDir $part))) { throw "Installation propre : $part absent." }
}
if (!(Test-Path $shortcut)) { throw "Installation propre : raccourci du menu Démarrer absent ($shortcut)." }
$oldVersion = Installed-Version
if (!$oldVersion) { throw 'Installation propre : entrée « Programmes et fonctionnalités » absente.' }
Write-Output "Installation propre : version $oldVersion, fichiers et raccourci présents (le runner CI est administrateur : l absence de droits administrateur n est pas démontrée)."
Start-Installed 'Installation propre'

# 2. Reinstalling the same version is accepted.
$code = Run-Msi @('/i', "`"$MsiOld`"") 'reinstall-ancienne.log'   # same version: a reinstall, accepted
if ($code -ne 0) { throw "Réinstallation de la même version : msiexec a renvoyé $code." }

# 3. Upgrade to the new version: user data and projects preserved, program replaced.
$code = Run-Msi @('/i', "`"$MsiNew`"") 'mise-a-niveau.log'
if ($code -ne 0) { throw "Mise à niveau : msiexec a renvoyé $code." }
$newVersion = Installed-Version
if ($newVersion -eq $oldVersion -or !$newVersion) { throw "Mise à niveau : version inchangée ($oldVersion → $newVersion)." }
if (!(Test-Path $exe)) { throw 'Mise à niveau : application absente après mise à niveau.' }
if (!(Test-Path $marker) -or (Get-FileHash $marker -Algorithm SHA256).Hash -ne $markerHash) { throw "Mise à niveau : les données de l'utilisateur ont été modifiées ou supprimées." }
Write-Output "Mise à niveau : $oldVersion → $newVersion, données de l'utilisateur intactes (empreinte identique)."
Start-Installed 'Après mise à niveau'

# 4. Downgrade refused.
$code = Run-Msi @('/i', "`"$MsiOld`"") 'retrogradation.log'
if ($code -eq 0) { throw "Rétrogradation : acceptée alors qu'une version plus récente est installée." }
if ((Installed-Version) -ne $newVersion) { throw 'Rétrogradation refusée mais la version installée a changé.' }
Write-Output "Rétrogradation refusée (code $code), version installée inchangée."

# 5. Uninstall: program removed, user data kept.
$code = Run-Msi @('/x', "`"$MsiNew`"") 'desinstallation.log'
if ($code -ne 0) { throw "Désinstallation : msiexec a renvoyé $code." }
if (Test-Path $exe) { throw 'Désinstallation : Mkr.Desktop.exe est resté installé.' }
if (Test-Path $shortcut) { throw 'Désinstallation : le raccourci est resté.' }
if (Installed-Version) { throw "Désinstallation : l'entrée « Programmes et fonctionnalités » est restée." }
if (!(Test-Path $marker) -or (Get-FileHash $marker -Algorithm SHA256).Hash -ne $markerHash) { throw "Désinstallation : les données de l'utilisateur ont été touchées." }
$left = if (Test-Path $installDir) { @(Get-ChildItem $installDir -Recurse -File).Count } else { 0 }
Write-Output "Désinstallation : programme et raccourci retirés, données de l'utilisateur conservées ; fichiers résiduels dans le dossier d'installation : $left (générés à l'exécution : voir la documentation)."
Write-Output 'Installateur : recette réussie (installation propre, démarrage, mise à niveau, refus de rétrogradation, désinstallation).'
