# Guide de développement – Application comptable

Ce fichier sert de contexte à l'assistant de code : produit, stack, architecture des fichiers, règles et plan par étapes.

## 1. Produit

- Le **comptable** (web) ajoute ses clients, gère leur accès, consulte et valide leurs factures.
- Le **client** (mobile) photographie ses factures et suit leur statut.
- Un pipeline **OCR + LLM** extrait : fournisseur, numéro, date, HT, TVA, TTC, devise, lignes.
- La facture extraite s'affiche en même temps dans le dashboard du comptable et dans l'historique du client, classée par client et par date.

## 2. Stack

| Couche | Choix |
| --- | --- |
| Mobile client | Flutter 3, Riverpod, Dio, go_router, `camera`, `firebase_messaging` |
| Web comptable | Angular 18 (standalone), Angular Material, RxJS |
| Backend | FastAPI (Python 3.12), Pydantic v2, SQLAlchemy 2, Alembic |
| Infra | Traefik, PostgreSQL (une base par service), RabbitMQ, MinIO, Redis, Docker Compose |
| IA | OpenCV + PaddleOCR, LLM via Ollama, sortie JSON validée par Pydantic |

## 3. Règles métier

- Rôles : `ADMIN_CABINET`, `COMPTABLE`, `CLIENT`. JWT RS256 (access 15 min, refresh 7 jours).
- Chaque table porte un `cabinet_id` ; un comptable ne voit que ses clients, un client que ses factures.
- Accès client : `ACTIF`, `SUSPENDU`, `REVOQUE`.
- Événements RabbitMQ : `invoice.uploaded` → `invoice.ocr_done` → `invoice.extracted`, plus `client.suspended`.
- Statuts facture : `RECUE`, `OCR_EN_COURS`, `A_VALIDER`, `VALIDEE`, `REJETEE`, `ECHEC_EXTRACTION`.
- Images dans MinIO sous `cabinet_id/client_id/AAAA/MM/facture_id.jpg`.

## 4. Architecture des fichiers

### 4.1 Racine du monorepo

```
app-comptable/
├── README.md
├── GUIDE_DEV.md
├── .env.example
├── .gitignore
├── infra/
│   ├── docker-compose.yml
│   ├── traefik/traefik.yml
│   ├── postgres/init-databases.sql      # crée auth_db, cabinet_db, invoice_db
│   └── keys/                            # clés RS256 (non versionnées)
├── services/
│   ├── auth-service/
│   ├── cabinet-service/
│   ├── invoice-service/
│   ├── ocr-service/
│   ├── extraction-service/
│   ├── notification-service/
│   └── shared/                          # petit paquet Python commun
├── web/                                 # Angular
├── mobile/                              # Flutter
└── .github/workflows/ci.yml
```

### 4.2 Paquet commun `services/shared/`

```
shared/
├── pyproject.toml
└── shared/
    ├── security.py        # vérification du JWT, dépendances de rôle
    ├── events.py          # schémas Pydantic des événements + noms des files
    ├── broker.py          # connexion RabbitMQ (aio-pika), publish / consume
    └── logging.py         # logs JSON
```

### 4.3 Service REST (auth, cabinet, invoice)

Même structure pour les trois ; exemple avec `invoice-service` :

```
invoice-service/
├── Dockerfile
├── pyproject.toml
├── alembic.ini
├── alembic/versions/
├── app/
│   ├── main.py                    # création de l'app FastAPI, routers
│   ├── core/
│   │   ├── config.py              # paramètres lus depuis .env
│   │   └── database.py            # moteur et session async
│   ├── models/                    # tables SQLAlchemy
│   │   ├── facture.py
│   │   ├── extraction.py
│   │   ├── ligne_facture.py
│   │   └── audit_log.py
│   ├── schemas/                   # schémas Pydantic entrée / sortie
│   │   ├── facture.py
│   │   └── extraction.py
│   ├── repositories/              # accès aux données
│   │   └── facture_repository.py
│   ├── services/                  # logique métier
│   │   ├── facture_service.py
│   │   ├── storage_service.py     # MinIO, URL signées
│   └── export_service.py
│   ├── api/
│   │   ├── deps.py                # utilisateur courant, contrôle d'accès
│   │   └── routes/
│   │       ├── factures.py
│   │       └── health.py
│   └── events/
│       ├── publisher.py           # publie invoice.uploaded
│       └── consumers.py           # consomme invoice.extracted
└── tests/
    ├── conftest.py
    └── test_factures.py
```

Fichiers propres aux deux autres services REST :

| Service | `models/` | `api/routes/` | `services/` |
| --- | --- | --- | --- |
| auth-service | `user.py`, `refresh_token.py`, `invitation.py` | `auth.py` (login, refresh, activate, logout) | `auth_service.py`, `token_service.py`, `password.py` |
| cabinet-service | `cabinet.py`, `comptable.py`, `client.py` | `cabinets.py`, `comptables.py`, `clients.py` | `client_service.py`, `acces_service.py` |

### 4.4 Workers (ocr, extraction)

