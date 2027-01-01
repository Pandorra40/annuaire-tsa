"""Limitation de débit simple, stockée dans le cache Django (table SQLite)."""

from __future__ import annotations

from django.core.cache import cache
from django.http import HttpRequest, HttpResponse

from config.client_ip import client_ip


def trop_de_requetes(request: HttpRequest, action: str, max_hits: int, fenetre: int) -> bool:
    ip = client_ip(request)
    if _depasse(f"rl:{action}:{ip}", max_hits, fenetre):
        return True
    # Plafond global : un attaquant qui change d'IP ne doit pas contourner la limite.
    return _depasse(f"rl:{action}:global", max_hits * 20, fenetre)


def _depasse(cle: str, max_hits: int, fenetre: int) -> bool:
    n = cache.get(cle)
    if n is None:
        cache.set(cle, 1, fenetre)
        return False
    if int(n) >= max_hits:
        return True
    try:
        cache.incr(cle)
    except ValueError:
        cache.set(cle, 1, fenetre)
    return False


def reponse_429() -> HttpResponse:
    return HttpResponse("Trop de tentatives. Réessayez plus tard.", status=429, content_type="text/plain; charset=utf-8")


__all__ = ["client_ip", "trop_de_requetes", "reponse_429"]
