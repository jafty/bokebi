# Bokebi

Bokebi propose une première aide gratuite et confidentielle en cas de difficulté au travail à Toulouse et dans les environs. Les bénévoles peuvent aider à préparer une démarche, organiser une rencontre ou faciliter un contact choisi avec une association, un collectif, un organisme ou un syndicat.

## Parcours

- `/aide/` accepte une adresse e-mail seule. Les dix situations sont facultatives. La confirmation est privée et valable au maximum une heure.
- `/faire-le-point/` propose six questions à lire pour soi, sans recueillir de réponses.
- `/partager/` propose trois messages, le lien commun et son QR code. La page est accessible sans demande préalable. Les anciens liens de sondage affichent une page de fermeture.
- `/admin/` permet aux personnes habilitées de suivre les demandes. La réponse humaine, les autorisations et les rencontres se préparent en dehors du formulaire. Voir le [guide des bénévoles](docs/guide_benevoles.md).

## Développement local

Copier `.env.example` dans `.env` si ce fichier n’existe pas encore. Renseigner trois secrets différents pour `SECRET_KEY`, `SURVEY_DB_PASSWORD` et `CONTACT_DB_PASSWORD`. Laisser les destinataires des notifications et les clés d’envoi vides pendant les essais. Les noms `SURVEY_DB_*` sont conservés pour réutiliser le volume principal.

```sh
docker compose up --build
```

Ouvrir <http://localhost:8000>. Dans un terminal privé, créer un compte de test, puis remplacer IDENTIFIANT par son nom.

```sh
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py enroll_totp IDENTIFIANT
docker compose exec web python manage.py maintain_bokebi
```

## Vérifications

Avec Python 3.13, Node 24, les dépendances de `requirements-dev.txt` et une `SECRET_KEY` de test, lancer les commandes suivantes depuis la racine. Utiliser uniquement des bases de test. SQLite suffit pour les tests courants. La concurrence nécessite deux bases PostgreSQL configurées via `DATABASE_URL` et `CONTACT_DATABASE_URL`.

```sh
python manage.py makemigrations --check --dry-run
coverage run -m pytest -q
coverage report
node --test --experimental-test-coverage --test-coverage-include='static/js/*' \
  --test-coverage-lines=100 --test-coverage-functions=100 --test-coverage-branches=100 \
  tests/frontend.test.mjs
```

Avec Playwright et Chromium installés, lancer `node --test tests/browser/journeys.test.mjs` sur le serveur de test démarré à l’adresse `http://127.0.0.1:8000`. La variable `BOKEBI_BASE_URL` permet de changer de port. Ces tests créent des demandes fictives. La [CI](.github/workflows/checks.yml) précise les versions et les commandes de démarrage.

Voir les [règles d’architecture](docs/architecture_guidelines.md) et le [guide de déploiement](docs/deployment_plan.md) avant toute mise en service.
