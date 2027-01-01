"""Adresse du visiteur. Les en-têtes proxy ne sont lus que depuis un pair de confiance."""

from __future__ import annotations

import ipaddress

from django.conf import settings
from django.http import HttpRequest


def ip_dans_cidrs(ip: str, cidrs: list[str]) -> bool:
    if not cidrs:
        return False
    try:
        adresse = ipaddress.ip_address(ip)
    except ValueError:
        return False
    for cidr in cidrs:
        try:
            if adresse in ipaddress.ip_network(cidr, strict=False):
                return True
        except ValueError:
            continue
    return False


def pair_de_confiance(request: HttpRequest) -> bool:
    if not getattr(settings, "BEHIND_PROXY", False):
        return False
    peer = request.META.get("REMOTE_ADDR") or ""
    return ip_dans_cidrs(peer, getattr(settings, "TRUSTED_PROXY_CIDRS", []))


def client_ip(request: HttpRequest) -> str:
    peer = request.META.get("REMOTE_ADDR") or ""
    if pair_de_confiance(request):
        real = (request.META.get("HTTP_X_REAL_IP") or "").strip()
        if real:
            return real
        forwarded = (request.META.get("HTTP_X_FORWARDED_FOR") or "").split(",")[0].strip()
        if forwarded:
            return forwarded
    return peer or "0.0.0.0"
