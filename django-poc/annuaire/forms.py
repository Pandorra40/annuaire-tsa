from __future__ import annotations

from django import forms

from .admission import (
    a_moyen_contact_publie,
    identifiant_au_format,
    is_valid_praticien_type,
    message_format_identifiant,
    nettoyer_identifiant,
)
from .constantes import (
    AGES_OPTIONS,
    CATEGORIES_LIVRE,
    DELAIS_PRATICIEN,
    MOTIFS_ASSOCIATION,
    MOTIFS_PRATICIEN,
    MSG_CONTACT_OBLIGATOIRE,
    MSG_RPPS_OBLIGATOIRE,
    TYPES_ASSOCIATION,
    TYPES_PRATICIENS,
)
from .texte import email_valide, normaliser_url, strip_html


class HoneypotForm(forms.Form):
    adresse_complement = forms.CharField(required=False, widget=forms.HiddenInput)
    jeton_temps = forms.CharField(required=False, widget=forms.HiddenInput)


class SuggestionPraticienForm(HoneypotForm):
    nom = forms.CharField(max_length=100, label="Nom")
    type = forms.ChoiceField(choices=[(t, t) for t in TYPES_PRATICIENS], label="Métier")
    ville = forms.CharField(max_length=100, label="Ville")
    departement = forms.CharField(max_length=10, label="Département")
    adresse = forms.CharField(max_length=255, required=False, label="Adresse")
    ville2 = forms.CharField(max_length=100, required=False, label="Ville du second lieu")
    departement2 = forms.CharField(max_length=10, required=False, label="Département du second lieu")
    adresse2 = forms.CharField(max_length=255, required=False, label="Adresse du second lieu")
    telephone = forms.CharField(max_length=50, required=False, label="Téléphone")
    site_web = forms.CharField(max_length=255, required=False, label="Site web")
    teleconsultation = forms.BooleanField(required=False, label="Téléconsultation")
    delai = forms.ChoiceField(
        required=False,
        choices=[("", "—")] + [(d, d) for d in DELAIS_PRATICIEN],
        label="Délai",
    )
    ages = forms.MultipleChoiceField(
        choices=[(a, a) for a in AGES_OPTIONS],
        widget=forms.CheckboxSelectMultiple,
        label="Public reçu",
    )
    adeli = forms.CharField(max_length=20, required=False, label="RPPS / ADELI / SIRET / FINESS")
    fait_bilans = forms.BooleanField(required=False, label="Réalise des bilans")
    types_intervention = forms.CharField(required=False, max_length=4000, widget=forms.Textarea, label="Types d'intervention")
    bilans = forms.CharField(required=False, max_length=4000, widget=forms.Textarea, label="Bilans")
    formations = forms.CharField(required=False, max_length=4000, widget=forms.Textarea, label="Formations")
    experience = forms.CharField(required=False, max_length=4000, widget=forms.Textarea, label="Expérience")
    modalites = forms.CharField(required=False, max_length=4000, widget=forms.Textarea, label="Modalités")
    tarifs = forms.CharField(required=False, max_length=4000, widget=forms.Textarea, label="Tarifs")
    autres_infos = forms.CharField(required=False, max_length=4000, widget=forms.Textarea, label="Autres informations")
    contact_auteur = forms.EmailField(required=False, label="Votre e-mail (facultatif, non publié)")

    def clean_site_web(self):
        brut = self.cleaned_data.get("site_web") or ""
        if not brut.strip():
            return ""
        try:
            return normaliser_url(brut) or ""
        except ValueError as exc:
            raise forms.ValidationError(str(exc)) from exc

    def clean(self):
        data = super().clean()
        type_p = data.get("type") or ""
        if type_p and not is_valid_praticien_type(type_p):
            self.add_error("type", "Type de professionnel invalide.")
        ident = nettoyer_identifiant(data.get("adeli"))
        if type_p != "Structure" and not ident:
            self.add_error("adeli", MSG_RPPS_OBLIGATOIRE)
        elif ident and not identifiant_au_format(ident, type_p):
            self.add_error("adeli", message_format_identifiant(type_p))
        data["adeli"] = ident or None
        tel = (data.get("telephone") or "").strip()
        site = data.get("site_web") or ""
        if not a_moyen_contact_publie(tel, site):
            self.add_error("telephone", MSG_CONTACT_OBLIGATOIRE)
        for champ in (
            "adresse", "adresse2", "ville2", "departement2",
            "types_intervention", "bilans", "formations", "experience",
            "modalites", "tarifs", "autres_infos",
        ):
            if data.get(champ):
                data[champ] = strip_html(data[champ])
        return data


