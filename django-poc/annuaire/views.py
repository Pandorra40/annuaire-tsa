from __future__ import annotations

import hashlib
from datetime import timedelta

from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .anti_spam import formulaire_trop_rapide, jeton_formulaire
from .constantes import (
    AGES_OPTIONS,
    CATEGORIES_LIVRE_FILTRE,
    LIMITROPHES,
    PAGE_SIZE,
    SERVICES_ASSOCIATIONS,
    SEUIL_VILLE_HUB,
    TYPES_PRATICIENS,
    nom_departement,
)
from .cra import description_intimagir, filtrer_centres, regions
from .forms import (
    ContactPraticienForm,
    SignalementForm,
    SuggestionAssociationForm,
    SuggestionLivreForm,
    SuggestionPraticienForm,
)
from .mail import envoyer_message_praticien
from .models import (
    Association,
    ConfirmationFiche,
    ContactJournal,
    Livre,
    Praticien,
    PraticienContact,
    Signalement,
    SiteSetting,
    SuggestionAssociation,
    SuggestionLivre,
    SuggestionPraticien,
    Video,
)
from .ratelimit import client_ip, reponse_429, trop_de_requetes
from .search import filtrer_queryset, ids_associations, ids_livres, ids_praticiens, ids_videos
from .texte import slug_ville, titre_depuis_slug


def _publies():
    return Praticien.objects.filter(statut=Praticien.Statut.PUBLIE).select_related("contact")


def _filtrer_praticiens(request: HttpRequest, qs):
    q = (request.GET.get("q") or "").strip()
    type_p = request.GET.get("type") or ""
    age = request.GET.get("age") or ""
    tele = request.GET.get("tele") or ""
    bilans = request.GET.get("bilans") or ""

    ids = ids_praticiens(q)
    if ids is not None:
        objets = filtrer_queryset(qs, ids)
    else:
        objets = list(qs)

    def garder(p: Praticien) -> bool:
        if type_p and type_p != "tous" and p.type != type_p:
            return False
        if age and age != "tous" and age not in p.ages_liste():
            return False
        if tele == "oui" and not p.teleconsultation:
            return False
        if tele == "non" and p.teleconsultation:
            return False
        if bilans == "oui" and p.fait_bilans != 1:
            return False
        if bilans == "non" and p.fait_bilans != 0:
            return False
        return True

    return [p for p in objets if garder(p)], q, type_p, age, tele, bilans


def _lien(chemin: str, **params) -> str:
    propre = {k: v for k, v in params.items() if v and v != "tous"}
    return chemin + (("?" + urlencode(propre)) if propre else "")


def _comptes(request: HttpRequest, qs, chemin: str):
    q = (request.GET.get("q") or "").strip()
    type_p = request.GET.get("type") or ""
    age = request.GET.get("age") or ""
    tele = request.GET.get("tele") or ""
    bilans = request.GET.get("bilans") or ""
    ids = ids_praticiens(q)
    base = filtrer_queryset(qs, ids) if ids is not None else list(qs)

    def passe(p, sauf=""):
        if sauf != "type" and type_p and type_p != "tous" and p.type != type_p:
            return False
        if sauf != "age" and age and age != "tous" and age not in p.ages_liste():
            return False
        if sauf != "tele" and tele == "oui" and not p.teleconsultation:
            return False
        if sauf != "bilans" and bilans == "oui" and p.fait_bilans != 1:
            return False
        return True

    communs = {"q": q, "type": type_p, "age": age, "tele": tele, "bilans": bilans}
    return {
        "total_type": sum(1 for p in base if passe(p, "type")),
        "types": {t: sum(1 for p in base if passe(p, "type") and p.type == t) for t in TYPES_PRATICIENS},
        "liens_type": {
            t: _lien(chemin, **{**communs, "type": "tous" if type_p == t else t})
            for t in TYPES_PRATICIENS
        },
        "total_age": sum(1 for p in base if passe(p, "age")),
        "ages": {a: sum(1 for p in base if passe(p, "age") and a in p.ages_liste()) for a in AGES_OPTIONS},
        "liens_age": {
            a: _lien(chemin, **{**communs, "age": "tous" if age == a else a})
            for a in AGES_OPTIONS
        },
        "bilans": sum(1 for p in base if passe(p, "bilans") and p.fait_bilans == 1),
        "tele": sum(1 for p in base if passe(p, "tele") and p.teleconsultation),
        "lien_tous_types": _lien(chemin, **{**communs, "type": "tous"}),
        "lien_tous_ages": _lien(chemin, **{**communs, "age": "tous"}),
        "lien_bilans": _lien(chemin, **{**communs, "bilans": "tous" if bilans == "oui" else "oui"}),
        "lien_tele": _lien(chemin, **{**communs, "tele": "tous" if tele == "oui" else "oui"}),
    }


