from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from . import fts
from .models import Association, Livre, Praticien, Video


@receiver(post_save, sender=Praticien)
def _praticien_save(sender, instance, **kwargs):
    fts.indexer_praticien(instance)


@receiver(post_delete, sender=Praticien)
def _praticien_delete(sender, instance, **kwargs):
    fts.supprimer_praticien(instance.id)


@receiver(post_save, sender=Association)
def _asso_save(sender, instance, **kwargs):
    fts.indexer_association(instance)


@receiver(post_delete, sender=Association)
def _asso_delete(sender, instance, **kwargs):
    fts.supprimer_association(instance.id)


@receiver(post_save, sender=Livre)
def _livre_save(sender, instance, **kwargs):
    fts.indexer_livre(instance)


@receiver(post_delete, sender=Livre)
def _livre_delete(sender, instance, **kwargs):
    fts.supprimer_livre(instance.id)


@receiver(post_save, sender=Video)
def _video_save(sender, instance, **kwargs):
    fts.indexer_video(instance)


@receiver(post_delete, sender=Video)
def _video_delete(sender, instance, **kwargs):
    fts.supprimer_video(instance.id)
