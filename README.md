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

## Exploitation

- **Sauvegardes** : `infra/deploy/backup.sh` tourne chaque nuit à 02:30 sur le serveur (cron installé
  par le déploiement). Il sauvegarde toutes les bases et les images de factures dans
  `~/comptascan-backups` et les garde 14 jours. **Une copie hors du serveur est indispensable** :
  lancez régulièrement `infra\deploy\fetch-backups.ps1 -Ip <ip>` sur le PC.
  Restauration : `infra/deploy/restore.sh <db_….sql.gz> [factures_….tar.gz]` (sur le serveur).
- **Surveillance** : `infra/deploy/healthcheck.sh` passe toutes les 5 min. Il relance un service
  arrêté ou en mauvaise santé, vérifie que le site répond et que la dernière sauvegarde a moins
  de 26 h. Pour recevoir les alertes sur le téléphone, renseignez `ALERT_WEBHOOK_URL` (voir `.env.example`).
- **Pipeline** : une facture que l'OCR ou l'extraction n'arrive pas à traiter passe en
  « Échec d'extraction », avec son motif, et peut être relancée depuis le web. Les messages
  impossibles à traiter sont gardés dans la file RabbitMQ `comptascan.dead-letters`.
- **Connexion** : 5 échecs sur un compte ou 20 depuis une même IP en 15 min bloquent
  temporairement les tentatives (429).
- **Données personnelles (loi 09-08)** : les factures validées sont des pièces comptables,
  conservées 10 ans. Les factures rejetées se purgent avec
  `docker compose exec invoice-service python -m app.cli purger-rejetees --jours 180 --confirmer`
  (sans `--confirmer` : simulation).
- **CI** : `.github/workflows/ci.yml` lance les tests de tous les services, le build web,
  l'analyse et les tests Flutter, puis construit les images Docker.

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
