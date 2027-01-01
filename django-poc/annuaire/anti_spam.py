"""Horodatage signé côté serveur pour les formulaires publics."""

from __future__ import annotations

from django.conf import settings
from django.core import signing

SEL = "annuaire-formulaire"
AGE_MAX = 3600


def _age_min() -> int:
    return int(getattr(settings, "ANTI_SPAM_AGE_MIN", 3))


def jeton_formulaire() -> str:
    return signing.TimestampSigner(salt=SEL).sign("ok")


def formulaire_trop_rapide(jeton: str) -> bool:
    """Vrai si le jeton est absent, forgé, trop récent ou trop vieux. Ne pas révéler le piège."""
    if not jeton:
        return True
    try:
        signing.TimestampSigner(salt=SEL).unsign(jeton, max_age=AGE_MAX)
        # TimestampSigner n'expose l'âge qu'en ré-vérifiant une fenêtre courte.
        signing.TimestampSigner(salt=SEL).unsign(jeton, max_age=_age_min())
    except signing.SignatureExpired:
        # Expiré pour AGE_MIN = assez vieux pour être humain, sauf si aussi > AGE_MAX.
        try:
            signing.TimestampSigner(salt=SEL).unsign(jeton, max_age=AGE_MAX)
        except signing.BadSignature:
            return True
        return False
    except signing.BadSignature:
        return True
    # unsign max_age=AGE_MIN a réussi : le formulaire a moins de 3 secondes.
    return True
