from __future__ import annotations

import secrets

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .texte import url_http_sure

from .constantes import (
    SEUIL_MOTS_FICHE_ASSOCIATION,
    TYPES_ASSOCIATION,
    TYPES_PRATICIENS,
)
from .texte import compter_mots, slug_ville


class Praticien(models.Model):
    class Statut(models.TextChoices):
        PUBLIE = "publie", "Publié"
        MASQUEE = "masquee", "Masquée"

    nom = models.CharField(max_length=100)
    type = models.CharField(max_length=50, choices=[(t, t) for t in TYPES_PRATICIENS])
    ville = models.CharField(max_length=100)
    ville2 = models.CharField(max_length=100, blank=True, null=True)
    departement = models.CharField(max_length=10)
    departement2 = models.CharField(max_length=10, blank=True, null=True)
    adresse = models.CharField(max_length=255, blank=True, null=True)
    adresse2 = models.CharField(max_length=255, blank=True, null=True)
    telephone = models.CharField(max_length=50, blank=True, null=True)
    site_web = models.CharField(max_length=255, blank=True, null=True)
    teleconsultation = models.BooleanField(default=False)
    delai = models.CharField(max_length=50, blank=True, null=True)
    ages = models.CharField(max_length=100, blank=True, null=True)
    types_intervention = models.TextField(blank=True, null=True)
    bilans = models.TextField(blank=True, null=True)
    formations = models.TextField(blank=True, null=True)
    experience = models.TextField(blank=True, null=True)
    modalites = models.TextField(blank=True, null=True)
    tarifs = models.TextField(blank=True, null=True)
    autres_infos = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True, help_text="Ancien champ HTML, non affiché.")
    adeli = models.CharField("RPPS / ADELI / SIRET / FINESS", max_length=20, blank=True, null=True)
    fait_bilans = models.SmallIntegerField(
        blank=True,
        null=True,
        help_text="1 = oui, 0 = non, vide = inconnu (ne jamais lire vide comme un non).",
    )
    confirmations = models.PositiveIntegerField(default=0)
    derniere_confirmation = models.DateTimeField(blank=True, null=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.PUBLIE)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["nom"]
        verbose_name = "praticien"
        verbose_name_plural = "praticiens"

    def __str__(self) -> str:
        return f"{self.nom} ({self.ville})"

    def ages_liste(self) -> list[str]:
        if not self.ages:
            return []
        return [a for a in self.ages.split(",") if a]

    def ages_affichage(self) -> str:
        return ", ".join(self.ages_liste())

    def contact_actif(self) -> bool:
        contact = getattr(self, "contact", None)
        return bool(contact and contact.actif and contact.email)

    def slug_villes(self) -> list[str]:
        slugs = []
        if self.ville:
            slugs.append(slug_ville(self.ville))
        if self.ville2:
            slugs.append(slug_ville(self.ville2))
        return slugs

    def texte_recherche(self) -> str:
        parts = [
            self.adresse, self.adresse2, self.types_intervention, self.bilans,
            self.formations, self.experience, self.modalites, self.tarifs, self.autres_infos,
        ]
        return " ".join(p for p in parts if p)

    def clean(self):
        if self.site_web and not url_http_sure(self.site_web):
            raise ValidationError({"site_web": "Seules les adresses http ou https sont acceptées."})

    def save(self, *args, **kwargs):
        if self.site_web and not url_http_sure(self.site_web):
            self.site_web = None
        super().save(*args, **kwargs)


class PraticienContact(models.Model):
    praticien = models.OneToOneField(Praticien, on_delete=models.CASCADE, related_name="contact")
    email = models.EmailField()
    actif = models.BooleanField(default=False)
    consentement = models.DateTimeField(blank=True, null=True)
    token_desact = models.CharField(max_length=32, unique=True, default="")

    class Meta:
        verbose_name = "contact praticien"
        verbose_name_plural = "contacts praticiens"

    def save(self, *args, **kwargs):
        if not self.token_desact:
            self.token_desact = secrets.token_hex(16)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"Contact {self.praticien_id}"


