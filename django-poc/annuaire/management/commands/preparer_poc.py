from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Migrations, table de cache, index FTS5."

    def handle(self, *args, **options):
        call_command("migrate", interactive=False)
        call_command("createcachetable")
        call_command("reconstruire_fts")
        self.stdout.write(self.style.SUCCESS("POC prêt."))
