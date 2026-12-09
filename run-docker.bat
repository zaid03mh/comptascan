@echo off
title ComptaScan - Stack Docker Complete
echo ========================================================
echo   Demarrage de toute l'infrastructure (Docker Compose)
echo   PostgreSQL, RabbitMQ, MinIO, Redis, Traefik, Services
echo ========================================================
cd /d "%~dp0\infra"
docker compose up -d
pause
