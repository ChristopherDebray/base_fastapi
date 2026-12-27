# CLAUDE.md — base_fastapi_setup

Règles de développement du projet. Elles s'appliquent à toutes les contributions.

Base réutilisable pour backends FastAPI : Clean Architecture par module, PostgreSQL, connexion OpenID Connect et rôles, notifications Teams, email, RabbitMQ.

## Philosophie

- **TDD** : le test avant le code. **Baby steps** : chaque étape passe lint et tests.
- **Clean Code** : noms explicites, fonctions courtes, pas de code mort ni de commentaire inutile.
- **YAGNI / KISS** : implémenter ce qui est demandé, rien de plus.

## Stack

Python 3.12 · FastAPI · SQLAlchemy async · Alembic · PostgreSQL · pydantic-settings · httpx · pytest.

## Architecture

```
src/modules/<module>/
├── domain/           # Entités, value objects, interfaces de repositories
├── application/      # Use cases, DTOs, services applicatifs
├── infrastructure/   # Repositories, modèles SQLAlchemy, providers externes
└── presentation/     # Routes, schémas Pydantic, dependencies.py
```

`src/shared/` : code commun (entités, ports, exceptions, adapters). `src/core/` : config, base de données, logs.

Ne créer que les couches utiles (`modules/health` n'a qu'une présentation).

- Le domaine ne connaît ni SQLAlchemy ni FastAPI.
- `application/` n'importe ni `infrastructure/` ni `presentation/`.
- Un use case n'appelle jamais un autre use case : la logique commune va dans un service.
- Une route n'injecte que des use cases ou services applicatifs, jamais un repository.
- `presentation/dependencies.py` : réutiliser les providers `get_*` avec `Depends`, ne pas instancier une implémentation à la main.
- Pas de logique métier dans les routes.

Vérifié par `lint-imports` : corriger le code, ne pas ajouter d'exception.

## Briques partagées — réutiliser avant de recoder

| Besoin | À utiliser |
| --- | --- |
| Protéger une route | `get_current_user`, `require_write_access`, `require_admin` — `src/modules/auth/presentation/dependencies.py` |
| Liste paginée | `Depends(get_pagination)` + `Page[T]` — `src/shared/pagination/` |
| Email | `EmailPort` ← `get_email` |
| Tâche de fond | `MessagePublisherPort` ← `get_message_publisher` ; consommateur dans `src/worker.py` |
| Configuration | `get_settings()` — `src/core/config.py` ; jamais `os.environ` ailleurs |
| Session de base de données | `Depends(get_db)` — `src/core/database.py` |
| Entité du domaine | `BaseEntity` — `src/shared/entity/base_entity.py` |
| Modèle SQLAlchemy | `BaseModel` — `src/shared/model/base_model.py` |
| Date courante (UTC naïf) | `utc_now()` — `src/shared/entity/clock.py` |
| Erreur métier → statut HTTP | `src/shared/exceptions/domain_exceptions.py` |
| Message privé Teams | `DirectMessagePort` ← `get_direct_messages` |
| Message de groupe ou de canal Teams | `ChannelMessagePort` ← `get_channel_messages` |
| Contenu d'une notification | `NotificationMessage` — `src/shared/application/ports/notification_message.py` |

Une nouvelle brique partagée s'ajoute à ce tableau dans la même PR.

## Conventions

- Typage strict, syntaxe 3.10+ (`X | None`, `list[X]`), pas de `Any` sans justification.
- `async/await` sur toutes les I/O. `logging`, jamais `print()` dans `src/`.
- Ne jamais logger de secret, d'URL signée ni de donnée personnelle.
- Un envoi de notification ne lève pas : il retourne `False`, à traiter par l'appelant.
- Dates stockées en UTC sans fuseau.
- Les regroupements de statuts sont des `frozenset`, les enums restent des données.

## Droits d'accès

- Tout router métier est monté sous `protected` dans `src/main.py`. Une route publique est une exception, ajoutée à `PUBLIC` dans `tests/test_route_protection.py` avec sa raison.
- Toute écriture (POST, PUT, PATCH, DELETE) dépend de `require_write_access` ou `require_admin`.
- Un `READONLY` n'est jamais assignable ni destinataire d'une action.
- Les jetons ne passent jamais par une URL ni par un log.
- Les messages d'erreur techniques ne sont jamais renvoyés au client.

Configurer Entra ID ou porter l'auth ailleurs : suivre `src/modules/auth/README.md`, à tenir à jour avec le module.

## Base de données

- Toute table s'appelle `f"{TABLE_PREFIX}_<nom>"`. Ne pas nommer les index et contraintes à la main.
- Ports publiés sur `127.0.0.1` uniquement. Secrets dans `.env`, jamais dans un fichier commité.
- Migrations Alembic immuables une fois appliquées en production.
- Tout nouveau modèle est importé dans `alembic/env.py` et dans les tests qui l'utilisent.

## Qualité

`make lint` et `make test` passent à la fin de chaque tâche. Avant push, aussi `make migration-check` et `make security`.

## Git

`main` est la seule branche longue ; branches `feature/…`, `fix/…`, `chore/…`, `refactor/…` ; PR obligatoire. Conventional Commits en anglais. PR en français : Problème / Solution / Implémentation / Recette.

## Definition of Done

- [ ] Comportement couvert par des tests écrits avant le code.
- [ ] `make lint`, `make test` et `docker build` passent.
- [ ] Migration créée si le schéma change.
- [ ] `.env.example` et README à jour.
