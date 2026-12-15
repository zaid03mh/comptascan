<#
Déploie ComptaScan sur la VM Oracle Cloud depuis Windows.

  .\infra\deploy\deploy.ps1 -Ip 1.2.3.4
  .\infra\deploy\deploy.ps1 -Ip 1.2.3.4 -Domain compta.mondomaine.ma

Premier lancement : génère infra\deploy\.env.prod (nouveaux secrets, jamais ceux du PC),
installe Docker et ouvre les ports sur la VM, puis construit et démarre la stack.
Lancements suivants : renvoie le code et redémarre ce qui a changé.
#>
param(
    [Parameter(Mandatory = $true)][string]$Ip,
    [string]$Domain = "",
    [string]$User = "ubuntu",
    [string]$KeyPath = "$env:USERPROFILE\.ssh\ssh-key-2026-12-09.key"
)

$ErrorActionPreference = "Stop"

# Les outils natifs (ssh, scp, tar) écrivent leur progression sur stderr : PowerShell 5.1
# la prendrait pour une erreur fatale. On juge leur succès sur $LASTEXITCODE.
function Invoke-Native([scriptblock]$Command, [string]$What) {
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try { & $Command 2>&1 | ForEach-Object { "$_" } } finally { $ErrorActionPreference = $previous }
    if ($LASTEXITCODE -ne 0) { throw "$What a échoué (code $LASTEXITCODE)." }
}
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
if (-not $Domain) { $Domain = "$Ip.sslip.io" }   # nom DNS gratuit qui pointe vers l'IP
$target = "$User@$Ip"
$sshOpts = @("-i", $KeyPath, "-o", "StrictHostKeyChecking=accept-new")

function New-Secret { -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 32 | ForEach-Object { [char]$_ }) }

# ── 1. Fichier .env de production ─────────────────────
$envProd = "$PSScriptRoot\.env.prod"
if (-not (Test-Path $envProd)) {
    Write-Host "== Création de .env.prod (nouveaux secrets)" -ForegroundColor Cyan
    $redis = New-Secret
    $values = [ordered]@{
        "POSTGRES_PASSWORD" = New-Secret
        "RABBITMQ_USER"     = "comptascan"
        "RABBITMQ_PASSWORD" = New-Secret
        "MINIO_ACCESS_KEY"  = "comptascan"
        "MINIO_SECRET_KEY"  = New-Secret
        "REDIS_PASSWORD"    = $redis
        "REDIS_URL"         = "redis://:$redis@redis:6379/0"
        "CORS_ORIGINS"      = "https://$Domain"
        "DOMAIN"            = $Domain
    }
    $lines = Get-Content "$root\.env" -Encoding UTF8 | Where-Object { $_ -notmatch '^(DOMAIN)=' }
    foreach ($key in $values.Keys) {
        $found = $false
        $lines = $lines | ForEach-Object {
            if ($_ -match "^$key=") { $found = $true; "$key=$($values[$key])" } else { $_ }
        }
        if (-not $found) { $lines += "$key=$($values[$key])" }
    }
    # Écrit en UTF-8 sans BOM et fins de ligne LF (lu par docker compose sous Linux)
    [IO.File]::WriteAllText($envProd, (($lines -join "`n") + "`n"), (New-Object Text.UTF8Encoding $false))
}

# ── 2. Archive du code (fichiers suivis + nouveaux non ignorés, sans secrets) ──
Write-Host "== Préparation de l'archive" -ForegroundColor Cyan
$list = Join-Path $env:TEMP "comptascan-files.txt"
$archive = Join-Path $env:TEMP "comptascan.tar.gz"
Push-Location $root
try {
    git ls-files -co --exclude-standard | Where-Object { Test-Path $_ -PathType Leaf } |
        Set-Content -Path $list -Encoding ASCII
    Invoke-Native { tar -czf $archive -T $list } "La création de l'archive"
} finally { Pop-Location }

# ── 3. Envoi et déploiement ─────────────────────────────
Write-Host "== Envoi vers $target" -ForegroundColor Cyan
Invoke-Native { scp @sshOpts $archive "${target}:/tmp/comptascan.tar.gz" } "L'envoi du code"
Invoke-Native { scp @sshOpts $envProd "${target}:/tmp/comptascan.env" } "L'envoi de .env.prod"

$remote = @'
set -e
mkdir -p ~/comptascan
cd ~/comptascan
# Remplace le code en gardant les données propres au serveur (.env, clés, conf Traefik générée)
find . -mindepth 1 -maxdepth 1 ! -name .env ! -name infra -exec rm -rf {} +
find infra -mindepth 1 -maxdepth 1 ! -name keys -exec rm -rf {} + 2>/dev/null || true
tar -xzf /tmp/comptascan.tar.gz
[ -f .env ] || mv /tmp/comptascan.env .env
rm -f /tmp/comptascan.tar.gz /tmp/comptascan.env
chmod 600 .env
sed -i 's/\r$//' infra/deploy/*.sh
command -v docker >/dev/null 2>&1 || bash infra/deploy/setup-server.sh
bash infra/deploy/deploy.sh
'@
$remoteScript = $remote -replace "`r", ""
Invoke-Native { ssh @sshOpts $target $remoteScript } "Le déploiement sur le serveur"

Write-Host ""
Write-Host "Application : https://$Domain" -ForegroundColor Green
Write-Host "Mobile      : adresse du serveur = https://$Domain" -ForegroundColor Green
