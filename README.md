# ComptaScan – Application Comptable

Monorepo pour l'application de gestion comptable : backend (FastAPI), web (Angular), mobile (Flutter).

## Architecture

| Couche | Choix |
|---|---|
| Mobile client | Flutter 3, Riverpod, Dio, go_router, camera, firebase_messaging |
| Web comptable | Angular 18 (standalone), Angular Material, RxJS |
| Backend | FastAPI (Python 3.12), Pydantic v2, SQLAlchemy 2, Alembic |
| Infra | Traefik, PostgreSQL, RabbitMQ, Redis, Docker Compose (justificatifs dans un volume partagé) |
| IA | OpenCV + Tesseract / PaddleOCR, LLM DeepSeek (ou Ollama) |

## Démarrage rapide

```bash
cp .env.example .env
# Remplacer chaque valeur « a_remplacer_… » de .env (compose refuse de démarrer sans elles)

# Générer les clés RS256
mkdir -p infra/keys
openssl genrsa -out infra/keys/private.pem 2048
openssl rsa -in infra/keys/private.pem -pubout -out infra/keys/public.pem

# Lancer la stack (le fichier .env est à la racine, d'où --env-file)
cd infra
docker compose --env-file ../.env up -d --build

# Premier administrateur
docker compose --env-file ../.env exec auth-service python -m app.cli create-admin
```

Tout passe par Traefik sur http://localhost : le front sur `/`, l'API sur `/api/...`, le temps réel sur `/ws`.
Les ports d'infrastructure (Postgres, RabbitMQ, Redis) et des services ne sont ouverts qu'en local (127.0.0.1).

### IA
- **LLM** : DeepSeek par défaut (`LLM_PROVIDER=deepseek`, modèle `deepseek-flash`) : renseigner `DEEPSEEK_API_KEY` dans `.env`.
  Pour rester en local : `LLM_PROVIDER=ollama`, avec Ollama sur la machine hôte (`ollama pull llama3.2`) ou
  conteneurisé (`docker compose --env-file ../.env --profile llm up -d` et `OLLAMA_BASE_URL=http://ollama:11434`).
  Sans LLM, l'extraction se replie sur des expressions régulières : la facture est marquée
  « lecture automatique sans IA » et sa confiance plafonnée à 50 %.
- **OCR** : Tesseract par défaut. `INSTALL_PADDLEOCR=true` dans `.env` construit l'image avec PaddleOCR (plus précis, image bien plus lourde).

### Sécurité
- `CORS_ORIGINS` liste les origines autorisées à appeler l'API depuis un navigateur.
- `MAX_UPLOAD_MB` borne la taille d'une pièce ; seuls les JPEG, PNG et WebP sont acceptés (type vérifié sur le contenu).
- WebSocket : le jeton est envoyé dans le premier message (`{"type":"auth","token":…}`), jamais dans l'URL ; réservé aux collaborateurs du cabinet.

## Déploiement (Oracle Cloud)

1. Console Oracle : attribuer une IP publique à l'instance, puis dans la *Security List* du VCN
   ajouter des règles d'entrée TCP 80 et 443 depuis `0.0.0.0/0`.
2. Depuis Windows : `.\infra\deploy\deploy.ps1 -Ip <IP_PUBLIQUE>`

Le script génère `infra/deploy/.env.prod` (nouveaux secrets), installe Docker, ouvre le pare-feu de la VM,
crée des clés JWT propres au serveur et démarre la stack en HTTPS (Let's Encrypt) sur `https://<IP>.sslip.io`.
Relancer la même commande pour déployer une nouvelle version.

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
