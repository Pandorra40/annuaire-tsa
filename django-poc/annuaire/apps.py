from django.apps import AppConfig
from django.db.models.signals import post_migrate


def _apres_migrate(sender, **kwargs):
    from .fts import ensure_fts

    ensure_fts()


class AnnuaireConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "annuaire"
    verbose_name = "Annuaire TSA"

    def ready(self) -> None:
        from . import signals  # noqa: F401

        post_migrate.connect(_apres_migrate, sender=self)
