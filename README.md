# base_fastapi_setup

Base réutilisable FastAPI : Clean Architecture par module, SQLAlchemy async, Alembic, connexion OpenID Connect et rôles, notifications Teams, email, RabbitMQ, tests. Pendant backend de `base_next_setup`.

> Les règles de code et les briques partagées sont dans [`CLAUDE.md`](./CLAUDE.md).

## Démarrer

Python 3.12, Docker.

```bash
cp .env.example .env     # puis remplir SECRET_KEY et changer les mots de passe
make install
make db          # PostgreSQL (5433), RabbitMQ (5673), Mailpit (8025)
make migrate
make run         # http://localhost:8000/docs
```

Avant tout push : `make lint && make test && make migration-check && make security`. Corriger le format : `make format`.

Sans PostgreSQL ou RabbitMQ, leurs tests sont ignorés en local (jamais en CI).

### Ports et secrets

- Les services du compose et l'API n'écoutent que sur `127.0.0.1`. Pour l'image : `docker run --env-file <fichier> -p 127.0.0.1:8000:8000 app`.
- `.env` n'est pas commité ; `docker compose` et l'application le lisent tous les deux. `.env.example` liste les variables.
- `POSTGRES_*` ne s'applique qu'à la création du volume. Après un changement : `docker compose down -v` (**efface les données locales**).

## Base de données

Toutes les tables commencent par `TABLE_PREFIX` (`app`, dans `src/core/database.py`), y compris `app_alembic_version`. Un modèle sans préfixe est refusé au démarrage. Les index et contraintes sont nommés automatiquement, et Alembic ignore les tables sans préfixe.

```python
class ItemModel(BaseModel):
    __tablename__ = f"{TABLE_PREFIX}_items"
```

## Connexion et droits

Installer Entra ID de bout en bout, ou reprendre l'auth dans un autre projet : [`src/modules/auth/README.md`](./src/modules/auth/README.md).

Standard OpenID Connect : changer de fournisseur ne touche que `.env`.

| Fournisseur | `OIDC_ISSUER_URL` |
| --- | --- |
| Entra ID | `https://login.microsoftonline.com/<tenant_id>/v2.0` (jamais `common`) |
| Google | `https://accounts.google.com` (exige `AUTH_ALLOWED_EMAIL_DOMAINS`) |
| Keycloak | `https://<hôte>/realms/<realm>` |
| Auth0 | `https://<domaine>.auth0.com` |

Chez le fournisseur, déclarer l'URL de redirection `OIDC_REDIRECT_URI`. Claims utilisés : `sub`, `email` (ou `preferred_username`), `name`.

| Route | Rôle |
| --- | --- |
| `GET /auth/login` | Redirige vers le fournisseur : le front y envoie le navigateur (lien, pas `fetch`) |
| `GET /auth/callback` | Pose les cookies de session puis redirige vers `AUTH_SUCCESS_URL` |
| `POST /auth/refresh` | Renouvelle la session (accès 15 min, refresh 7 jours) |
| `POST /auth/logout` | Déconnecte **toutes** les sessions de l'utilisateur |
| `GET /auth/me` | Utilisateur courant |
| `GET /users`, `PATCH /users/{id}` | Administration (rôle `ADMIN`) |

