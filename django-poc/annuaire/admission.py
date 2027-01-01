"""Règles d'admission des fiches praticien (RPPS / ADELI / SIRET / FINESS)."""

from __future__ import annotations

import re

from .constantes import TYPES_PRATICIENS

_IDENTIFIANT_STRUCTURE = re.compile(r"^\d{14}$|^\d{9}$")
_IDENTIFIANT_PERSONNE = re.compile(r"^\d{11}$|^\d{9}$")


def is_valid_praticien_type(type_praticien: str) -> bool:
    return type_praticien in TYPES_PRATICIENS


def nettoyer_identifiant(valeur: str | None) -> str:
    return re.sub(r"[\s.\-]", "", str(valeur or "").strip())


def identifiant_au_format(brut: str, type_praticien: str) -> bool:
    if not brut:
        return True
    if type_praticien == "Structure":
        return bool(_IDENTIFIANT_STRUCTURE.match(brut))
    return bool(_IDENTIFIANT_PERSONNE.match(brut))


def message_format_identifiant(type_praticien: str) -> str:
    if type_praticien == "Structure":
        return "Identifiant invalide : 14 chiffres (SIRET) ou 9 chiffres (FINESS) attendus."
    return "Identifiant invalide : 11 chiffres (RPPS) ou 9 chiffres (ADELI) attendus."


def a_moyen_contact_publie(telephone: str | None, site_web: str | None) -> bool:
    return bool((telephone or "").strip() or (site_web or "").strip())
