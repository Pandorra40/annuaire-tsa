"""Sauvegarde SQLite compatible WAL, via l'API backup (pas une copie de fichier à chaud)."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Copie la base SQLite avec l'API backup, puis applique la rétention."

    def add_arguments(self, parser):
        parser.add_argument("--dossier", default="")
        parser.add_argument("--garder", type=int, default=14)

    def handle(self, *args, **options):
        source = Path(str(settings.DATABASES["default"]["NAME"]))
        if str(source).startswith("file:") or not source.exists():
            raise CommandError(
                "La sauvegarde en ligne exige un fichier SQLite sur disque, pas une base mémoire."
            )
        dossier = Path(options["dossier"] or (Path(settings.DATA_DIR) / "backups"))
        dossier.mkdir(parents=True, exist_ok=True)
        horodatage = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        cible = dossier / f"annuaire-{horodatage}.sqlite3"
        # Connexion séparée : l'API backup reste cohérente avec le mode WAL.
        src = sqlite3.connect(source, timeout=20)
        dst = sqlite3.connect(cible)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        self._retention(dossier, max(1, options["garder"]))
        self.stdout.write(self.style.SUCCESS(f"Sauvegarde écrite : {cible}"))

    def _retention(self, dossier: Path, garder: int) -> None:
        fichiers = sorted(dossier.glob("annuaire-*.sqlite3"), key=lambda p: p.name, reverse=True)
        for ancien in fichiers[garder:]:
            ancien.unlink(missing_ok=True)