class SuggestionAssociationForm(HoneypotForm):
    nom = forms.CharField(max_length=255, label="Nom")
    type_association = forms.ChoiceField(
        required=False,
        choices=[("", "—")] + [(t, t) for t in TYPES_ASSOCIATION],
        label="Type",
    )
    ville = forms.CharField(max_length=100, label="Ville")
    departement = forms.CharField(max_length=10, label="Département")
    adresse = forms.CharField(max_length=255, required=False, label="Adresse")
    telephone = forms.CharField(max_length=50, required=False, label="Téléphone")
    email = forms.EmailField(required=False, label="E-mail public")
    site_web = forms.CharField(max_length=255, required=False, label="Site web")
    services = forms.CharField(max_length=500, required=False, widget=forms.Textarea, label="Services")
    age_public = forms.CharField(max_length=500, required=False, label="Public concerné")
    description = forms.CharField(max_length=2000, required=False, widget=forms.Textarea, label="Description")
    contact_auteur = forms.EmailField(required=False, label="Votre e-mail (facultatif, non publié)")

    def clean_site_web(self):
        brut = self.cleaned_data.get("site_web") or ""
        if not brut.strip():
            return ""
        try:
            return normaliser_url(brut) or ""
        except ValueError as exc:
            raise forms.ValidationError(str(exc)) from exc

    def clean(self):
        data = super().clean()
        for champ in ("adresse", "services", "age_public", "description", "telephone"):
            if data.get(champ):
                data[champ] = strip_html(data[champ])
        return data


class SuggestionLivreForm(HoneypotForm):
    titre = forms.CharField(max_length=200, label="Titre")
    auteur = forms.CharField(max_length=100, label="Auteur")
    annee = forms.IntegerField(required=False, min_value=1900, max_value=2100, label="Année")
    categorie = forms.ChoiceField(
        required=False,
        choices=[("", "—")] + [(c, c) for c in CATEGORIES_LIVRE],
        label="Catégorie",
    )
    description = forms.CharField(max_length=500, required=False, widget=forms.Textarea, label="Description")
    lien = forms.CharField(max_length=255, required=False, label="Lien")
    contact_auteur = forms.EmailField(required=False, label="Votre e-mail (facultatif, non publié)")

    def clean_lien(self):
        brut = self.cleaned_data.get("lien") or ""
        if not brut.strip():
            return ""
        try:
            return normaliser_url(brut) or ""
        except ValueError as exc:
            raise forms.ValidationError(str(exc)) from exc

    def clean_description(self):
        return strip_html(self.cleaned_data.get("description") or "")


class SignalementForm(HoneypotForm):
    motif = forms.ChoiceField(choices=[], label="Motif")
    detail = forms.CharField(required=False, widget=forms.Textarea, max_length=2000, label="Détails")
    contact_auteur = forms.EmailField(required=False, label="Votre e-mail (facultatif, non publié)")

    def __init__(self, *args, association: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        motifs = MOTIFS_ASSOCIATION if association else MOTIFS_PRATICIEN
        self.fields["motif"].choices = [(m, m) for m in motifs]
        self.est_association = association

    def clean(self):
        from .constantes import MOTIF_RETRAIT, MOTIF_RETRAIT_ASSOCIATION

        data = super().clean()
        motif = data.get("motif") or ""
        detail = strip_html(data.get("detail") or "")
        data["detail"] = detail
        est_retrait = motif in {MOTIF_RETRAIT, MOTIF_RETRAIT_ASSOCIATION}
        if not est_retrait and len(detail) < 10:
            self.add_error("detail", "Merci de décrire ce qui est inexact.")
        return data


class ContactPraticienForm(HoneypotForm):
    nom = forms.CharField(max_length=100, label="Votre nom")
    email = forms.EmailField(label="Votre e-mail")
    message = forms.CharField(max_length=2000, widget=forms.Textarea, label="Message")

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip()
        if not email_valide(email):
            raise forms.ValidationError("Adresse email invalide — c'est à elle que le praticien répondra.")
        return email
