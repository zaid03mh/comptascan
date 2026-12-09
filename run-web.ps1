Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  Démarrage de ComptaScan Web (Angular 18)" -ForegroundColor Green
Write-Host "  URL : http://localhost:4200" -ForegroundColor Yellow
Write-Host "========================================================" -ForegroundColor Cyan
Set-Location "$PSScriptRoot\web"
npm start
