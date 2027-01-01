"""Middlewares de sécurité, restriction réseau de l'admin, maintenance."""

from __future__ import annotations

import ipaddress
from typing import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse, HttpResponseForbidden
from django.shortcuts import redirect


def _client_ip(request: HttpRequest) -> str:
    """IP du visiteur. X-Real-IP n'est lu que derrière un proxy de confiance."""
    peer = request.META.get("REMOTE_ADDR") or ""
    if settings.BEHIND_PROXY:
        real = (request.META.get("HTTP_X_REAL_IP") or "").strip()
        if real:
            return real
        forwarded = (request.META.get("HTTP_X_FORWARDED_FOR") or "").split(",")[0].strip()
        if forwarded:
            return forwarded
    return peer


def _ip_allowed(ip: str, cidrs: list[str]) -> bool:
    if not cidrs:
        return True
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


class SecurityHeadersMiddleware:
    def __init__(self, get_response: Callable):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        admin_prefix = "/" + settings.ADMIN_PATH.strip("/")
        admin = request.path == admin_prefix or request.path.startswith(admin_prefix + "/")
        # L'admin Django s'appuie encore sur des styles et scripts inline.
        script = "script-src 'self' 'unsafe-inline'" if admin else "script-src 'self'"
        style = "style-src 'self' 'unsafe-inline'" if admin else "style-src 'self'"
        response.headers.setdefault(
            "Content-Security-Policy",
            "; ".join(
                [
                    "default-src 'self'",
                    script,
                    style,
                    "img-src 'self' data:",
                    "font-src 'self'",
                    "connect-src 'self'",
                    "frame-src https://www.youtube-nocookie.com",
                    "frame-ancestors 'none'",
                    "base-uri 'self'",
                    "form-action 'self'",
                ]
            ),
        )
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        return response


class AdminNetworkMiddleware:
    """Refuse l'admin hors des CIDR configurés (ex. réseau NetBird)."""

    def __init__(self, get_response: Callable):
        self.get_response = get_response
        self.prefix = "/" + settings.ADMIN_PATH.strip("/")

    def __call__(self, request: HttpRequest) -> HttpResponse:
        path = request.path
        if path == self.prefix or path.startswith(self.prefix + "/"):
            if not _ip_allowed(_client_ip(request), settings.ADMIN_ALLOWED_CIDRS):
                return HttpResponseForbidden("Accès à l'administration refusé depuis ce réseau.")
        return self.get_response(request)


class StripTrailingSlashMiddleware:
    """Les URLs publiques du site Nuxt n'ont pas de slash final."""

    def __init__(self, get_response: Callable):
        self.get_response = get_response
        self.admin_prefix = "/" + settings.ADMIN_PATH.strip("/")

    def __call__(self, request: HttpRequest) -> HttpResponse:
        path = request.path
        if (
            request.method in {"GET", "HEAD"}
            and path != "/"
            and path.endswith("/")
            and not path.startswith(self.admin_prefix + "/")
            and path != self.admin_prefix + "/"
            and not path.startswith("/static/")
        ):
            cible = path.rstrip("/")
            if request.META.get("QUERY_STRING"):
                cible = f"{cible}?{request.META['QUERY_STRING']}"
            from django.shortcuts import redirect

            return redirect(cible, permanent=True)
        return self.get_response(request)


class MaintenanceMiddleware:
    def __init__(self, get_response: Callable):
        self.get_response = get_response
        self.admin_prefix = "/" + settings.ADMIN_PATH.strip("/")

    def __call__(self, request: HttpRequest) -> HttpResponse:
        path = request.path
        if self._bypass(path, request):
            return self.get_response(request)

        from annuaire.models import SiteSetting

        try:
            actif = SiteSetting.get("maintenance_actif") == "1"
            message = SiteSetting.get("maintenance_message")
        except Exception:
            return self.get_response(request)

        if not actif:
            return self.get_response(request)

        if path.startswith("/api/"):
            response = HttpResponse(
                '{"error":"maintenance"}',
                status=503,
                content_type="application/json",
            )
        elif path == "/maintenance":
            return self.get_response(request)
        else:
            response = redirect("/maintenance")
            response.status_code = 302

        response["Retry-After"] = "3600"
        request.maintenance_message = message  # unused, page reads DB
        return response

    def _bypass(self, path: str, request: HttpRequest) -> bool:
        if path in {"/maintenance", "/robots.txt", "/sitemap.xml", "/favicon.ico"}:
            return True
        if path.startswith("/static/"):
            return True
        if path == self.admin_prefix or path.startswith(self.admin_prefix + "/"):
            return True
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and user.is_staff:
            return True
        return False