```
ocr-service/
├── Dockerfile
├── pyproject.toml
├── app/
│   ├── main.py              # démarre le consommateur RabbitMQ
│   ├── config.py
│   ├── consumer.py          # consomme invoice.uploaded, publie invoice.ocr_done
│   ├── preprocessing.py     # OpenCV : niveaux de gris, redressement, seuillage
│   ├── ocr_engine.py        # PaddleOCR
│   └── storage.py           # téléchargement de l'image depuis MinIO
└── tests/
    ├── fixtures/            # images de factures de test
    └── test_ocr.py

extraction-service/
├── Dockerfile
├── pyproject.toml
├── app/
│   ├── main.py
│   ├── config.py
│   ├── consumer.py          # consomme invoice.ocr_done, publie invoice.extracted
│   ├── llm_client.py        # appel Ollama ou API cloud
│   ├── prompts.py           # prompt d'extraction
│   ├── schemas.py           # schéma JSON de la facture (Pydantic)
│   └── validators.py        # HT + TVA = TTC, score de confiance
└── tests/
    └── test_extraction.py
```

### 4.5 `notification-service/`

```
notification-service/
├── Dockerfile
├── pyproject.toml
├── app/
│   ├── main.py
│   ├── config.py
│   ├── consumer.py              # consomme invoice.*
│   ├── websocket_manager.py     # connexions par comptable (Redis)
│   ├── fcm_client.py            # push vers le mobile
│   └── api/routes/
│       ├── ws.py                # WS /ws
│       └── devices.py           # POST /devices
└── tests/
```

### 4.6 Web Angular `web/`

```
web/
├── angular.json
├── package.json
└── src/
    ├── main.ts
    ├── styles.scss
    ├── environments/
    └── app/
        ├── app.config.ts
        ├── app.routes.ts
        ├── core/
        │   ├── auth/            # auth.service.ts, auth.guard.ts, role.guard.ts
        │   ├── interceptors/    # jwt.interceptor.ts, error.interceptor.ts
        │   ├── services/        # api.service.ts, websocket.service.ts
        │   └── models/          # client.model.ts, facture.model.ts, user.model.ts
        ├── shared/
        │   ├── components/      # status-badge, confirm-dialog, empty-state
        │   └── pipes/           # montant.pipe.ts
        ├── layout/              # shell, sidebar, topbar
        └── features/
            ├── auth/            # login, activation
            ├── dashboard/       # synthèse + flux temps réel
            ├── clients/         # client-list, client-form, clients.service.ts
            ├── factures/        # facture-list, facture-validation, factures.service.ts
            └── comptables/      # gestion par l'admin du cabinet
```

### 4.7 Mobile Flutter `mobile/`

```
mobile/
├── pubspec.yaml
├── android/  ios/
├── test/
└── lib/
    ├── main.dart
    ├── app.dart                     # MaterialApp, thème, routeur
    ├── core/
    │   ├── config/env.dart
    │   ├── network/                 # dio_client.dart, auth_interceptor.dart
    │   ├── storage/secure_storage.dart
    │   ├── router/app_router.dart
    │   ├── theme/app_theme.dart
    │   └── notifications/fcm_service.dart
    ├── features/
    │   ├── auth/
    │   │   ├── data/                # auth_api.dart, auth_repository.dart
    │   │   ├── domain/              # user.dart
    │   │   └── presentation/        # login_screen.dart, activation_screen.dart, auth_controller.dart
    │   ├── factures/
    │   │   ├── data/                # factures_api.dart, factures_repository.dart
    │   │   ├── domain/              # facture.dart, extraction.dart
    │   │   └── presentation/        # historique_screen.dart, detail_screen.dart, factures_controller.dart
    │   ├── capture/
    │   │   └── presentation/        # camera_screen.dart, preview_screen.dart, upload_controller.dart
    │   └── profil/
    │       └── presentation/        # profil_screen.dart
    └── shared/widgets/              # status_badge.dart, facture_card.dart, empty_state.dart
```

## 5. Règles de code

- Code typé, noms explicites, un fichier par responsabilité.
- Backend : les routes appellent les services, les services appellent les repositories ; aucune requête SQL dans les routes.
- Un service ne lit jamais la base d'un autre service ; il passe par son API ou par un événement.
- Tests `pytest` pour chaque endpoint, tests de composants et de widgets pour les écrans clés.
- Configuration par `.env`, aucun secret dans le dépôt.
- Chaque écran gère quatre états : chargement, vide, erreur, données.

## 6. Plan par étapes

1. Squelette du monorepo, `docker-compose` et paquet `shared`.
2. `auth-service` : connexion, refresh, activation par invitation.
3. `cabinet-service` : comptables, clients, statut d'accès.
4. `invoice-service` : upload, historique, filtres client/date, correction, validation.
5. `ocr-service`, puis `extraction-service`.
6. `notification-service` : WebSocket et push FCM.
7. Web Angular : layout, auth, clients, factures, validation.
8. Mobile Flutter : auth, capture, historique, détail.

## 7. Consigne pour l'assistant de code

```text
Lis GUIDE_DEV.md en entier.
Réalise uniquement l'étape [N] du plan (section 6), en respectant l'architecture des fichiers (section 4).
Avant de coder, liste les fichiers que tu vas créer et attends ma validation.
Livre ensuite le code fichier par fichier, avec les commandes pour lancer et tester.
Arrête-toi à la fin de l'étape et résume ce qui reste à faire.
```

