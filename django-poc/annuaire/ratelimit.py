"""Limitation de débit simple, stockée dans le cache Django (table SQLite)."""

from __future__ import annotations

from django.core.cache import cache
from django.http import HttpRequest, HttpResponse


def client_ip(request: HttpRequest) -> str:
    from django.conf import settings

    peer = request.META.get("REMOTE_ADDR") or "0.0.0.0"
    if getattr(settings, "BEHIND_PROXY", False):
        real = (request.META.get("HTTP_X_REAL_IP") or "").strip()
        if real:
            return real
    return peer


def trop_de_requetes(request: HttpRequest, action: str, max_hits: int, fenetre: int) -> bool:
    ip = client_ip(request)
    cle = f"rl:{action}:{ip}"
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
