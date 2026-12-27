# Connexion Entra ID : installation

Ce fichier suffit pour brancher la connexion Entra ID, sur cette base ou dans un autre
projet FastAPI. Il est écrit pour être donné à Claude :

> Suis `src/modules/auth/README.md` pour configurer la connexion Entra ID. Demande-moi les
> informations qui manquent, ne les invente pas. Ne me demande jamais de coller le secret
> dans la conversation.

## Ce que ça fait

Connexion OpenID Connect (authorization code + PKCE), côté serveur, sessions en cookies
`HttpOnly`. Le code n'a rien de propre à Entra : **pas de MSAL, pas de SDK Azure**, seul
`.env` désigne le fournisseur.

```
front ── lien ──> GET /auth/login ──> Microsoft ──> GET /auth/callback ──> front
                                                    (cookies de session)
```

Les utilisateurs et leurs rôles (`ADMIN`, `MEMBER`, `READONLY`) sont dans la base de
l'application. Les groupes et app roles Entra ne sont pas lus.

## Informations à réunir

| Question | Sert à | Exemple |
| --- | --- | --- |
| Projet : cette base, ou un projet existant ? | Quoi installer | |
| Tenant ID (GUID) | `OIDC_ISSUER_URL` | `00000000-0000-0000-0000-000000000000` |
| App registration : existante ou à créer ? Qui a les droits ? | Étape 1 | |
| URL de l'API, en local et en production | URL de redirection | `http://localhost:8000` |
| URL du front | `ALLOWED_ORIGINS`, `AUTH_SUCCESS_URL` | `http://localhost:3000` |
| Emails des premiers administrateurs | `AUTH_ADMIN_EMAILS` | |
| Qui peut se connecter : tout le tenant, ou des personnes désignées ? | Étape 1.5 | |
| Des invités (B2B) dans le tenant ? | `AUTH_ALLOWED_EMAIL_DOMAINS` | |

## Étape 1 : Entra ID

Dans le [centre d'administration Entra](https://entra.microsoft.com) (les libellés des menus
peuvent évoluer). Créer l'application demande le droit d'inscrire des applications dans le
tenant ; le consentement demande un administrateur.

1. **App registrations → New registration**
   - Supported account types : **Accounts in this organizational directory only**.
   - Redirect URI : plateforme **Web** (pas « SPA »), valeur
     `http://localhost:8000/auth/callback`.
2. **Overview** : relever *Application (client) ID* et *Directory (tenant) ID*.
3. **Certificates & secrets → New client secret** : copier la colonne **Value** (pas
   *Secret ID*), affichée une seule fois. Noter la date d'expiration.
4. **API permissions** : Microsoft Graph, permissions déléguées `openid`, `profile`,
   `email`. Accorder le consentement administrateur si le tenant l'exige.
5. Pour réserver l'accès à certaines personnes : **Enterprise applications → l'application
   → Properties → Assignment required = Yes**, puis **Users and groups**.
6. Production : ajouter `https://<api>/auth/callback` dans **Authentication**. Utiliser de
   préférence une app registration par environnement.

Équivalent avec Azure CLI (après `az login`) :

```bash
az ad app create --display-name "<nom>" --sign-in-audience AzureADMyOrg \
  --web-redirect-uris http://localhost:8000/auth/callback
az ad sp create --id <client_id>
# Affiche le secret : à lancer soi-même, pas à travers un assistant.
az ad app credential reset --id <client_id> --append --years 1
```

## Étape 2 : installer le code

Sur cette base, tout est déjà là : suivre « Démarrer » dans le
[README](../../../README.md), puis passer à l'étape 3.

### Dans un autre projet

Prérequis : Python 3.12, PostgreSQL, SQLAlchemy async.

Dépendances à ajouter (reprendre les versions de `requirements.txt`) :

```text
fastapi
uvicorn[standard]
pydantic-settings
sqlalchemy[asyncio]
asyncpg
alembic
httpx
PyJWT[crypto]
cryptography
```

Pour les tests : `pytest`, `pytest-asyncio`, et la section `[tool.pytest.ini_options]` de
`pyproject.toml`.

Fichiers à copier, avec les `__init__.py` de chaque dossier parent :

| Chemin | Rôle |
| --- | --- |
| `src/modules/auth/` | Connexion, jetons, cookies, dépendances de droits |
| `src/modules/users/` | Utilisateur, rôles, table, routes d'administration |
| `src/shared/entity/`, `src/shared/model/` | Entité et modèle de base |
| `src/shared/exceptions/` | Erreurs → statuts HTTP |
| `src/shared/pagination/` | Utilisé par `GET /users` |
| `src/core/config.py`, `database.py`, `logging.py`, `web.py` | Réglages, session, logs, CORS |
| `scripts/__init__.py`, `scripts/create_dev_token.py` | Jeton de développement |
| `alembic.ini`, `alembic/` | Migrations, dont la table `users` |
| `tests/conftest.py`, `factories.py`, `fakes.py`, `test_route_protection.py` | Socle des tests |
| `tests/modules/auth/`, `tests/modules/users/` | Tests |

Si le projet a déjà ces briques, **fusionner au lieu d'écraser** :

