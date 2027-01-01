"""Jeu de démonstration fictif — aucune donnée personnelle réelle."""

from django.core.management.base import BaseCommand

from annuaire.fts import rebuild_fts
from annuaire.models import Association, Livre, Praticien, PraticienContact, Video


class Command(BaseCommand):
    help = "Charge des fiches fictives pour essayer le POC en local."

    def handle(self, *args, **options):
        if Praticien.objects.exists():
            self.stdout.write("Des praticiens existent déjà : rien n'a été chargé.")
            return

        p1 = Praticien.objects.create(
            nom="Camille Exemple",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            adresse="1 rue de la Démo",
            telephone="04 00 00 00 01",
            site_web="https://example.org/camille",
            teleconsultation=True,
            delai="Quelques semaines",
            ages="Enfant,Adolescent",
            types_intervention="Accompagnement parental, guidance.",
            tarifs="Séance : tarif fictif de démonstration.",
            fait_bilans=1,
            adeli="10000000001",
            statut=Praticien.Statut.PUBLIE,
        )
        PraticienContact.objects.create(
            praticien=p1,
            email="praticien-demo@example.org",
            actif=True,
        )
        Praticien.objects.create(
            nom="Structure Démo TSA",
            type="Structure",
            ville="Béziers",
            ville2="Montpellier",
            departement="34",
            departement2="34",
            telephone="04 00 00 00 02",
            ages="Enfant,Adulte",
            adeli="123456789",
            fait_bilans=None,
            statut=Praticien.Statut.PUBLIE,
        )
        Praticien.objects.create(
            nom="Alex Fictif",
            type="Orthophoniste",
            ville="Paris",
            departement="75",
            site_web="https://example.org/alex",
            ages="Enfant",
            adeli="10000000002",
            teleconsultation=False,
            fait_bilans=0,
            statut=Praticien.Statut.PUBLIE,
        )
        Association.objects.create(
            nom="Association Démo des Familles",
            type_association="Association de familles",
            ville="Lyon",
            departement="69",
            telephone="04 00 00 00 03",
            email="asso-demo@example.org",
            site_web="https://example.org/asso",
            services="Groupes de parole, information.",
            description=(
                "Association fictive de démonstration pour les familles concernées "
                "par les troubles du spectre autistique dans la région lyonnaise. "
                "Elle propose des temps d'échange et oriente vers les ressources locales."
            ),
        )
        Livre.objects.create(
            titre="Comprendre l'autisme (démo)",
            auteur="Auteur Fictif",
            annee=2020,
            categorie="guide pratique",
            description="Livre de démonstration, sans contenu réel.",
            type="classique",
        )
        Video.objects.create(
            type=Video.Type.CHAINE,
            titre="Chaîne de démonstration",
            chaine="Démo TSA",
            url="https://www.youtube.com/@demo-tsa/videos",
            pourquoi="Exemple de chaîne, données fictives.",
        )
        rebuild_fts()
        self.stdout.write(self.style.SUCCESS("Jeu de démonstration chargé."))
