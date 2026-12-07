---
name: tdd-cycle
description: Guide le cycle TDD Red→Green→Refactor sur ce backend FastAPI (pytest). Utilise ce skill quand l'utilisateur veut "faire du TDD", "écrire le test d'abord", "test first", ou commence un use case, une route ou un adapter.
---

# Cycle TDD

1. **RED** : écrire le test dans `tests/` (miroir de `src/`), nommé `test_<quoi>_<contexte>_<résultat>`. Le lancer : `.venv/bin/pytest <chemin>`. Il doit échouer pour la bonne raison.
2. **GREEN** : le code minimal qui le fait passer.
3. **REFACTOR** : noms, duplication, couche correcte. `make lint && make test`.

## Quoi mocker selon la couche

| Couche | Test |
| --- | --- |
| domain | Aucun mock |
| application | Mocks des interfaces (repositories, ports) |
| infrastructure | Vraie base (`db_session`) ; HTTP avec `httpx.MockTransport` |
| presentation | Fixture `client`, ou `dependency_overrides` |