def _filtres_actifs(request: HttpRequest, chemin: str):
    q = (request.GET.get("q") or "").strip()
    type_p = request.GET.get("type") or ""
    age = request.GET.get("age") or ""
    tele = request.GET.get("tele") or ""
    bilans = request.GET.get("bilans") or ""
    communs = {"q": q, "type": type_p, "age": age, "tele": tele, "bilans": bilans}
    actifs = []
    if q:
        actifs.append({"libelle": f"« {q} »", "lien": _lien(chemin, **{**communs, "q": ""})})
    if type_p and type_p != "tous":
        actifs.append({"libelle": type_p, "lien": _lien(chemin, **{**communs, "type": "tous"})})
    if age and age != "tous":
        actifs.append({"libelle": age, "lien": _lien(chemin, **{**communs, "age": "tous"})})
    if tele == "oui":
        actifs.append({"libelle": "Téléconsultation", "lien": _lien(chemin, **{**communs, "tele": "tous"})})
    if bilans == "oui":
        actifs.append({"libelle": "Réalise des bilans", "lien": _lien(chemin, **{**communs, "bilans": "tous"})})
    return actifs


def _contexte_liste(request, qs, chemin, placeholder=""):
    resultats, q, type_p, age, tele, bilans = _filtrer_praticiens(request, qs)
    comptes = _comptes(request, qs, chemin)
    return resultats, {
        "q": q,
        "type": type_p,
        "age": age,
        "tele": tele,
        "bilans": bilans,
        "types": TYPES_PRATICIENS,
        "ages": AGES_OPTIONS,
        "comptes": comptes,
        "lien_tous_types": comptes["lien_tous_types"],
        "lien_tous_ages": comptes["lien_tous_ages"],
        "lien_bilans": comptes["lien_bilans"],
        "lien_tele": comptes["lien_tele"],
        "action_filtre": chemin,
        "filtres_actifs": _filtres_actifs(request, chemin),
        "placeholder_recherche": placeholder,
        "lien_page_prec": _lien(
            chemin,
            q=q,
            type=type_p,
            age=age,
            tele=tele,
            bilans=bilans,
            page="",
        ),
    }


def accueil(request: HttpRequest) -> HttpResponse:
    qs = _publies()
    resultats, ctx = _contexte_liste(request, qs, "/")
    paginator = Paginator(resultats, PAGE_SIZE)
    page = paginator.get_page(request.GET.get("page") or 1)
    communs = {
        "q": ctx["q"],
        "type": ctx["type"],
        "age": ctx["age"],
        "tele": ctx["tele"],
        "bilans": ctx["bilans"],
    }
    ctx.update(
        {
            "page": page,
            "total": len(resultats),
            "lien_prec": _lien("/", **communs, page=str(page.previous_page_number()) if page.has_previous() else ""),
            "lien_suiv": _lien("/", **communs, page=str(page.next_page_number()) if page.has_next() else ""),
            "title": "Annuaire TSA / Autisme — Trouvez un spécialiste par ville ou métier",
        }
    )
    return render(request, "annuaire/accueil.html", ctx)


def fiche_praticien(request: HttpRequest, id: int) -> HttpResponse:
    praticien = get_object_or_404(_publies(), pk=id)
    contact_form = None
    if praticien.contact_actif():
        contact_form = ContactPraticienForm(initial={"jeton_temps": jeton_formulaire()})
    return render(
        request,
        "annuaire/praticien.html",
        {
            "praticien": praticien,
            "contact_form": contact_form,
            "title": f"{praticien.nom} — Annuaire TSA",
        },
    )


