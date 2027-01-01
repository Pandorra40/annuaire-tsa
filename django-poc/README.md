# Annuaire TSA — POC Django

Preuve de concept : réécriture du site [annuaire-tsa.fr](https://www.annuaire-tsa.fr) en **Python + Django**, avec **SQLite** (mode WAL) à la place de Nuxt 4 + MariaDB.

Ce dossier est un POC. Le code Nuxt à la racine du dépôt n’est pas modifié. Rien n’est déployé par ce dépôt.

## Pourquoi ce POC

Le site actuel empile Nuxt, Vue, Nitro, mysql2, bcryptjs, nodemailer, Orama et une vingtaine d’overrides pnpm. L’objectif est de voir si un socle Django plus petit tient la route : moins de paquets, admin intégré, recherche FTS5, courriels via Django.

## Prérequis

- Python 3.12+
- pip
- Docker, pour l’image
- Optionnel : client `mysql` / `mariadb` si l’import se fait par connexion directe

## Lancer en local

```bash
cd django-poc
python3 -m venv .venv
source .venv/bin/activate
pip install --require-hashes -r requirements.lock
cp .env.example .env
# Renseigner DJANGO_SECRET_KEY, laisser DJANGO_DEBUG=1 en local
set -a && source .env && set +a

python manage.py preparer_poc
python manage.py charger_demo
python manage.py createsuperuser
python manage.py activer_2fa NOM_DU_COMPTE
python manage.py runserver 127.0.0.1:8000
```

- Site : http://127.0.0.1:8000/
- Admin : http://127.0.0.1:8000/gestion-interne/

Les données de `charger_demo` sont fictives.

Tests :

```bash
DJANGO_DEBUG=1 DJANGO_ANTI_SPAM_AGE_MIN=0 DJANGO_ADMIN_2FA=0 python manage.py test tests
```

## Topologie visée

```
Internet → NPMplus + CrowdSec (VPS) → NetBird → Dell T330 (conteneur Django, port 8000)
Admin    → poste sur NetBird → NPMplus ou accès direct NetBird → même conteneur
```

Le conteneur ne doit pas écouter sur `0.0.0.0`. `DJANGO_BIND_IP` est l’adresse NetBird du T330 (exemple `100.64.0.30`).

Valeurs :

| Variable | Valeur correcte | À ne pas faire |
|---|---|---|
| `DJANGO_BIND_IP` | IP NetBird du T330 | `0.0.0.0` |
| `DJANGO_TRUSTED_PROXY_CIDRS` | IP NetBird du VPS, en `/32` (exemple `100.64.0.10/32`) | toute la plage NetBird, ou laisser vide si `DJANGO_BEHIND_PROXY=1` |
| `DJANGO_ADMIN_ALLOWED_CIDRS` | IP NetBird des postes d’administration, en `/32` | `100.64.0.0/10`, qui inclut le VPS et tout pair NetBird |
| `DJANGO_BEHIND_PROXY` | `1` dès que NPMplus est devant | faire confiance aux en-têtes d’un pair hors liste |

NPMplus doit **écraser** `X-Real-IP` et `X-Forwarded-For` avec l’adresse réelle du visiteur, et poser `X-Forwarded-Proto`. Un en-tête fourni par le client ne doit pas être transmis.

Si l’admin passe par NPMplus, le conteneur voit l’IP NetBird du VPS. Le filtre admin s’applique alors à `X-Real-IP`, uniquement parce que le pair est dans `DJANGO_TRUSTED_PROXY_CIDRS`. Si le poste admin joint le T330 directement sur NetBird, `REMOTE_ADDR` est déjà l’IP du poste et les en-têtes sont ignorés.

## Portainer

L’éditeur web de stack ne construit pas une image (`build: .` est ignoré ou refusé). Marche à suivre sur le T330 :

```bash
cd django-poc
docker build -t annuaire-tsa-django-poc:local .
```

Puis, dans Portainer : créer une stack, coller `docker-compose.portainer.yml`, renseigner les variables d’environnement. L’image `annuaire-tsa-django-poc:local` doit déjà exister sur l’hôte.

`docker-compose.yml` garde `build: .` pour un essai en ligne de commande uniquement.

Le mot de passe du superutilisateur n’est pas une variable de stack. Après le premier démarrage :

```bash
docker exec -it annuaire-tsa-django-poc python manage.py createsuperuser
docker exec -it annuaire-tsa-django-poc python manage.py activer_2fa NOM_DU_COMPTE
```

Noter le secret TOTP dans l’application d’authentification, puis ne plus le conserver en clair.

## Sauvegardes SQLite

Le service `sauvegarde` appelle chaque jour `sauvegarder_sqlite`, qui utilise l’API backup de SQLite (compatible WAL, pas une copie à chaud du fichier). Rétention : 14 fichiers dans le volume `sqlite_backups`.

Sauvegarde manuelle :

```bash
docker exec annuaire-tsa-django-poc python manage.py sauvegarder_sqlite --dossier /backups --garder 14
```

Restauration :

1. Arrêter `annuaire` et `sauvegarde`.
2. Copier le fichier `annuaire-….sqlite3` choisi vers le volume de données, sous le nom `annuaire.sqlite3`. Supprimer les fichiers `-wal` et `-shm` restants.
3. Redémarrer la stack.
4. Vérifier `/` et une fiche.

Garder au moins une copie hors du T330.

## Import MySQL / MariaDB

Aucune donnée personnelle réelle n’est dans ce dépôt.

```bash
mysqldump --complete-insert --default-character-set=utf8mb4 \
  -u USER -p BASE \
  praticiens praticiens_contact suggestions associations suggestions_associations \
  livres suggestions_livres videos signalements site_settings contact_journal \
  > /tmp/annuaire.sql

python manage.py importer_mysql --dump /tmp/annuaire.sql --vider
```

`--vider` et l’import sont dans **une seule transaction** : en cas d’échec, la base SQLite n’est pas laissée à moitié vidée.

Connexion directe : le mot de passe vient uniquement de `MYSQL_PASSWORD` (jamais de `--password`). TLS est exigé (`--ssl-mode=REQUIRED`). `--sans-tls` est réservé à un essai local.

Les hash bcrypt ne sont pas importés. Créer un compte Django ; les mots de passe sont hashés en Argon2.

## URLs publiques

Chemins du site Nuxt conservés, sans slash final. `/stats` répond 404 et ne révèle pas l’admin. Le lien de désactivation du formulaire est `/desactivation-contact#jeton` : le jeton n’est pas dans la query, donc pas dans le journal d’accès gunicorn (`%(U)s` sans query string).

## Fonctions couvertes

- Annuaire, fiches, associations, CRA, livres, vidéos, suggestions, signalements
- Recherche FTS5, confirmations, contact praticien sans e-mail public
- Admin Django, 2FA TOTP, filtre CIDR, limite de connexion
- Import MySQL → SQLite, sauvegarde WAL

## Pas encore couvert

- Parité visuelle, PWA, FALC / OpenDyslexic / contraste
- Proxy BnF, Pushbullet, stats, JSON-LD
- Recherche floue type Orama
- Pages légales : texte condensé
- Publication d’image sur un registre (l’image se construit sur le T330)

## Dépendances

POC : 4 dépendances directes, verrouillées avec leurs transitives dans `requirements.lock` (hashes SHA-256). Image de base épinglée par digest.

`Django==5.2.20`, `gunicorn==27.0.1`, `argon2-cffi==25.1.0`, `whitenoise==6.12.0`, plus `asgiref`, `sqlparse`, `argon2-cffi-bindings`, `cffi`, `pycparser`, `packaging`.

La 2FA TOTP est faite avec la bibliothèque standard (`hmac`, `hashlib`), sans paquet en plus.

## Checklist de déploiement

- [ ] Image construite sur le T330 : `docker build -t annuaire-tsa-django-poc:local .`
- [ ] Stack Portainer = `docker-compose.portainer.yml`, sans `build:`
- [ ] `DJANGO_BIND_IP` = IP NetBird du T330
- [ ] `DJANGO_TRUSTED_PROXY_CIDRS` = IP NetBird du VPS `/32`
- [ ] `DJANGO_ADMIN_ALLOWED_CIDRS` = IP des postes admin `/32`, pas `100.64.0.0/10`
- [ ] NPMplus écrase `X-Real-IP` / `X-Forwarded-For` et pose `X-Forwarded-Proto`
- [ ] Port 8000 du T330 injoignable depuis Internet (pare-feu : seulement NetBird)
- [ ] `DJANGO_DEBUG=0`, `SECRET_KEY` long, `ALLOWED_HOSTS` sans joker
- [ ] SMTP renseigné ; pas de backend console
- [ ] `createsuperuser` puis `activer_2fa` dans le conteneur, secret hors Portainer
- [ ] Volume de sauvegarde présent ; une restauration testée une fois
- [ ] HSTS 31536000 seulement quand HTTPS est stable sur tous les noms utilisés
- [ ] CrowdSec actif sur le VPS

## Sécurité

- DEBUG faux par défaut ; CIDR admin et proxy de confiance obligatoires hors DEBUG
- En-têtes proxy ignorés si le pair n’est pas le VPS
- 2FA admin, limite 10 connexions / 15 min
- Formulaires : pot de miel, jeton de temps signé côté serveur, longueurs maximales
- URL `javascript:` refusées à l’enregistrement et non rendues
- Journaux Docker limités (10 Mo × 5)
- Conteneur non root, rootfs lecture seule, limites mémoire / CPU / PID

## Risques encore ouverts

1. FTS5 ne corrige pas une faute de frappe.
2. SQLite convient à un annuaire surtout lu ; la sauvegarde hors machine reste obligatoire.
3. L’admin Django ne reprend pas encore le tableau de bord stats du site Nuxt.
4. Tester l’import sur une copie anonymisée avant toute bascule.
5. Ne pas couper Nuxt avant audit sécu, RGPD et accessibilité.

Licence : AGPL-3.0, comme le dépôt.