class SuggestionPraticien(models.Model):
    class Statut(models.TextChoices):
        EN_ATTENTE = "en_attente", "En attente"
        VALIDE = "valide", "Validée"
        REFUSE = "refuse", "Refusée"

    nom = models.CharField(max_length=100)
    type = models.CharField(max_length=50)
    ville = models.CharField(max_length=100)
    ville2 = models.CharField(max_length=100, blank=True, null=True)
    departement = models.CharField(max_length=10)
    departement2 = models.CharField(max_length=10, blank=True, null=True)
    adresse = models.CharField(max_length=255, blank=True, null=True)
    adresse2 = models.CharField(max_length=255, blank=True, null=True)
    telephone = models.CharField(max_length=50, blank=True, null=True)
    site_web = models.CharField(max_length=255, blank=True, null=True)
    teleconsultation = models.BooleanField(default=False)
    delai = models.CharField(max_length=50, blank=True, null=True)
    ages = models.CharField(max_length=100, blank=True, null=True)
    types_intervention = models.TextField(blank=True, null=True)
    bilans = models.TextField(blank=True, null=True)
    formations = models.TextField(blank=True, null=True)
    experience = models.TextField(blank=True, null=True)
    modalites = models.TextField(blank=True, null=True)
    tarifs = models.TextField(blank=True, null=True)
    autres_infos = models.TextField(blank=True, null=True)
    adeli = models.CharField(max_length=20, blank=True, null=True)
    fait_bilans = models.SmallIntegerField(blank=True, null=True)
    contact_auteur = models.EmailField(blank=True, null=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.EN_ATTENTE)
    source = models.CharField(max_length=50, default="communaute")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "suggestion de praticien"
        verbose_name_plural = "suggestions de praticiens"

    def __str__(self) -> str:
        return f"{self.nom} ({self.statut})"

    def publier(self) -> Praticien:
        from .admission import a_moyen_contact_publie

        if self.type != "Structure" and not (self.adeli or "").strip():
            raise ValueError("Impossible de publier : numéro RPPS ou ADELI manquant.")
        if not a_moyen_contact_publie(self.telephone, self.site_web):
            raise ValueError("Impossible de publier : aucun moyen de contact (téléphone ou site).")
        praticien = Praticien.objects.create(
            nom=self.nom,
            type=self.type,
            ville=self.ville,
            ville2=self.ville2,
            departement=self.departement,
            departement2=self.departement2,
            adresse=self.adresse,
            adresse2=self.adresse2,
            telephone=self.telephone,
            site_web=self.site_web,
            teleconsultation=self.teleconsultation,
            delai=self.delai,
            ages=self.ages,
            types_intervention=self.types_intervention,
            bilans=self.bilans,
            formations=self.formations,
            experience=self.experience,
            modalites=self.modalites,
            tarifs=self.tarifs,
            autres_infos=self.autres_infos,
            adeli=self.adeli,
            fait_bilans=self.fait_bilans,
            statut=Praticien.Statut.PUBLIE,
            confirmations=0,
        )
        self.statut = self.Statut.VALIDE
        self.save(update_fields=["statut"])
        return praticien


