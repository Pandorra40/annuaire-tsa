import re

from django import template
from django.utils import timezone

register = template.Library()

CLASSES = {
    "Psychiatre": "metier-psychiatre",
    "Pédopsychiatre": "metier-pedopsychiatre",
    "Psychologue": "metier-psychologue",
    "Neuropsychologue": "metier-neuropsychologue",
    "Orthophoniste": "metier-orthophoniste",
    "Ergothérapeute": "metier-ergotherapeute",
    "Psychomotricien": "metier-psychomotricien",
    "Structure": "metier-structure",
}


@register.filter
def get_item(mapping, key):
    if not mapping:
        return ""
    return mapping.get(key, "")


@register.filter
def classe_metier(type_praticien):
    return CLASSES.get(type_praticien or "", "metier-structure")


@register.filter
def telephone_affiche(tel):
    if not tel:
        return ""
    digits = re.sub(r"\D", "", str(tel))
    if len(digits) == 10 and digits.startswith("0"):
        return " ".join(digits[i : i + 2] for i in range(0, 10, 2))
    if len(digits) == 11 and digits.startswith("33"):
        nat = "0" + digits[2:]
        return " ".join(nat[i : i + 2] for i in range(0, 10, 2))
    return str(tel).strip()


@register.filter
def telephone_href(tel):
    if not tel:
        return ""
    raw = re.sub(r"[\s.\-]", "", str(tel))
    return f"tel:{raw}" if raw else ""


@register.filter
def initiales(nom):
    parts = [p for p in str(nom or "").split() if p not in {"Dr", "Dr."}]
    if len(parts) >= 2:
        return (parts[0][:1] + parts[1][:1]).upper()
    return str(nom or "")[:2].upper()


@register.filter
def initiales_structure(nom):
    mots = [m for m in str(nom or "").strip().split() if len(m) > 2]
    if len(mots) >= 2:
        return (mots[0][:1] + mots[1][:1]).upper()
    return str(nom or "")[:2].upper()


@register.filter
def abrege_metier(type_praticien):
    return str(type_praticien or "")[:3].upper()


@register.filter
def services_liste(brut):
    if not brut:
        return []
    return [" ".join(part.split()) for part in str(brut).split(",") if part.strip()]


@register.filter
def premiere_lettre(texte):
    valeur = str(texte or "").strip()
    return valeur[:1].upper() if valeur else ""


@register.filter
def delai_court(delai):
    valeur = str(delai or "").lower()
    return "disponible" in valeur or valeur.startswith("1 ")


@register.filter
def ressemble_telephone(valeur):
    texte = str(valeur or "").strip()
    if not texte or any(c.isalpha() for c in texte):
        return False
    digits = re.sub(r"\D", "", texte)
    return 10 <= len(digits) <= 12


@register.filter
def est_nouveau(created_at):
    if not created_at:
        return False
    return (timezone.now() - created_at).total_seconds() < 7 * 24 * 60 * 60


@register.filter
def libelle_identifiant(num, type_praticien=""):
    valeur = str(num or "")
    if type_praticien == "Structure":
        if re.fullmatch(r"\d{14}", valeur):
            return "N° SIRET"
        if re.fullmatch(r"\d{9}", valeur):
            return "N° FINESS"
        return "Identifiant"
    if re.fullmatch(r"\d{11}", valeur):
        return "N° RPPS"
    if re.fullmatch(r"\d{9}", valeur):
        return "N° ADELI"
    return "Identifiant"
