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
    [string]$KeyPath = "$env:USERPROFILE\.ssh\ssh-key-2026-12-09.key",
    # Déployer malgré des modifications non commitées (déconseillé : la version en ligne
    # ne correspondrait à aucun commit et ne pourrait pas être reconstruite)
    [switch]$AllowDirty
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
$bundle = Join-Path $env:TEMP "comptascan.bundle"
Push-Location $root
try {
    # Ce qui tourne en ligne doit correspondre à un commit, sinon impossible de revenir en arrière
    $dirty = git status --porcelain
    if ($dirty -and -not $AllowDirty) {
        throw "Modifications non commitées ($(@($dirty).Count) fichier(s)). Commitez avant de déployer, ou relancez avec -AllowDirty."
    }
    $revision = (git rev-parse --short HEAD).Trim()
    if ($dirty) { $revision = "$revision-modifie" }

    git ls-files -co --exclude-standard | Where-Object { Test-Path $_ -PathType Leaf } |
        Set-Content -Path $list -Encoding ASCII
    Invoke-Native { tar -czf $archive -T $list } "La création de l'archive"

    # Copie complète de l'historique git, conservée sur la VM : le dépôt n'a pas d'autre copie
    # hors de ce PC. Restauration : git clone comptascan-AAAA-MM-JJ.bundle comptascan
    Invoke-Native { git bundle create $bundle --all } "La copie de l'historique git"
} finally { Pop-Location }

# ── 3. Envoi et déploiement ─────────────────────────────
Write-Host "== Envoi vers $target" -ForegroundColor Cyan
Invoke-Native { scp @sshOpts $archive "${target}:/tmp/comptascan.tar.gz" } "L'envoi du code"
Invoke-Native { scp @sshOpts $envProd "${target}:/tmp/comptascan.env" } "L'envoi de .env.prod"
Invoke-Native { scp @sshOpts $bundle "${target}:/tmp/comptascan.bundle" } "L'envoi de l'historique git"

$remote = @'
set -e
STAMP="$(date +%Y-%m-%d_%H%M)"
mkdir -p ~/comptascan ~/comptascan-releases ~/comptascan-git
chmod 700 ~/comptascan-releases ~/comptascan-git
mv /tmp/comptascan.bundle ~/comptascan-git/comptascan-$STAMP.bundle
ls -1t ~/comptascan-git/*.bundle | tail -n +6 | xargs -r rm -f   # 5 dernières copies
cd ~/comptascan
# Garde la version actuelle pour pouvoir revenir en arrière (infra/deploy/rollback.sh)
if [ -f infra/docker-compose.yml ]; then
  PREV="$(cat REVISION 2>/dev/null || echo inconnue)"
  tar -czf ~/comptascan-releases/${STAMP}_${PREV}.tar.gz --exclude=./.env --exclude=./infra/keys \
      --exclude=./infra/traefik/traefik.prod.yml .
  ls -1t ~/comptascan-releases/*.tar.gz | tail -n +4 | xargs -r rm -f   # 3 dernières versions
fi
# Remplace le code en gardant les données propres au serveur (.env, clés, conf Traefik générée)
find . -mindepth 1 -maxdepth 1 ! -name .env ! -name infra -exec rm -rf {} +
find infra -mindepth 1 -maxdepth 1 ! -name keys -exec rm -rf {} + 2>/dev/null || true
tar -xzf /tmp/comptascan.tar.gz
echo "__REVISION__" > REVISION
[ -f .env ] || mv /tmp/comptascan.env .env
rm -f /tmp/comptascan.tar.gz /tmp/comptascan.env
chmod 600 .env
sed -i 's/\r$//' infra/deploy/*.sh
command -v docker >/dev/null 2>&1 || bash infra/deploy/setup-server.sh
bash infra/deploy/deploy.sh
'@
$remoteScript = ($remote -replace "`r", "") -replace "__REVISION__", $revision
Invoke-Native { ssh @sshOpts $target $remoteScript } "Le déploiement sur le serveur"

Write-Host ""
Write-Host "Version     : $revision" -ForegroundColor Green
Write-Host "Application : https://$Domain" -ForegroundColor Green
Write-Host "Mobile      : adresse du serveur = https://$Domain" -ForegroundColor Green