- `config.py` : reprendre `OidcConfig`, les champs `SECRET_KEY`, `ALLOWED_ORIGINS`,
  `OIDC_*`, `AUTH_*` et leurs propriétés.
- Alembic : importer `UserModel` dans `env.py`, rattacher la migration `create_users`
  à la tête existante (`down_revision`).
- `TABLE_PREFIX` (`database.py`) : à choisir avant la première migration.

Brancher dans `main.py` (voir celui de cette base) :

```python
configure_cors(app, settings)
register_exception_handlers(app)
app.include_router(auth_router)

protected = APIRouter(dependencies=[Depends(get_current_user)])
protected.include_router(users_router)
app.include_router(protected)
```

## Étape 3 : configurer `.env`

```dotenv
ENVIRONMENT=local
DATABASE_URL=postgresql+asyncpg://<user>:<mot de passe>@127.0.0.1:5432/<base>
# python3 -c "import secrets; print(secrets.token_urlsafe(48))" (32 caractères minimum)
SECRET_KEY=

OIDC_ISSUER_URL=https://login.microsoftonline.com/<tenant_id>/v2.0
OIDC_CLIENT_ID=<client_id>
# La « Value » du secret, à saisir soi-même dans ce fichier
OIDC_CLIENT_SECRET=
OIDC_REDIRECT_URI=http://localhost:8000/auth/callback

AUTH_SUCCESS_URL=http://localhost:3000
ALLOWED_ORIGINS=http://localhost:3000
AUTH_ADMIN_EMAILS=jane.doe@example.com
# Vide : tout compte du tenant, invités compris
AUTH_ALLOWED_EMAIL_DOMAINS=
```

- Le tenant s'écrit avec son **GUID en minuscules** : avec un nom de domaine, l'émetteur
  annoncé par Microsoft ne correspond pas (502). `common`, `organizations` et `consumers`
  sont refusés (503).
- `OIDC_REDIRECT_URI` doit être identique à l'URL déclarée dans Entra.
- En production, le secret vient du coffre ou des variables du déploiement.

Puis `alembic upgrade head` (`make migrate`).

## Étape 4 : côté front

```ts
// Connexion : navigation complète, pas un fetch
window.location.href = `${API_URL}/auth/login`;

// Appels à l'API
await fetch(`${API_URL}/auth/me`, { credentials: "include" });

// Sur un 401 : renouveler puis rejouer ; si le refresh échoue, renvoyer au login
await fetch(`${API_URL}/auth/refresh`, { method: "POST", credentials: "include" });
```

Le front et l'API doivent être sur le **même site** (`app.exemple.com` et
`api.exemple.com` ; en local, `localhost` des deux côtés).

## Étape 5 : vérifier

1. `pytest tests/modules/auth tests/test_route_protection.py` : passe sans Entra (faux
   fournisseur). Les tests avec base sont ignorés si PostgreSQL est arrêté.
2. Lancer l'API, ouvrir `http://localhost:8000/auth/login` : page Microsoft, puis retour
   sur `AUTH_SUCCESS_URL`.
3. `http://localhost:8000/auth/me` : son compte, `ADMIN` si l'email est dans
   `AUTH_ADMIN_EMAILS`, sinon `READONLY`.

## Dépannage

| Symptôme | Cause probable |
| --- | --- |
| 503 `Sign-in is not configured` | Une variable `OIDC_*` vide, ou issuer en `common` |
| 502 `Identity provider request failed` au login | Tenant ID faux, ou écrit en nom de domaine |
| Même 502 au retour de Microsoft | Secret faux ou expiré (`Secret ID` copié au lieu de `Value`) |
| `AADSTS50011` sur la page Microsoft | URL de redirection différente de celle d'Entra |
| `AADSTS50105` | « Assignment required » et personne non assignée |
| 401 `Sign-in could not be verified` | Cookie de login perdu (`127.0.0.1` / `localhost`, plus de 10 min), ou `error=` dans l'URL de retour : la lire |
| 401 `The identity provider gave no email` | Ajouter le claim optionnel `email` (**Token configuration**) |
| 401 sur `/auth/me` après connexion | Front et API pas sur le même site, ou `credentials` absent |
| 403 `Unknown origin` | Front absent de `ALLOWED_ORIGINS` |

Le détail d'un refus de Microsoft est dans les **Sign-in logs** d'Entra : les logs de
l'application ne contiennent volontairement que le type d'erreur.

## À savoir

- Un compte est identifié par `issuer` + `sub`. Chez Entra, `sub` dépend de l'application :
  **changer de client ID crée de nouveaux comptes** et les rôles sont perdus.
- `AUTH_ADMIN_EMAILS` ne joue qu'à la première connexion. L'email vient de l'annuaire :
  qui peut modifier les attributs d'un compte peut viser une adresse admin pas encore
  inscrite.
- `POST /auth/logout` ferme les sessions de l'application, pas la session Microsoft.
- Les cookies ont pour chemin `/auth` : derrière un proxy qui ajoute un préfixe
  (`/api/auth/...`), il faut adapter `presentation/cookies.py`, sinon le login échoue.
- Le secret expire : renouveler avant la date notée à l'étape 1.3.