- Rôles : `ADMIN`, `MEMBER`, `READONLY`. Un nouveau compte est `READONLY` ; les adresses de `AUTH_ADMIN_EMAILS` sont `ADMIN` à leur première connexion.
- Les jetons sont dans des cookies `HttpOnly` `SameSite=Lax` (`Secure` hors `local`). Le front appelle l'API avec `credentials: "include"` et doit être sur **le même site** que l'API (`localhost` des deux côtés en local ; pas `127.0.0.1` d'un côté).
- Une écriture authentifiée par cookie doit venir d'une origine de `ALLOWED_ORIGINS`.

Travailler sans fournisseur (`ENVIRONMENT=local` seulement) :

```bash
.venv/bin/python -m scripts.create_dev_token --email jane.doe@example.com --role ADMIN
# puis : Authorization: Bearer <jeton>
```

### Protéger une route

Monter le router sous `protected` dans `src/main.py` : l'authentification est alors exigée. Ajouter `Depends(require_write_access)` sur chaque écriture. `tests/test_route_protection.py` échoue sinon.

## Email

`Depends(get_email)` → `EmailPort.send(to=[...], subject=..., html=...)`. Retourne `False` en échec. Échapper toute valeur externe placée dans le HTML. En local, les mails arrivent dans Mailpit : http://127.0.0.1:8025.

```bash
.venv/bin/python -m scripts.send_test_notification --smtp jane.doe@example.com
```

## File de messages (RabbitMQ)

```python
publisher: MessagePublisherPort = Depends(get_message_publisher)
await publisher.publish("imports", {"import_id": "42"})
```

Déclarer le consommateur dans `HANDLERS` (`src/worker.py`), puis lancer `python -m src.worker` (même image Docker, autre commande, sans le healthcheck HTTP).

- Un échec est retenté 5 fois sans délai, puis le message est rangé dans `app.<file>.dead`.
- Un message peut arriver deux fois : les handlers doivent être idempotents.
- Les files sont préfixées (`QUEUE_PREFIX`). Projet sans file : retirer le service du compose et laisser `RABBITMQ_URL` vide.

## CI

| Job | Vérifie |
| --- | --- |
| Lint & Format Check | isort, black, ruff, flake8, mypy |
| Architecture | contrats `import-linter` |
| Test & Migrations | migrations appliquées, modèles sans migration manquante, tests et couverture |
| Docker build | construction de l'image |
| Security Check | bandit, pip-audit, gitleaks |
| CodeQL | analyse statique (push, PR, chaque lundi) |

Aucun déploiement n'est configuré.

## Notifications Teams

L'application appelle des flows Power Automate déclenchés par webhook. Un flow non configuré est désactivé : l'envoi retourne `False`.

| Variable | Rôle |
| --- | --- |
| `TEAMS_WEBHOOK_SECRET` | Secret partagé, à vérifier dans chaque flow |
| `TEAMS_DIRECT_WEBHOOK_URL` | Flow des messages privés |
| `TEAMS_GROUP_CHAT_WEBHOOK_URL` | Flow des conversations de groupe |
| `TEAMS_CHANNEL_WEBHOOK_URL` | Flow des canaux |
| `TEAMS_PROJECT_TEAM_CHAT_ID` | Conversation de l'équipe projet |
| `NOTIFICATION_PROJECT_NAME` | Nom affiché dans les cartes |

### Contrat des flows

Corps JSON reçu par le flow, qui répond par un statut 2xx :

| Flow | Champs |
| --- | --- |
| Message privé | `secret`, `recipient` (email), `card` |
| Groupe | `secret`, `chatId`, `card` |
| Canal | `secret`, `teamId`, `channelId`, `card` |

`card` est une Adaptive Card 1.4. Les identifiants se lisent avec « copier le lien » dans Teams : `.../l/chat/<chat_id>/...` ou `.../l/channel/<channel_id>/...?groupId=<team_id>`.

### Tester

```bash
.venv/bin/python -m scripts.send_test_notification --channel project_team
.venv/bin/python -m scripts.send_test_notification --email jane.doe@example.com
```

### Utiliser

```python
async def notify(channels: ChannelMessagePort = Depends(get_channel_messages)):
    await channels.send(
        MessageChannel.PROJECT_TEAM,
        NotificationMessage(subject="Import terminé", lines=("42 lignes",)),
    )
```

### Ajouter une destination

1. Un membre dans `MessageChannel`.
2. Son identifiant dans `Settings`, `NotificationConfig` et `.env.example`.
3. Son entrée dans `teams_destinations()` (`TeamsGroupChat` ou `TeamsChannel`).

## Réutiliser la base

Copier le dossier (sans `.venv` ni `.git`), changer `APP_NAME`, `TABLE_PREFIX` et `QUEUE_PREFIX` (avant le premier déploiement), les valeurs de `.env` et les destinations Teams.

Non inclus : mot de passe local, impersonation, clés d'API, stockage de fichiers, limitation de débit.
