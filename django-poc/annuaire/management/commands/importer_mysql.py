"""Importe un dump MySQL/MariaDB (ou une connexion via le client `mysql`) vers SQLite."""

from __future__ import annotations

import os
import subprocess
from datetime import datetime

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from annuaire.fts import rebuild_fts
from annuaire.models import (
    Association,
    ContactJournal,
    Livre,
    Praticien,
    PraticienContact,
    Signalement,
    SiteSetting,
    SuggestionAssociation,
    SuggestionLivre,
    SuggestionPraticien,
    Video,
)
from annuaire.mysql_dump import iter_inserts

TABLES = [
    "praticiens",
    "praticiens_contact",
    "suggestions",
    "associations",
    "suggestions_associations",
    "livres",
    "suggestions_livres",
    "videos",
    "signalements",
    "site_settings",
    "contact_journal",
]


def _dt(valeur):
    if not valeur:
        return None
    if isinstance(valeur, datetime):
        return valeur
    parsed = parse_datetime(str(valeur).replace(" ", "T"))
    if parsed and timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def _bool(valeur) -> bool:
    return str(valeur) in {"1", "true", "True"}


def _row_dict(cols, row, fallback_cols):
    noms = cols or fallback_cols
    data = {}
    for i, nom in enumerate(noms):
        if i < len(row):
            data[nom] = row[i]
    return data


PRATICIEN_COLS = [
    "id", "nom", "type", "ville", "departement", "adresse", "telephone", "site_web",
    "teleconsultation", "delai", "notes", "ages", "adeli", "confirmations", "statut", "created_at",
]


