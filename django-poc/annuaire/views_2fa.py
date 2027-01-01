from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .models import AdminTOTP
from .totp import code_valide


@login_required
@require_http_methods(["GET", "POST"])
def admin_2fa(request):
    if not request.user.is_staff:
        return redirect("/")
    appareil = AdminTOTP.objects.filter(user=request.user, confirme=True).first()
    erreur = ""
    if appareil is None:
        return render(
            request,
            "annuaire/admin_2fa.html",
            {
                "title": "Double authentification",
                "manquant": True,
                "noindex": True,
            },
        )
    if request.method == "POST":
        if code_valide(appareil.secret, request.POST.get("code") or ""):
            request.session["admin_2fa_ok"] = request.user.pk
            return redirect("/" + settings.ADMIN_PATH.strip("/") + "/")
        erreur = "Code incorrect."
    return render(
        request,
        "annuaire/admin_2fa.html",
        {"title": "Double authentification", "manquant": False, "erreur": erreur, "noindex": True},
    )
