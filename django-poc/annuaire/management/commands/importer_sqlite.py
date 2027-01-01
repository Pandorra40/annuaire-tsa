"""Importe une base SQLite de l'annuaire (tables du site Nuxt) vers la base Django."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from annuaire.fts import rebuild_fts
from annuaire.management.commands.importer_mysql import TABLES, Command as ImportMysql

IDENTIFIANT = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_")


def _nom_table_sur(nom: str) -> bool:
    return bool(nom) and all(c in IDENTIFIANT for c in nom)


def _ligne(row: sqlite3.Row) -> dict:
    data = {}
    for cle in row.keys():
        valeur = row[cle]
        if valeur == "":
            valeur = None
        data[cle] = valeur
    return data


class Command(BaseCommand):
    help = (
        "Importe les tables de l'annuaire depuis un fichier SQLite. "
        "N'affiche que le nombre de lignes importées."
    )

    def add_arguments(self, parser):
        parser.add_argument("--source", required=True, help="Chemin du fichier SQLite source.")
        parser.add_argument("--vider", action="store_true", help="Vide les tables cibles avant import.")

    def handle(self, *args, **options):
        source = Path(options["source"])
        if not source.is_file():
            raise CommandError("Fichier SQLite introuvable.")
        src = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
        src.row_factory = sqlite3.Row
        try:
            compte = self._importer(src, vider=options["vider"])
        except Exception as exc:
            raise CommandError("Import SQLite interrompu. Aucun détail de ligne n'est affiché.") from exc
        finally:
            src.close()
        rebuild_fts()
        for table, n in compte.items():
            self.stdout.write(f"{table}: {n}")
        self.stdout.write(self.style.SUCCESS("Import terminé."))

    @transaction.atomic
    def _importer(self, src: sqlite3.Connection, vider: bool) -> dict[str, int]:
        outil = ImportMysql()
        if vider:
            outil._vider()
        presentes = {
            row[0]
            for row in src.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
        compte = {table: 0 for table in TABLES}
        for table in TABLES:
            if table not in presentes or not _nom_table_sur(table):
                continue
            for row in src.execute(f'SELECT * FROM "{table}"'):
                outil._insert(table, _ligne(row))
                compte[table] += 1
        return compte