@require_POST
def confirmer_praticien(request: HttpRequest, id: int) -> HttpResponse:
    praticien = get_object_or_404(_publies(), pk=id)
    if trop_de_requetes(request, "confirmation", 20, 3600):
        return reponse_429()
    ConfirmationFiche.objects.filter(created_at__lt=timezone.now() - timedelta(days=30)).delete()
    empreinte = hashlib.sha256(f"{settings.SECRET_KEY}:{client_ip(request)}".encode()).hexdigest()
    depuis = timezone.now() - timedelta(days=30)
    deja = ConfirmationFiche.objects.filter(praticien=praticien, ip_hash=empreinte, created_at__gte=depuis).exists()
    if not deja:
        ConfirmationFiche.objects.update_or_create(
            praticien=praticien, ip_hash=empreinte, defaults={"created_at": timezone.now()}
        )
        praticien.confirmations = praticien.confirmations + 1
        praticien.derniere_confirmation = timezone.now()
        praticien.save(update_fields=["confirmations", "derniere_confirmation"])
        messages.success(request, "Merci, la fiche a été confirmée.")
    else:
        messages.info(request, "Vous avez déjà confirmé cette fiche récemment.")
    return redirect(f"/praticien/{praticien.id}")


@require_POST
def contact_praticien(request: HttpRequest, id: int) -> HttpResponse:
    praticien = get_object_or_404(_publies(), pk=id)
    if not praticien.contact_actif():
        return HttpResponseForbidden("Ce praticien ne reçoit pas de messages via le site.")
    if trop_de_requetes(request, "contact", 10, 3600) or trop_de_requetes(request, "contact_jour", 40, 86400):
        return reponse_429()
    form = ContactPraticienForm(request.POST)
    if form.is_valid():
        if form.cleaned_data.get("adresse_complement") or formulaire_trop_rapide(form.cleaned_data.get("jeton_temps") or ""):
            messages.success(request, "Message envoyé.")
            return redirect(f"/praticien/{praticien.id}")
        contact = praticien.contact
        try:
            envoyer_message_praticien(
                destinataire=contact.email,
                nom=form.cleaned_data["nom"],
                email_visiteur=form.cleaned_data["email"],
                message=form.cleaned_data["message"],
                praticien_id=praticien.id,
                token=contact.token_desact,
                praticien_nom=praticien.nom,
            )
        except Exception:
            messages.error(request, "L'envoi a échoué. Réessayez plus tard, ou contactez le praticien par téléphone.")
            return redirect(f"/praticien/{praticien.id}")
        ContactJournal.objects.create(
            praticien=praticien,
            ip=client_ip(request),
            email_visiteur=form.cleaned_data["email"],
        )
        ContactJournal.objects.filter(created_at__lt=timezone.now() - timedelta(days=365)).delete()
        messages.success(request, "Message transmis au praticien. Son adresse n'est pas affichée.")
        return redirect(f"/praticien/{praticien.id}")
    return render(
        request,
        "annuaire/praticien.html",
        {"praticien": praticien, "contact_form": form, "title": f"{praticien.nom} — Annuaire TSA"},
    )


def departement(request: HttpRequest, num: str) -> HttpResponse:
    code = num.upper()
    qs = _publies().filter(Q(departement__iexact=code) | Q(departement2__iexact=code))
    resultats, ctx = _contexte_liste(request, qs, f"/departement/{code}", f"Un nom, une ville du {code}…")
    voisins = [{"num": n, "nom": nom_departement(n)} for n in LIMITROPHES.get(code, [])]
    ctx.update(
        {
            "praticiens": resultats,
            "total_zone": qs.count(),
            "titre": nom_departement(code),
            "code_dept": code,
            "masquer_dept": True,
            "voisins": voisins,
            "title": f"Praticiens TSA — Département {code} ({nom_departement(code)})",
            "noindex": not qs.exists(),
        }
    )
    return render(request, "annuaire/liste_praticiens.html", ctx)


