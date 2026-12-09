# ComptaScan – Application Comptable

Monorepo pour l'application de gestion comptable : backend (FastAPI), web (Angular), mobile (Flutter).

## Architecture

| Couche | Choix |
|---|---|
| Mobile client | Flutter 3, Riverpod, Dio, go_router, camera, firebase_messaging |
| Web comptable | Angular 18 (standalone), Angular Material, RxJS |
| Backend | FastAPI (Python 3.12), Pydantic v2, SQLAlchemy 2, Alembic |
| Infra | Traefik, PostgreSQL, RabbitMQ, MinIO, Redis, Docker Compose |
| IA | OpenCV + PaddleOCR, LLM via Ollama |

## Démarrage rapide

```bash
cp .env.example .env
# Générer les clés RS256
mkdir -p infra/keys
openssl genrsa -out infra/keys/private.pem 2048
openssl rsa -in infra/keys/private.pem -pubout -out infra/keys/public.pem

# Lancer l'infrastructure
cd infra
docker compose up -d
```

## Structure

```
app-comptable/
├── infra/           # Docker Compose, Traefik, init SQL
├── services/
│   ├── shared/      # Paquet Python commun (JWT, events, broker, logging)
│   ├── auth-service/
│   ├── cabinet-service/
│   ├── invoice-service/
│   ├── ocr-service/
│   ├── extraction-service/
│   └── notification-service/
├── web/             # Angular 18
└── mobile/          # Flutter 3
```

## Plan de développement

1. ✅ Squelette du monorepo, docker-compose et paquet shared
2. ✅ auth-service : connexion, refresh, activation par invitation
3. ✅ cabinet-service : comptables, clients, statut d'accès
4. ✅ invoice-service : upload, historique, filtres client/date, correction, validation
5. ✅ ocr-service & extraction-service : OpenCV, PaddleOCR, LLM Ollama, validation HT+TVA=TTC
6. ✅ notification-service : WebSocket temps réel Redis et push mobile FCM
7. ✅ Web Angular 18 (standalone, Material, RxJS, dashboard temps réel, portefeuille clients, vérification de pièces)
8. ✅ Mobile Flutter 3 (Riverpod, Dio, go_router, camera, flux de capture, historique & détail)
