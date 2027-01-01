from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from annuaire.models import AdminTOTP
from annuaire.totp import nouveau_secret, uri_otpauth


class Command(BaseCommand):
    help = "Crée ou remplace le secret TOTP d'un compte admin. Affiche le secret une seule fois."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        User = get_user_model()
        try:
            user = User.objects.get(username=options["username"], is_staff=True)
        except User.DoesNotExist as exc:
            raise CommandError("Compte staff introuvable.") from exc
        secret = nouveau_secret()
        AdminTOTP.objects.update_or_create(user=user, defaults={"secret": secret, "confirme": True})
        self.stdout.write("Secret TOTP (à saisir dans l'application, puis à ne plus conserver en clair) :")
        self.stdout.write(secret)
        self.stdout.write(uri_otpauth(secret, user.username))
