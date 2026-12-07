---
name: pre-push
description: Exécute les checks qualité avant un push ou une PR — lint (isort, black, ruff, flake8, mypy, import-linter), tests, build Docker. Utilise ce skill avant tout `git push`, ou quand l'utilisateur demande "prêt à pousser ?", "checks avant push", "pre-push".
---

# Checks avant push

```bash
make db      # PostgreSQL de test, sinon les tests de base sont ignorés
make lint
make test
make migration-check
make security
docker build -t app .
```

- Format en échec : proposer `make format`, appliquer avec accord.
- `lint-imports` en échec : problème d'architecture, corriger les imports, ne jamais ajouter d'exception.
- Signaler les tests ignorés (`skipped`) : ils ne comptent pas comme réussis.
- Ne jamais pousser si un check échoue, ni sur `main`, ni avec `--no-verify`.

Rendre un rapport court : une ligne par check, puis le verdict.