class Command(BaseCommand):
    help = (
        "Importe les tables de l'annuaire depuis un dump SQL MySQL/MariaDB "
        "(--dump fichier.sql) ou via le client mysql (--host --user --database). "
        "N'importez jamais un dump contenant des données réelles dans le dépôt."
    )

    def add_arguments(self, parser):
        parser.add_argument("--dump", help="Chemin d'un dump SQL (mysqldump / phpMyAdmin).")
        parser.add_argument("--host", default=os.environ.get("MYSQL_HOST", ""))
        parser.add_argument("--port", default=os.environ.get("MYSQL_PORT", "3306"))
        parser.add_argument("--user", default=os.environ.get("MYSQL_USER", ""))
        parser.add_argument("--database", default=os.environ.get("MYSQL_DATABASE", ""))
        parser.add_argument("--vider", action="store_true", help="Vide les tables cibles avant import.")
        parser.add_argument(
            "--sans-tls",
            action="store_true",
            help="Désactive TLS vers MySQL. Réservé à un essai local, jamais en production.",
        )

    def handle(self, *args, **options):
        sql = self._lire_sql(options)
        compte = self._importer(sql, vider=options["vider"])
        rebuild_fts()
        for table, n in compte.items():
            self.stdout.write(f"{table}: {n}")
        self.stdout.write(self.style.SUCCESS("Import terminé."))

    def _lire_sql(self, options) -> str:
        if options.get("dump"):
            chemin = options["dump"]
            if not os.path.isfile(chemin):
                raise CommandError(f"Dump introuvable : {chemin}")
            with open(chemin, encoding="utf-8", errors="replace") as fh:
                return fh.read()
        if options.get("host") and options.get("user") and options.get("database"):
            return self._dump_via_client(options)
        raise CommandError("Indiquez --dump fichier.sql ou --host/--user/--database (client mysql requis).")

    def _dump_via_client(self, options) -> str:
        cmd = [
            "mysql",
            f"--host={options['host']}",
            f"--port={options['port']}",
            f"--user={options['user']}",
            "--default-character-set=utf8mb4",
            "--batch",
            "--raw",
            options["database"],
        ]
        if not options.get("sans_tls"):
            cmd.append("--ssl-mode=REQUIRED")
        env = os.environ.copy()
        mot_de_passe = os.environ.get("MYSQL_PASSWORD", "")
        if mot_de_passe:
            env["MYSQL_PWD"] = mot_de_passe
        dumps = []
        for table in TABLES:
            try:
                proc = subprocess.run(
                    cmd + ["-e", f"SELECT * FROM `{table}`"],
                    check=True,
                    capture_output=True,
                    text=True,
                    env=env,
                )
            except FileNotFoundError as exc:
                raise CommandError("Le client `mysql` n'est pas installé. Fournissez un dump avec --dump.") from exc
            except subprocess.CalledProcessError as exc:
                self.stderr.write(f"Table {table} ignorée : {exc.stderr.strip()}")
                continue
            lignes = proc.stdout.splitlines()
            if not lignes:
                continue
            cols = lignes[0].split("\t")
            values = []
            for ligne in lignes[1:]:
                cells = ligne.split("\t")
                rendered = []
                for cell in cells:
                    if cell == "NULL":
                        rendered.append("NULL")
                    else:
                        rendered.append("'" + cell.replace("\\", "\\\\").replace("'", "\\'") + "'")
                values.append("(" + ",".join(rendered) + ")")
            if values:
                colsql = ",".join(f"`{c}`" for c in cols)
                dumps.append(f"INSERT INTO `{table}` ({colsql}) VALUES " + ",".join(values) + ";")
        return "\n".join(dumps)

    def _vider(self):
        ContactJournal.objects.all().delete()
        Signalement.objects.all().delete()
        PraticienContact.objects.all().delete()
        SuggestionPraticien.objects.all().delete()
        SuggestionAssociation.objects.all().delete()
        SuggestionLivre.objects.all().delete()
        Video.objects.all().delete()
        Livre.objects.all().delete()
        Association.objects.all().delete()
        Praticien.objects.all().delete()
        SiteSetting.objects.all().delete()

    @transaction.atomic
    def _importer(self, sql: str, vider: bool = False) -> dict[str, int]:
        if vider:
            self._vider()
        compte = {t: 0 for t in TABLES}
        for table, cols, rows in iter_inserts(sql):
            if table not in TABLES:
                continue
            for row in rows:
                data = _row_dict(cols, row, PRATICIEN_COLS if table == "praticiens" and not cols else cols)
                self._insert(table, data)
                compte[table] += 1
        return compte

    def _insert(self, table: str, d: dict) -> None:
        if table == "praticiens":
            Praticien.objects.update_or_create(
                id=d.get("id"),
                defaults={
                    "nom": d.get("nom") or "",
                    "type": d.get("type") or "Psychologue",
                    "ville": d.get("ville") or "",
                    "ville2": d.get("ville2"),
                    "departement": d.get("departement") or "",
                    "departement2": d.get("departement2"),
                    "adresse": d.get("adresse"),
                    "adresse2": d.get("adresse2"),
                    "telephone": d.get("telephone"),
                    "site_web": d.get("site_web"),
                    "teleconsultation": _bool(d.get("teleconsultation")),
                    "delai": d.get("delai"),
                    "ages": d.get("ages"),
                    "types_intervention": d.get("types_intervention"),
                    "bilans": d.get("bilans"),
                    "formations": d.get("formations"),
                    "experience": d.get("experience"),
                    "modalites": d.get("modalites"),
                    "tarifs": d.get("tarifs"),
                    "autres_infos": d.get("autres_infos"),
                    "notes": d.get("notes"),
                    "adeli": d.get("adeli"),
                    "fait_bilans": d.get("fait_bilans"),
                    "confirmations": d.get("confirmations") or 0,
                    "derniere_confirmation": _dt(d.get("derniere_confirmation")),
                    "statut": d.get("statut") or "publie",
                    "created_at": _dt(d.get("created_at")) or timezone.now(),
                },
            )
        elif table == "praticiens_contact":
            praticien_id = d.get("praticien_id")
            if not Praticien.objects.filter(id=praticien_id).exists():
                return
            PraticienContact.objects.update_or_create(
                praticien_id=praticien_id,
                defaults={
                    "email": d.get("email") or "",
                    "actif": _bool(d.get("actif")),
                    "consentement": _dt(d.get("consentement")),
                    "token_desact": (d.get("token_desact") or "")[:32],
                },
            )
        elif table == "suggestions":
            SuggestionPraticien.objects.update_or_create(
                id=d.get("id"),
                defaults={
                    "nom": d.get("nom") or "",
                    "type": d.get("type") or "",
                    "ville": d.get("ville") or "",
                    "ville2": d.get("ville2"),
                    "departement": d.get("departement") or "",
                    "departement2": d.get("departement2"),
                    "adresse": d.get("adresse"),
                    "adresse2": d.get("adresse2"),
                    "telephone": d.get("telephone"),
                    "site_web": d.get("site_web"),
                    "teleconsultation": _bool(d.get("teleconsultation")),
                    "delai": d.get("delai"),
                    "ages": d.get("ages"),
                    "types_intervention": d.get("types_intervention"),
                    "bilans": d.get("bilans"),
                    "formations": d.get("formations"),
                    "experience": d.get("experience"),
                    "modalites": d.get("modalites"),
                    "tarifs": d.get("tarifs"),
                    "autres_infos": d.get("autres_infos"),
                    "adeli": d.get("adeli"),
                    "fait_bilans": d.get("fait_bilans"),
                    "contact_auteur": d.get("contact_auteur"),
                    "statut": d.get("statut") or "en_attente",
                    "source": d.get("source") or "communaute",
                    "created_at": _dt(d.get("created_at")) or timezone.now(),
                },
            )
        elif table == "associations":
            Association.objects.update_or_create(
                id=d.get("id"),
                defaults={
                    "nom": d.get("nom") or "",
                    "type_association": d.get("type_association"),
                    "ville": d.get("ville") or "",
                    "departement": d.get("departement") or "",
                    "adresse": d.get("adresse"),
                    "telephone": d.get("telephone"),
                    "email": d.get("email"),
                    "site_web": d.get("site_web"),
                    "services": d.get("services"),
                    "age_public": d.get("age_public"),
                    "description": d.get("description"),
                    "statut": d.get("statut") or "publie",
                    "created_at": _dt(d.get("created_at")) or timezone.now(),
                },
            )
        elif table == "suggestions_associations":
            SuggestionAssociation.objects.update_or_create(
                id=d.get("id"),
                defaults={
                    "nom": d.get("nom") or "",
                    "type_association": d.get("type_association"),
                    "ville": d.get("ville") or "",
                    "departement": d.get("departement") or "",
                    "adresse": d.get("adresse"),
                    "telephone": d.get("telephone"),
                    "email": d.get("email"),
                    "site_web": d.get("site_web"),
                    "services": d.get("services"),
                    "age_public": d.get("age_public"),
                    "description": d.get("description"),
                    "contact_auteur": d.get("contact_auteur"),
                    "statut": d.get("statut") or "en_attente",
                    "created_at": _dt(d.get("created_at")) or timezone.now(),
                },
            )
        elif table == "livres":
            Livre.objects.update_or_create(
                id=d.get("id"),
                defaults={
                    "titre": d.get("titre") or "",
                    "auteur": d.get("auteur") or "",
                    "annee": d.get("annee"),
                    "categorie": d.get("categorie"),
                    "description": d.get("description"),
                    "lien": d.get("lien"),
                    "type": d.get("type") or "classique",
                    "statut": d.get("statut") or "publie",
                },
            )
        elif table == "suggestions_livres":
            SuggestionLivre.objects.update_or_create(
                id=d.get("id"),
                defaults={
                    "titre": d.get("titre") or "",
                    "auteur": d.get("auteur") or "",
                    "annee": d.get("annee"),
                    "categorie": d.get("categorie"),
                    "description": d.get("description"),
                    "lien": d.get("lien"),
                    "contact_auteur": d.get("contact_auteur"),
                    "statut": d.get("statut") or "en_attente",
                    "created_at": _dt(d.get("created_at")) or timezone.now(),
                },
            )
        elif table == "videos":
            Video.objects.update_or_create(
                id=d.get("id"),
                defaults={
                    "type": d.get("type") or "video",
                    "titre": d.get("titre") or "",
                    "chaine": d.get("chaine") or "",
                    "youtube_id": d.get("youtube_id"),
                    "url": d.get("url"),
                    "categorie": d.get("categorie") or "",
                    "duree": d.get("duree"),
                    "pourquoi": d.get("pourquoi") or "",
                    "created_at": _dt(d.get("created_at")) or timezone.now(),
                },
            )
        elif table == "signalements":
            Signalement.objects.update_or_create(
                id=d.get("id"),
                defaults={
                    "praticien_id": d.get("praticien_id") or None,
                    "praticien_nom": d.get("praticien_nom"),
                    "association_id": d.get("association_id") or None,
                    "association_nom": d.get("association_nom"),
                    "motif": d.get("motif") or "",
                    "detail": d.get("detail"),
                    "contact_auteur": d.get("contact_auteur"),
                    "statut": d.get("statut") or "ouvert",
                    "created_at": _dt(d.get("created_at")) or timezone.now(),
                },
            )
        elif table == "site_settings":
            cle = d.get("cle")
            if cle:
                SiteSetting.objects.update_or_create(cle=cle, defaults={"valeur": d.get("valeur") or ""})
        elif table == "contact_journal":
            if d.get("praticien_id") and Praticien.objects.filter(id=d.get("praticien_id")).exists():
                ContactJournal.objects.update_or_create(
                    id=d.get("id"),
                    defaults={
                        "praticien_id": d.get("praticien_id"),
                        "ip": d.get("ip") or "0.0.0.0",
                        "email_visiteur": d.get("email_visiteur") or "",
                        "created_at": _dt(d.get("created_at")) or timezone.now(),
                    },
                )