def ville(request: HttpRequest, slug: str) -> HttpResponse:
    matches = [p for p in _publies() if slug in p.slug_villes()]
    nom = titre_depuis_slug(slug)
    dept = ""
    if matches:
        p0 = matches[0]
        if p0.ville and slug_ville(p0.ville) == slug:
            nom = p0.ville
            dept = p0.departement
        elif p0.ville2:
            nom = p0.ville2
            dept = p0.departement2 or p0.departement
    qs = _publies().filter(pk__in=[p.pk for p in matches])
    resultats, ctx = _contexte_liste(request, qs, f"/ville/{slug}", f"Un nom à {nom}…")
    ctx.update(
        {
            "praticiens": resultats,
            "titre": f"Spécialistes TSA à {nom}",
            "nom_ville": nom,
            "title": f"Praticiens TSA à {nom} — Annuaire TSA",
            "noindex": len(matches) < SEUIL_VILLE_HUB,
            "dept": dept,
        }
    )
    return render(request, "annuaire/liste_praticiens.html", ctx)


def _services_asso(brut) -> list[str]:
    if not brut:
        return []
    return [" ".join(part.split()) for part in str(brut).split(",") if part.strip()]


def associations(request: HttpRequest) -> HttpResponse:
    qs = Association.objects.filter(statut=Association.Statut.PUBLIE)
    q = (request.GET.get("q") or "").strip()
    dept = (request.GET.get("dept") or "").strip()
    services = [s for s in (request.GET.get("services") or "").split(",") if s]
    ids = ids_associations(q)
    base = filtrer_queryset(qs, ids) if ids is not None else list(qs)

    def passe(a, sauf=""):
        if sauf != "dept" and dept and a.departement != dept:
            return False
        if sauf != "service" and services:
            presents = _services_asso(a.services)
            if not all(s in presents for s in services):
                return False
        return True

    liste = [a for a in base if passe(a)]
    comptes_dept = {}
    for a in base:
        if passe(a, "dept") and a.departement:
            comptes_dept[a.departement] = comptes_dept.get(a.departement, 0) + 1
    departements = [
        {"num": num, "nom": nom_departement(num), "n": n}
        for num, n in sorted(comptes_dept.items())
    ]
    comptes_services = {
        s: sum(1 for a in base if passe(a, "service") and s in _services_asso(a.services))
        for s in SERVICES_ASSOCIATIONS
    }
    paginator = Paginator(liste, PAGE_SIZE)
    page = paginator.get_page(request.GET.get("page") or 1)
    return render(
        request,
        "annuaire/associations.html",
        {
            "associations": page.object_list,
            "page": page,
            "total": len(liste),
            "total_publie": qs.count(),
            "q": q,
            "dept": dept,
            "services": services,
            "departements": departements,
            "services_filtres": SERVICES_ASSOCIATIONS,
            "comptes_services": comptes_services,
            "title": "Associations TSA — Annuaire TSA",
        },
    )


def fiche_association(request: HttpRequest, id: int) -> HttpResponse:
    asso = get_object_or_404(Association, pk=id, statut=Association.Statut.PUBLIE)
    return render(
        request,
        "annuaire/association.html",
        {
            "association": asso,
            "noindex": asso.noindex(),
            "title": f"{asso.nom} — Annuaire TSA",
        },
    )


def cra(request: HttpRequest) -> HttpResponse:
    q = (request.GET.get("q") or "").strip()
    cat = request.GET.get("cat") or "CRA"
    region = request.GET.get("region") or ""
    from .cra import centres as centres_cra

    liste = filtrer_centres(q, cat, region)
    liste_prete = bool(region or q)
    groupes: dict[str, list] = {}
    if liste_prete:
        for c in liste:
            groupes.setdefault(c.get("region") or "Autre", []).append(c)
    cats_regions = []
    vus = set()
    for c in centres_cra():
        if cat != "tous" and c.get("categorie") != cat:
            continue
        nom_region = c.get("region") or ""
        if nom_region and nom_region not in vus:
            vus.add(nom_region)
            cats_regions.append(nom_region)
    return render(
        request,
        "annuaire/cra.html",
        {
            "groupes": groupes,
            "q": q,
            "cat": cat,
            "region": region,
            "regions": cats_regions or regions(),
            "liste_prete": liste_prete,
            "total_centres": len(centres_cra()),
            "total_filtres": len(liste) if liste_prete else 0,
            "description_intimagir": description_intimagir(),
            "title": "Centres Ressources Autisme (CRA) — Annuaire TSA",
        },
    )


