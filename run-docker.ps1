Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  Démarrage de l'infrastructure Docker ComptaScan" -ForegroundColor Green
Write-Host "  PostgreSQL, RabbitMQ, MinIO, Redis, Traefik, Services" -ForegroundColor Yellow
Write-Host "========================================================" -ForegroundColor Cyan
Set-Location "$PSScriptRoot\infra"
docker compose --env-file ../.env up -d --build
