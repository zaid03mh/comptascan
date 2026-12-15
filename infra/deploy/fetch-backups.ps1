# Rapatrie sur ce PC les sauvegardes du serveur (copie hors de la VM).
# À lancer régulièrement, par exemple une fois par semaine :
#   powershell -ExecutionPolicy Bypass -File infra\deploy\fetch-backups.ps1 -Ip 203.0.113.10
param(
    [Parameter(Mandatory = $true)][string]$Ip,
    [string]$User = "ubuntu",
    [string]$KeyPath = "$env:USERPROFILE\.ssh\ssh-key-2026-12-09.key",
    [string]$Destination = "$env:USERPROFILE\Documents\ComptaScan-sauvegardes"
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force $Destination | Out-Null
$key = $KeyPath -replace '\\', '/'
$target = "$User@$Ip"

# Seules les archives absentes en local sont téléchargées
$remote = & ssh -i $key -o StrictHostKeyChecking=accept-new $target "ls -1 ~/comptascan-backups/*.gz 2>/dev/null"
if ($LASTEXITCODE -ne 0 -or -not $remote) { throw "Aucune sauvegarde trouvée sur le serveur." }
$count = 0
foreach ($path in $remote) {
    $name = Split-Path $path -Leaf
    if (-not (Test-Path (Join-Path $Destination $name))) {
        & scp -i $key "${target}:$path" (Join-Path $Destination $name)
        if ($LASTEXITCODE -ne 0) { throw "Échec du téléchargement de $name" }
        $count++
    }
}
Write-Host "$count nouvelle(s) archive(s) dans $Destination"