def livres(request: HttpRequest) -> HttpResponse:
    qs = Livre.objects.filter(statut=Livre.Statut.PUBLIE)
    q = (request.GET.get("q") or "").strip()
    ids = ids_livres(q)
    liste = filtrer_queryset(qs, ids) if ids is not None else list(qs)
    cat = request.GET.get("categorie") or ""
    if cat:
        liste = [livre for livre in liste if livre.categorie == cat]
    classiques = [livre for livre in liste if livre.type != "nouveaute"]
    nouveautes = [livre for livre in liste if livre.type == "nouveaute"]
    return render(
        request,
        "annuaire/livres.html",
        {
            "livres": classiques,
            "nouveautes": nouveautes,
            "q": q,
            "categorie": cat,
            "categories": CATEGORIES_LIVRE_FILTRE,
            "title": "Livres TSA — Annuaire TSA",
        },
    )


def videos(request: HttpRequest) -> HttpResponse:
    qs = Video.objects.all()
    q = (request.GET.get("q") or "").strip()
    ids = ids_videos(q)
    liste = filtrer_queryset(qs, ids) if ids is not None else list(qs)
    chaines = [v for v in liste if v.type == Video.Type.CHAINE]
    vids = [v for v in liste if v.type == Video.Type.VIDEO]
    return render(
        request,
        "annuaire/videos.html",
        {"chaines": chaines, "videos": vids, "q": q, "title": "Vidéos TSA — Annuaire TSA"},
    )


def _suggestion_post(request, form_class, succes_url, limite_action):
    if trop_de_requetes(request, f"{limite_action}_tentative", 30, 3600):
        return reponse_429(), None
    form = form_class(request.POST)
    if form.is_valid():
        if form.cleaned_data.get("adresse_complement") or formulaire_trop_rapide(form.cleaned_data.get("jeton_temps") or ""):
            return redirect(succes_url), form
        if trop_de_requetes(request, limite_action, 5, 3600):
            return reponse_429(), form
        return None, form
    return None, form


