from django.core.management.base import BaseCommand

from annuaire.fts import rebuild_fts


class Command(BaseCommand):
    help = "Reconstruit les index SQLite FTS5 à partir des fiches publiées."

    def handle(self, *args, **options):
        rebuild_fts()
        self.stdout.write(self.style.SUCCESS("Index FTS5 reconstruits."))