class Association(models.Model):
    class Statut(models.TextChoices):
        PUBLIE = "publie", "Publié"
        MASQUEE = "masquee", "Masquée"

    nom = models.CharField(max_length=255)
    type_association = models.CharField(
        max_length=80, blank=True, null=True, choices=[(t, t) for t in TYPES_ASSOCIATION]
    )
    ville = models.CharField(max_length=100)
    departement = models.CharField(max_length=10)
    adresse = models.CharField(max_length=255, blank=True, null=True)
    telephone = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    site_web = models.CharField(max_length=255, blank=True, null=True)
    services = models.TextField(blank=True, null=True)
    age_public = models.CharField(max_length=500, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.PUBLIE)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["nom"]
        verbose_name = "association"
        verbose_name_plural = "associations"

    def __str__(self) -> str:
        return self.nom

    def noindex(self) -> bool:
        return compter_mots(self.description) < SEUIL_MOTS_FICHE_ASSOCIATION

    def texte_recherche(self) -> str:
        return " ".join(p for p in [self.description, self.age_public, self.adresse] if p)

    def clean(self):
        if self.site_web and not url_http_sure(self.site_web):
            raise ValidationError({"site_web": "Seules les adresses http ou https sont acceptées."})

    def save(self, *args, **kwargs):
        if self.site_web and not url_http_sure(self.site_web):
            self.site_web = None
        super().save(*args, **kwargs)


