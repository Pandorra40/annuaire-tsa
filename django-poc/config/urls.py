from django.conf import settings
from django.contrib import admin
from django.urls import path, re_path

from annuaire import views
from annuaire.views_2fa import admin_2fa

urlpatterns = [
    path(f"{settings.ADMIN_PATH}/2fa", admin_2fa, name="admin_2fa"),
    path(f"{settings.ADMIN_PATH}/", admin.site.urls),
    path("", views.accueil, name="accueil"),
    path("praticien/<int:id>", views.fiche_praticien, name="praticien"),
    path("praticien/<int:id>/confirmer", views.confirmer_praticien, name="confirmer"),
    path("praticien/<int:id>/contact", views.contact_praticien, name="contact_praticien"),
    path("departement/<str:num>", views.departement, name="departement"),
    path("ville/<slug:slug>", views.ville, name="ville"),
    path("associations", views.associations, name="associations"),
    path("associations/suggerer", views.suggerer_association, name="suggerer_association"),
    path("association/<int:id>", views.fiche_association, name="association"),
    path("cra", views.cra, name="cra"),
    path("ressources", views.redirect_ressources),
    path("ressources/livres", views.livres, name="livres"),
    path("ressources/livres/suggerer", views.suggerer_livre, name="suggerer_livre"),
    path("ressources/videos", views.videos, name="videos"),
    path("suggerer", views.suggerer, name="suggerer"),
    path("signaler", views.signaler, name="signaler"),
    path("apropos", views.page_simple("annuaire/apropos.html", "À propos — Annuaire TSA")),
    path("contact", views.page_simple("annuaire/contact.html", "Contact — Annuaire TSA")),
    path("mentions", views.page_simple("annuaire/mentions.html", "Mentions légales — Annuaire TSA")),
    path("donnees-praticiens", views.page_simple("annuaire/donnees_praticiens.html", "Praticiens : vos données — Annuaire TSA")),
    path("remerciements", views.page_simple("annuaire/remerciements.html", "Remerciements — Annuaire TSA")),
    path("maintenance", views.page_simple("annuaire/maintenance.html", "Maintenance — Annuaire TSA")),
    path("couts", views.redirect_couts),
    path("recherche", views.redirect_recherche),
    re_path(r"^recherche/.*", views.redirect_recherche),
    path("stats", views.redirect_stats),
    path("api/contact", views.api_contact, name="api_contact"),
    path("desactivation-contact", views.desactivation_contact, name="desactivation_contact"),
    path("robots.txt", views.robots),
    path("sitemap.xml", views.sitemap),
]

handler404 = "annuaire.views.handler404"