@require_http_methods(["GET", "POST"])
def suggerer(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        early, form = _suggestion_post(request, SuggestionPraticienForm, "/suggerer?ok=1", "suggestion")
        if early:
            return early
        if form.is_valid():
            ages = ",".join(form.cleaned_data["ages"])
            SuggestionPraticien.objects.create(
                nom=form.cleaned_data["nom"],
                type=form.cleaned_data["type"],
                ville=form.cleaned_data["ville"],
                ville2=form.cleaned_data.get("ville2") or None,
                departement=form.cleaned_data["departement"],
                departement2=form.cleaned_data.get("departement2") or None,
                adresse=form.cleaned_data.get("adresse") or None,
                adresse2=form.cleaned_data.get("adresse2") or None,
                telephone=form.cleaned_data.get("telephone") or None,
                site_web=form.cleaned_data.get("site_web") or None,
                teleconsultation=bool(form.cleaned_data.get("teleconsultation")),
                delai=form.cleaned_data.get("delai") or None,
                ages=ages,
                types_intervention=form.cleaned_data.get("types_intervention") or None,
                bilans=form.cleaned_data.get("bilans") or None,
                formations=form.cleaned_data.get("formations") or None,
                experience=form.cleaned_data.get("experience") or None,
                modalites=form.cleaned_data.get("modalites") or None,
                tarifs=form.cleaned_data.get("tarifs") or None,
                autres_infos=form.cleaned_data.get("autres_infos") or None,
                adeli=form.cleaned_data.get("adeli"),
                fait_bilans=1 if form.cleaned_data.get("fait_bilans") else None,
                contact_auteur=form.cleaned_data.get("contact_auteur") or None,
                source="communaute",
            )
            messages.success(request, "Suggestion enregistrée. Elle sera relue avant publication.")
            return redirect("/suggerer?ok=1")
    else:
        form = SuggestionPraticienForm(initial={"jeton_temps": jeton_formulaire()})
    return render(
        request,
        "annuaire/suggerer.html",
        {"form": form, "ok": request.GET.get("ok"), "title": "Suggérer un praticien — Annuaire TSA", "noindex": True},
    )


@require_http_methods(["GET", "POST"])
def suggerer_association(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        early, form = _suggestion_post(request, SuggestionAssociationForm, "/associations/suggerer?ok=1", "suggestion_asso")
        if early:
            return early
        if form.is_valid():
            SuggestionAssociation.objects.create(
                nom=form.cleaned_data["nom"],
                type_association=form.cleaned_data.get("type_association") or None,
                ville=form.cleaned_data["ville"],
                departement=form.cleaned_data["departement"],
                adresse=form.cleaned_data.get("adresse") or None,
                telephone=form.cleaned_data.get("telephone") or None,
                email=form.cleaned_data.get("email") or None,
                site_web=form.cleaned_data.get("site_web") or None,
                services=form.cleaned_data.get("services") or None,
                age_public=form.cleaned_data.get("age_public") or None,
                description=form.cleaned_data.get("description") or None,
                contact_auteur=form.cleaned_data.get("contact_auteur") or None,
            )
            messages.success(request, "Suggestion enregistrée. Elle sera relue avant publication.")
            return redirect("/associations/suggerer?ok=1")
    else:
        form = SuggestionAssociationForm(initial={"jeton_temps": jeton_formulaire()})
    return render(
        request,
        "annuaire/suggerer_association.html",
        {"form": form, "ok": request.GET.get("ok"), "title": "Suggérer une association — Annuaire TSA", "noindex": True},
    )


@require_http_methods(["GET", "POST"])
def suggerer_livre(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        if trop_de_requetes(request, "suggestion_livre_tentative", 30, 3600):
            return reponse_429()
        form = SuggestionLivreForm(request.POST)
        if form.is_valid():
            if form.cleaned_data.get("adresse_complement") or formulaire_trop_rapide(form.cleaned_data.get("jeton_temps") or ""):
                messages.success(request, "Suggestion enregistrée. Elle sera relue avant publication.")
                return redirect("/ressources/livres/suggerer?ok=1")
            if trop_de_requetes(request, "suggestion_livre", 5, 3600):
                return reponse_429()
            SuggestionLivre.objects.create(
                titre=form.cleaned_data["titre"],
                auteur=form.cleaned_data["auteur"],
                annee=form.cleaned_data.get("annee"),
                categorie=form.cleaned_data.get("categorie") or None,
                description=form.cleaned_data.get("description") or None,
                lien=form.cleaned_data.get("lien") or None,
                contact_auteur=form.cleaned_data.get("contact_auteur") or None,
            )
            messages.success(request, "Suggestion enregistrée. Elle sera relue avant publication.")
            return redirect("/ressources/livres/suggerer?ok=1")
    else:
        form = SuggestionLivreForm(initial={"jeton_temps": jeton_formulaire()})
    return render(
        request,
        "annuaire/suggerer_livre.html",
        {"form": form, "ok": request.GET.get("ok"), "title": "Suggérer un livre — Annuaire TSA", "noindex": True},
    )


@require_http_methods(["GET", "POST"])
def signaler(request: HttpRequest) -> HttpResponse:
    asso = request.GET.get("type") == "association" or request.POST.get("type") == "association"
    cible_id = request.GET.get("id") or request.POST.get("id")
    if request.method == "POST":
        if trop_de_requetes(request, "signalement", 5, 3600):
            return reponse_429()
        form = SignalementForm(request.POST, association=asso)
        if form.is_valid():
            if form.cleaned_data.get("adresse_complement") or formulaire_trop_rapide(form.cleaned_data.get("jeton_temps") or ""):
                messages.success(request, "Signalement enregistré.")
                return redirect("/signaler?ok=1")
            praticien = association = None
            if asso:
                association = get_object_or_404(Association, pk=cible_id, statut=Association.Statut.PUBLIE)
            else:
                praticien = get_object_or_404(Praticien, pk=cible_id, statut=Praticien.Statut.PUBLIE)
            Signalement.objects.create(
                praticien=praticien,
                praticien_nom=praticien.nom if praticien else None,
                association=association,
                association_nom=association.nom if association else None,
                motif=form.cleaned_data["motif"],
                detail=form.cleaned_data.get("detail") or None,
                contact_auteur=form.cleaned_data.get("contact_auteur") or None,
            )
            messages.success(request, "Signalement enregistré. Merci.")
            return redirect("/signaler?ok=1")
    else:
        form = SignalementForm(association=asso, initial={"jeton_temps": jeton_formulaire()})
    return render(
        request,
        "annuaire/signaler.html",
        {
            "form": form,
            "ok": request.GET.get("ok"),
            "asso": asso,
            "cible_id": cible_id,
            "title": "Signaler une erreur — Annuaire TSA",
            "noindex": True,
        },
    )


def page_simple(template: str, title: str, noindex: bool = False):
    def view(request: HttpRequest) -> HttpResponse:
        extra = {}
        if template == "annuaire/maintenance.html":
            extra["message"] = SiteSetting.get(
                "maintenance_message",
                "Le site est temporairement en maintenance pour une mise à jour. Merci de revenir dans quelques minutes.",
            )
            response = render(request, template, {"title": title, "noindex": True, **extra})
            response.status_code = 503
            response["Retry-After"] = "3600"
            return response
        return render(request, template, {"title": title, "noindex": noindex, **extra})

    return view


@require_http_methods(["GET", "POST"])
def desactivation_contact(request: HttpRequest) -> HttpResponse:
    """Le jeton arrive dans le fragment (#), jamais dans la query journalisée."""
    if request.method == "GET":
        return render(
            request,
            "annuaire/desactivation.html",
            {"etat": "fragment", "token": "", "noindex": True, "title": "Formulaire de contact"},
        )
    return api_contact(request)


@require_http_methods(["GET", "POST"])
def api_contact(request: HttpRequest) -> HttpResponse:
    token = (request.GET.get("desactiver") or request.POST.get("desactiver") or "").strip()
    if request.method == "GET":
        etat = "confirmer" if len(token) == 32 and all(c in "0123456789abcdef" for c in token) else "invalide"
        return render(request, "annuaire/desactivation.html", {"etat": etat, "token": token, "noindex": True, "title": "Formulaire de contact"})
    if trop_de_requetes(request, "desactivation", 30, 3600):
        return reponse_429()
    if len(token) != 32 or any(c not in "0123456789abcdef" for c in token):
        return render(request, "annuaire/desactivation.html", {"etat": "invalide", "token": "", "noindex": True, "title": "Formulaire de contact"}, status=400)
    updated = PraticienContact.objects.filter(token_desact=token).update(actif=False)
    etat = "fait" if updated else "fait"
    return render(request, "annuaire/desactivation.html", {"etat": etat, "token": "", "noindex": True, "title": "Formulaire de contact"})


@require_GET
def robots(request: HttpRequest) -> HttpResponse:
    lignes = [
        "User-agent: *",
        "Disallow: /signaler",
        "Disallow: /stats",
        "Sitemap: " + settings.PUBLIC_BASE_URL + "/sitemap.xml",
        "",
    ]
    return HttpResponse("\n".join(lignes), content_type="text/plain; charset=utf-8")


@require_GET
def sitemap(request: HttpRequest) -> HttpResponse:
    base = settings.PUBLIC_BASE_URL
    urls = [
        "/", "/apropos", "/associations", "/cra", "/contact", "/mentions",
        "/remerciements", "/donnees-praticiens", "/ressources/livres", "/ressources/videos",
    ]
    praticiens = list(_publies())
    depts = set()
    villes: dict[str, int] = {}
    for p in praticiens:
        urls.append(f"/praticien/{p.id}")
        if p.departement:
            depts.add(p.departement)
        if p.departement2:
            depts.add(p.departement2)
        for v in (p.ville, p.ville2):
            if v:
                s = slug_ville(v)
                if s:
                    villes[s] = villes.get(s, 0) + 1
    for d in sorted(depts):
        urls.append(f"/departement/{d}")
    for s, n in villes.items():
        if n >= SEUIL_VILLE_HUB:
            urls.append(f"/ville/{s}")
    for a in Association.objects.filter(statut=Association.Statut.PUBLIE):
        if not a.noindex():
            urls.append(f"/association/{a.id}")
    from xml.sax.saxutils import escape

    body = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        body.append(f"  <url><loc>{escape(base + u)}</loc></url>")
    body.append("</urlset>")
    return HttpResponse("\n".join(body), content_type="application/xml; charset=utf-8")


def redirect_ressources(request):
    return redirect("/ressources/livres", permanent=True)


def redirect_couts(request):
    return redirect("/remerciements", permanent=True)


def redirect_recherche(request, reste=""):
    return redirect("/", permanent=True)


def redirect_stats(request):
    raise Http404()


def handler404(request, exception):
    return render(request, "annuaire/404.html", {"title": "Page introuvable — Annuaire TSA", "noindex": True}, status=404)
