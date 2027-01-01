"""Normalisation de texte : recherche, slugs, HTML."""

from __future__ import annotations

import re
import unicodedata
from html.parser import HTMLParser
from urllib.parse import urlparse

MOTS_VIDES = {
    "de", "du", "des", "le", "la", "les", "un", "une", "et", "en", "a", "au", "aux",
    "sur", "pour", "par", "dans", "avec", "chez",
}

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class _Stripper(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def strip_html(valeur: str | None) -> str:
    if not valeur:
        return ""
    parser = _Stripper()
    parser.feed(str(valeur))
    parser.close()
    return "".join(parser.parts).strip()


def normaliser_recherche(texte: str) -> str:
    nfd = unicodedata.normalize("NFD", texte or "")
    sans_accents = "".join(c for c in nfd if unicodedata.category(c) != "Mn")
    return sans_accents.lower()


def slug_ville(ville: str) -> str:
    base = normaliser_recherche(ville)
    base = re.sub(r"[^a-z0-9]+", "-", base)
    return base.strip("-")


def titre_depuis_slug(slug: str) -> str:
    return " ".join(part.capitalize() for part in slug.split("-") if part)


def jetons_recherche(terme: str) -> list[str]:
    bruts = [t.strip() for t in re.split(r"[\s,;|/]+", (terme or "").strip()) if t.strip()]
    utiles = []
    for jeton in bruts:
        if jeton[:1].isdigit():
            utiles.append(jeton)
            continue
        n = normaliser_recherche(jeton)
        if len(n) < 2:
            continue
        if n in MOTS_VIDES:
            continue
        utiles.append(jeton)
    if utiles:
        return utiles
    return [t for t in bruts if t]


def email_valide(valeur: str) -> bool:
    return bool(EMAIL_RE.match(valeur)) and len(valeur) <= 254


def url_http_sure(url: str | None) -> str | None:
    """URL http(s) affichable, ou None. N'ajoute pas de schéma : une valeur déjà stockée doit être sûre."""
    if not url:
        return None
    brut = str(url).strip()
    try:
        parsed = urlparse(brut)
    except ValueError:
        return None
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return brut
    return None


def normaliser_url(url: str | None) -> str | None:
    if not url:
        return None
    u = str(url).strip()
    if not u:
        return None
    if u.startswith("//"):
        u = "https:" + u
    elif not re.match(r"^[a-z][a-z0-9+.-]*:", u, re.I):
        u = "https://" + u
    parsed = urlparse(u)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("URL invalide.")
    if len(u) > 255:
        raise ValueError("URL trop longue.")
    return u


def compter_mots(texte: str | None) -> int:
    return len((texte or "").split())
