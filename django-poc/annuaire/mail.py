from __future__ import annotations

from django.conf import settings
from django.core.mail import EmailMessage


def envoyer_message_praticien(*, destinataire: str, nom: str, email_visiteur: str, message: str, praticien_id: int, token: str, praticien_nom: str) -> None:
    lien = f"{settings.PUBLIC_BASE_URL}/api/contact?desactiver={token}"
    fiche = f"{settings.PUBLIC_BASE_URL}/praticien/{praticien_id}"
    corps = f"""Bonjour,

Vous avez reçu un message depuis votre fiche de l'Annuaire TSA.
Répondez directement à ce courriel : votre réponse partira vers {email_visiteur},
sans passer par le site.

De : {nom} <{email_visiteur}>

------------------------------------------------------------
{message}
------------------------------------------------------------

Votre fiche : {fiche}

Vous ne souhaitez plus recevoir de messages ? Ce lien coupe le formulaire
immédiatement, sans avoir à écrire à qui que ce soit :
{lien}

Annuaire TSA — {settings.PUBLIC_BASE_URL}
"""
    mail = EmailMessage(
        subject=f"Annuaire TSA — message de {nom}",
        body=corps,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[destinataire],
        reply_to=[f"{nom} <{email_visiteur}>"],
    )
    mail.send(fail_silently=False)