class SuggestionAssociation(models.Model):
    class Statut(models.TextChoices):
        EN_ATTENTE = "en_attente", "En attente"
        VALIDE = "valide", "Validée"
        REFUSE = "refuse", "Refusée"

    nom = models.CharField(max_length=255)
    type_association = models.CharField(max_length=80, blank=True, null=True)
    ville = models.CharField(max_length=100)
    departement = models.CharField(max_length=10)
    adresse = models.CharField(max_length=255, blank=True, null=True)
    telephone = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    site_web = models.CharField(max_length=255, blank=True, null=True)
    services = models.TextField(blank=True, null=True)
    age_public = models.CharField(max_length=500, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    contact_auteur = models.EmailField(blank=True, null=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.EN_ATTENTE)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "suggestion d'association"
        verbose_name_plural = "suggestions d'associations"

    def __str__(self) -> str:
        return f"{self.nom} ({self.statut})"

    def publier(self) -> Association:
        asso = Association.objects.create(
            nom=self.nom,
            type_association=self.type_association,
            ville=self.ville,
            departement=self.departement,
            adresse=self.adresse,
            telephone=self.telephone,
            email=self.email,
            site_web=self.site_web,
            services=self.services,
            age_public=self.age_public,
            description=self.description,
            statut=Association.Statut.PUBLIE,
        )
        self.statut = self.Statut.VALIDE
        self.save(update_fields=["statut"])
        return asso


class Livre(models.Model):
    class Statut(models.TextChoices):
        PUBLIE = "publie", "Publié"
        MASQUE = "masque", "Masqué"

    titre = models.CharField(max_length=200)
    auteur = models.CharField(max_length=100)
    annee = models.IntegerField(blank=True, null=True)
    categorie = models.CharField(max_length=50, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    lien = models.CharField(max_length=255, blank=True, null=True)
    type = models.CharField(max_length=50, default="classique")
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.PUBLIE)

    class Meta:
        ordering = ["type", "titre"]
        verbose_name = "livre"
        verbose_name_plural = "livres"

    def __str__(self) -> str:
        return self.titre

    def clean(self):
        if self.lien and not url_http_sure(self.lien):
            raise ValidationError({"lien": "Seules les adresses http ou https sont acceptées."})

    def save(self, *args, **kwargs):
        if self.lien and not url_http_sure(self.lien):
            self.lien = None
        super().save(*args, **kwargs)


class SuggestionLivre(models.Model):
    class Statut(models.TextChoices):
        EN_ATTENTE = "en_attente", "En attente"
        VALIDE = "valide", "Validée"
        REFUSE = "refuse", "Refusée"

    titre = models.CharField(max_length=200)
    auteur = models.CharField(max_length=100)
    annee = models.IntegerField(blank=True, null=True)
    categorie = models.CharField(max_length=50, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    lien = models.CharField(max_length=255, blank=True, null=True)
    contact_auteur = models.EmailField(blank=True, null=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.EN_ATTENTE)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "suggestion de livre"
        verbose_name_plural = "suggestions de livres"

    def __str__(self) -> str:
        return f"{self.titre} ({self.statut})"

    def publier(self) -> Livre:
        livre = Livre.objects.create(
            titre=self.titre,
            auteur=self.auteur,
            annee=self.annee,
            categorie=self.categorie,
            description=self.description,
            lien=self.lien,
            type="suggestion",
            statut=Livre.Statut.PUBLIE,
        )
        self.statut = self.Statut.VALIDE
        self.save(update_fields=["statut"])
        return livre


class Video(models.Model):
    class Type(models.TextChoices):
        VIDEO = "video", "Vidéo"
        CHAINE = "chaine", "Chaîne"

    type = models.CharField(max_length=20, choices=Type.choices)
    titre = models.CharField(max_length=255)
    chaine = models.CharField(max_length=255)
    youtube_id = models.CharField(max_length=11, blank=True, null=True)
    url = models.CharField(max_length=255, blank=True, null=True)
    categorie = models.CharField(max_length=50, blank=True, default="")
    duree = models.CharField(max_length=16, blank=True, null=True)
    pourquoi = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["type", "-created_at"]
        verbose_name = "vidéo"
        verbose_name_plural = "vidéos"

    def __str__(self) -> str:
        return self.titre

    def clean(self):
        if self.url and not url_http_sure(self.url):
            raise ValidationError({"url": "Seules les adresses http ou https sont acceptées."})

    def save(self, *args, **kwargs):
        if self.url and not url_http_sure(self.url):
            self.url = None
        super().save(*args, **kwargs)


class Signalement(models.Model):
    class Statut(models.TextChoices):
        OUVERT = "ouvert", "Ouvert"
        TRAITE = "traite", "Traité"
        REJETE = "rejete", "Rejeté"

    praticien = models.ForeignKey(
        Praticien, blank=True, null=True, on_delete=models.SET_NULL, related_name="signalements"
    )
    praticien_nom = models.CharField(max_length=100, blank=True, null=True)
    association = models.ForeignKey(
        Association, blank=True, null=True, on_delete=models.SET_NULL, related_name="signalements"
    )
    association_nom = models.CharField(max_length=255, blank=True, null=True)
    motif = models.CharField(max_length=200)
    detail = models.TextField(blank=True, null=True)
    contact_auteur = models.EmailField(blank=True, null=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.OUVERT)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "signalement"
        verbose_name_plural = "signalements"

    def __str__(self) -> str:
        cible = self.praticien_nom or self.association_nom or "?"
        return f"{self.motif} — {cible}"


class ContactJournal(models.Model):
    praticien = models.ForeignKey(Praticien, on_delete=models.CASCADE)
    ip = models.GenericIPAddressField()
    email_visiteur = models.EmailField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "entrée du journal de contact"
        verbose_name_plural = "journal de contact"


class SiteSetting(models.Model):
    cle = models.CharField(max_length=64, unique=True)
    valeur = models.TextField(blank=True, default="")

    class Meta:
        verbose_name = "réglage du site"
        verbose_name_plural = "réglages du site"

    def __str__(self) -> str:
        return self.cle

    @classmethod
    def get(cls, cle: str, default: str = "") -> str:
        row = cls.objects.filter(cle=cle).first()
        return row.valeur if row else default

    @classmethod
    def set(cls, cle: str, valeur: str) -> None:
        cls.objects.update_or_create(cle=cle, defaults={"valeur": valeur})


class ConfirmationFiche(models.Model):
    """Une confirmation par fiche et par empreinte d'IP, 30 jours. L'IP en clair n'est pas conservée."""

    praticien = models.ForeignKey(Praticien, on_delete=models.CASCADE)
    ip_hash = models.CharField(max_length=64, default="")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("praticien", "ip_hash")]


class AdminTOTP(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="totp")
    secret = models.CharField(max_length=64)
    confirme = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self) -> str:
        return f"2FA {self.user_id}"
