# Annuaire TSA — POC Django

Preuve de concept : réécriture du site [annuaire-tsa.fr](https://www.annuaire-tsa.fr) en **Python + Django**, avec **SQLite** (mode WAL) à la place de Nuxt 4 + MariaDB.

Ce dossier est un POC. Le code Nuxt à la racine du dépôt n’est pas modifié. Rien n’est déployé.

## Pourquoi ce POC

Le site actuel empile Nuxt, Vue, Nitro, mysql2, bcryptjs, nodemailer, Orama et une vingtaine d’overrides pnpm pour des dépendances vulnérables. L’objectif est de voir si un socle Django plus petit tient la route : moins de paquets, surface d’attaque plus étroite, admin intégré, recherche FTS5, courriels via Django.

## Prérequis

- Python 3.12+
- pip
- Docker et Docker Compose (pour l’image)
- Optionnel : client `mysql` si l’import se fait par connexion directe plutôt que par dump

## Lancer en local

```bash
cd django-poc
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Renseigner DJANGO_SECRET_KEY, laisser DJANGO_DEBUG=1 en local
set -a && source .env && set +a

python manage.py preparer_poc
python manage.py charger_demo
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

- Site : http://127.0.0.1:8000/
- Admin : http://127.0.0.1:8000/gestion-interne/ (chemin réglable via `DJANGO_ADMIN_PATH`)

Les données de `charger_demo` sont **fictives** (`example.org`, noms inventés).

Tests :

```bash
DJANGO_DEBUG=1 python manage.py test tests
```

## Docker / Portainer

Image durcie : utilisateur non root (`10001`), rootfs en lecture seule, volume uniquement pour SQLite et media, pas de socket Docker, gunicorn derrière le reverse proxy.

```bash
cd django-poc
export DJANGO_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')"
export DJANGO_ADMIN_ALLOWED_CIDRS=127.0.0.1/32
docker compose up --build
```

Dans Portainer : coller `docker-compose.yml`, créer les variables d’environnement (au minimum `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`). En production :

- `DJANGO_DEBUG=0`
- `DJANGO_BEHIND_PROXY=1`
- `DJANGO_HSTS_SECONDS=31536000` une fois HTTPS en place
- `DJANGO_ADMIN_ALLOWED_CIDRS` = plage NetBird (ex. `100.64.0.0/10`)
- `DJANGO_TRUSTED_PROXY_CIDRS` = IP du reverse proxy (NPM / réseau Docker), sinon les en-têtes client sont ignorés
- `DJANGO_ADMIN_PATH` = chemin non standard
- SMTP réel si le formulaire de contact doit partir

Le site public est prévu derrière Nginx Proxy Manager Plus + CrowdSec. L’admin n’est joignable que depuis le réseau privé NetBird : le middleware refuse toute IP hors des CIDR configurés.

Fichiers utiles : `Dockerfile`, `docker/entrypoint.sh`, `docker-compose.yml`.

## Import des données MySQL / MariaDB

Aucune donnée personnelle réelle n’est dans ce dépôt.

Depuis un dump (recommandé, pas de pilote MySQL) :

```bash
# Sur la machine qui détient la base, hors dépôt :
mysqldump --complete-insert --default-character-set=utf8mb4 \
  -u USER -p BASE \
  praticiens praticiens_contact suggestions associations suggestions_associations \
  livres suggestions_livres videos signalements site_settings contact_journal \
  > /tmp/annuaire.sql

python manage.py importer_mysql --dump /tmp/annuaire.sql --vider
```

Depuis une connexion directe (client `mysql` installé) :

```bash
MYSQL_PASSWORD=... python manage.py importer_mysql \
  --host 127.0.0.1 --user USER --database annuaire_tsa --vider
```

Les tables `admin_sessions`, `admin_login_log`, `visites_jour` et `stats_ip_exclude` ne sont pas reprises : Django a ses propres sessions, et les stats / journaux de connexion du POC ne sont pas encore reconstruits.

Après import : `python manage.py reconstruire_fts`.

Les hash bcrypt (`$2y$` / `ADMIN_HASH`) ne sont pas importés. Créer un compte Django (`createsuperuser`) ; les mots de passe sont hashés en Argon2.

## URLs publiques

Les chemins du site Nuxt sont conservés, sans slash final :

| Chemin | POC |
|---|---|
| `/` | Accueil, recherche, filtres, pagination |
| `/praticien/<id>` | Fiche, confirmation, contact si consentement |
| `/departement/<num>` | Liste département (lieu 1 ou 2) |
| `/ville/<slug>` | Liste ville |
| `/associations`, `/association/<id>` | Annuaire associations |
| `/associations/suggerer` | Suggestion association |
| `/cra` | CRA / IntimAgir (données statiques publiques) |
| `/ressources` | Redirection 301 vers `/ressources/livres` |
| `/ressources/livres`, `/ressources/videos` | Livres et vidéos |
| `/ressources/livres/suggerer` | Suggestion livre |
| `/suggerer`, `/signaler` | Formulaires |
| `/apropos`, `/contact`, `/mentions`, `/donnees-praticiens`, `/remerciements` | Pages éditoriales (texte condensé) |
| `/couts` | 301 vers `/remerciements` |
| `/recherche`, `/recherche/**` | 301 vers `/` |
| `/stats` | 404 (ne révèle pas le chemin d’admin) |
| `/maintenance` | Mode maintenance (réglage `maintenance_actif`) |
| `/api/contact?desactiver=` | Désactivation du formulaire (GET = confirmation, POST = action) |
| `/robots.txt`, `/sitemap.xml` | SEO |

L’admin Nuxt (`/admin`, `/admin/login`, …) n’existe plus. En cas de bascule, rediriger `/admin` et `/admin/**` vers le nouveau chemin, et `/stats` aussi.

`APPEND_SLASH` est désactivé pour coller aux URLs actuelles.

## Fonctions couvertes

- Annuaire praticiens : recherche FTS5 (plusieurs mots = ET, accents ignorés), filtres type / âge / téléconsultation / bilans, pagination, pages département et ville
- Fiches : rubriques texte, second lieu, identifiant, `fait_bilans` à trois états, confirmations (1 / IP / fiche / 30 jours)
- E-mail praticien **jamais** affiché ; formulaire seulement si contact actif ; journal sans le contenu du message ; lien de désactivation
- Associations, CRA (JSON public repris de `app/data/cra.ts`), livres, vidéos (façade : lien YouTube après intention de clic, pas d’iframe au chargement)
- Suggestions praticien / association / livre avec règles d’admission (RPPS/ADELI, téléphone ou site)
- Signalements praticien et association, motifs de retrait RGPD
- Back-office Django admin : CRUD, publication des suggestions, contacts, signalements, maintenance
- Auth admin Django (comptes, Argon2), session 2 h, cookies HttpOnly / SameSite Strict
- CSRF, échappement XSS des templates, `ALLOWED_HOSTS` strict, secrets en variables d’environnement, DEBUG off par défaut
- En-têtes CSP, nosniff, frame deny, HSTS prêt
- Limitation de débit simple (cache base)
- Mode maintenance 503
- Import MySQL → SQLite

## Pas encore couvert (écarts volontaires du POC)

- Parité visuelle Nuxt UI / Tailwind, PWA, service worker
- Accessibilité avancée du site actuel : A−/A+, OpenDyslexic, contraste élevé, FALC
- Proxy SPARQL BnF et nouveautés livres automatiques
- Notifications Pushbullet
- Statistiques de visite agrégées, exclusion d’IP, journal des connexions admin avec alerte
- JSON-LD Schema.org, IndexNow, `llms.txt`
- Lecteur YouTube intégré au clic (le POC ouvre youtube-nocookie)
- Recherche floue type Orama (tolérance Levenshtein 1) : FTS5 fait du préfixe, pas de faute de frappe
- Pagination / filtres associations aussi riches que le front Vue
- Formulaire `/suggerer` en parcours famille vs praticien (un seul formulaire complet)
- Pages légales : texte condensé, à recoller depuis le Nuxt avant toute mise en ligne
- API JSON `/api/praticiens` etc. (le POC est rendu serveur ; seuls `/api/contact` est conservé pour les liens de courriel)
- Prérendu SSG : Django rend à la requête (adapté à ~300 fiches)

## Dépendances : avant / après

### Site Nuxt actuel

Dépendances directes de production (`package.json`) : **13**

`@iconify-json/lucide`, `@iconify-json/simple-icons`, `@nuxt/ui`, `@nuxtjs/robots`, `@nuxtjs/sitemap`, `@orama/orama`, `@vite-pwa/nuxt`, `bcryptjs`, `mysql2`, `nodemailer`, `nuxt`, `ofetch`, `tailwindcss`

Développement : **8** (`@nuxt/eslint`, `@nuxtjs/html-validator`, `@types/bcryptjs`, `@types/nodemailer`, `eslint`, `typescript`, `vitest`, `vue-tsc`)

Overrides pnpm de sécurité : **21**

Lockfile pnpm : environ **964** noms de paquets uniques, **~1095** snapshots installés.

### POC Django

Dépendances directes : **4**

| Paquet | Rôle |
|---|---|
| Django 5.2.20 LTS | Framework, ORM, admin, auth, mail, CSRF |
| gunicorn 27.0.1 | Serveur WSGI |
| argon2-cffi 25.1.0 | Hash Argon2 (recommandé Django) |
| whitenoise 6.12.0 | Fichiers statiques sans nginx dans le conteneur |

Installées au total (`pip freeze`) : **10** paquets

`Django`, `gunicorn`, `argon2-cffi`, `argon2-cffi-bindings`, `whitenoise`, `asgiref`, `sqlparse`, `cffi`, `pycparser`, `packaging`

SQLite, FTS5 et le hachage PBKDF2 de secours sont dans la bibliothèque standard / Django. Pas de mysql2, pas de Node, pas d’Orama.

Django 5.2 LTS : support sécurité jusqu’en avril 2028. Django 6.2 LTS est prévu pour avril 2027.

## Sécurité (POC)

- `DEBUG` faux par défaut ; `SECRET_KEY` obligatoire hors debug
- `ALLOWED_HOSTS` obligatoire, joker interdit
- Admin sur chemin configurable ; middleware CIDR obligatoire hors DEBUG
- `X-Real-IP` / `X-Forwarded-*` lus seulement si `REMOTE_ADDR` est dans `DJANGO_TRUSTED_PROXY_CIDRS`
- Connexion admin limitée à 10 POST / 15 min / IP
- Cookies session / CSRF : HttpOnly, SameSite Strict, Secure hors debug
- Proxy : `X-Forwarded-Proto` seulement derrière un proxy de confiance
- SQLite hors racine web, WAL, `foreign_keys=ON`
- Conteneur non root, rootfs lecture seule, `cap_drop: ALL`, `no-new-privileges`

Limites : WhiteNoise et gunicorn restent dans le processus applicatif. En production, NPM + CrowdSec restent la porte d’entrée. Le journal d’échecs de connexion et la 2FA ne sont pas encore repris. NPM doit écraser `X-Real-IP` avec l’adresse réelle du visiteur.

## Risques et questions ouvertes

1. **Recherche** : FTS5 est suffisant pour ville / métier / nom sans accent. Il ne corrige pas `bordeau` → `bordeaux`. Faut-il un repli LIKE, ou accepter l’écart ?
2. **Charge d’écriture SQLite** : l’annuaire est surtout lu. Les suggestions / confirmations restent modestes. Un seul volume, sauvegarde fichier + WAL. Pas de réplication MariaDB.
3. **Admin Django** : plus sûr et plus petit que l’admin Vue maison, moins adapté au flux « file d’attente + stats + maintenance » actuel. À habiller si le POC est retenu.
4. **Import** : dumps sans `--complete-insert` (colonnes absentes) sont mal supportés. Tester sur une copie anonymisée de la vraie base avant tout cutover.
5. **RGPD** : l’import transporte e-mails praticiens, journaux de contact, `contact_auteur`. À faire hors dépôt, sur la machine d’admin.
6. **Parité SEO / UX** : le HTML Django est indexable (avantage vs certaines pages client Nuxt), mais le design, le JSON-LD et la PWA manquent.
7. **Courriel** : Django SMTP remplace nodemailer. Délivrabilité Gmail inchangée si les mêmes identifiants sont utilisés.
8. **Bascule** : ne pas couper Nuxt tant que l’admin, les stats, la BnF et les pages légales ne sont pas au niveau, et tant qu’un audit (sécu, RGPD, accessibilité) n’a pas été fait.

## Arborescence

```
django-poc/
  manage.py
  requirements.txt
  Dockerfile
  docker-compose.yml
  config/          réglages, URLs, middlewares
  annuaire/        modèles, vues, FTS5, import, admin
  templates/
  tests/
```

Licence : même AGPL-3.0 que le dépôt.
