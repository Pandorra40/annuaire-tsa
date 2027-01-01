from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from annuaire.anti_spam import jeton_formulaire
from annuaire.fts import rebuild_fts
from annuaire.models import AdminTOTP
from annuaire.totp import code_totp
from annuaire.models import (
    Association,
    Livre,
    Praticien,
    PraticienContact,
    Signalement,
    SiteSetting,
    SuggestionPraticien,
    Video,
)


def _praticien(**kwargs):
    data = dict(
        nom="Camille Exemple",
        type="Psychologue",
        ville="Lyon",
        departement="69",
        telephone="04 00 00 00 01",
        ages="Enfant,Adolescent",
        adeli="10000000001",
        statut=Praticien.Statut.PUBLIE,
        fait_bilans=1,
        teleconsultation=True,
    )
    data.update(kwargs)
    return Praticien.objects.create(**data)


class PagesPubliquesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("createcachetable")
        cls.p = _praticien()
        _praticien(nom="Alex Fictif", type="Orthophoniste", ville="Beziers", departement="34", adeli="10000000002", telephone="", site_web="https://example.org/alex")
        Association.objects.create(
            nom="Association Démo",
            ville="Lyon",
            departement="69",
            description="Association fictive de démonstration pour les familles concernées par les troubles du spectre autistique dans la région lyonnaise et au-delà.",
        )
        Livre.objects.create(titre="Guide démo", auteur="Auteur Fictif", categorie="guide pratique")
        Video.objects.create(type="chaine", titre="Chaîne démo", chaine="Démo", url="https://www.youtube.com/@demo/videos", pourquoi="Exemple")
        rebuild_fts()

    def test_accueil(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Camille Exemple")
        self.assertContains(r, "Annuaire TSA")

    def test_fiche_praticien(self):
        r = self.client.get(f"/praticien/{self.p.id}")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Camille Exemple")
        self.assertNotContains(r, "praticien-demo@")

    def test_departement_et_ville(self):
        self.assertEqual(self.client.get("/departement/69").status_code, 200)
        self.assertContains(self.client.get("/departement/69"), "Camille Exemple")
        r = self.client.get("/ville/lyon")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Camille Exemple")

    def test_associations_cra_ressources_legales(self):
        for url in [
            "/associations",
            "/cra",
            "/ressources/livres",
            "/ressources/videos",
            "/apropos",
            "/contact",
            "/mentions",
            "/donnees-praticiens",
            "/remerciements",
            "/suggerer",
            "/associations/suggerer",
            "/ressources/livres/suggerer",
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_redirections(self):
        self.assertEqual(self.client.get("/ressources").status_code, 301)
        self.assertEqual(self.client.get("/couts").status_code, 301)
        self.assertEqual(self.client.get("/recherche").status_code, 301)
        self.assertEqual(self.client.get("/stats").status_code, 404)
        r = self.client.get("/suggerer/")
        self.assertEqual(r.status_code, 301)
        self.assertEqual(r.url, "/suggerer")

    def test_robots_sitemap(self):
        robots = self.client.get("/robots.txt")
        self.assertEqual(robots.status_code, 200)
        self.assertNotContains(robots, "gestion-interne")
        self.assertContains(robots, "Disallow: /signaler")
        sitemap = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap.status_code, 200)
        self.assertContains(sitemap, f"/praticien/{self.p.id}")

    def test_fiche_masquee_introuvable(self):
        cachee = _praticien(nom="Masquée", statut=Praticien.Statut.MASQUEE, adeli="10000000003")
        self.assertEqual(self.client.get(f"/praticien/{cachee.id}").status_code, 404)


class RechercheTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("createcachetable")
        _praticien()
        _praticien(nom="Alex Fictif", type="Orthophoniste", ville="Béziers", departement="34", adeli="10000000002", site_web="https://example.org/alex")
        rebuild_fts()

    def test_recherche_ville_sans_accent(self):
        r = self.client.get("/", {"q": "beziers"})
        self.assertContains(r, "Alex Fictif")
        self.assertNotContains(r, "Camille Exemple")

    def test_recherche_et_metier_ville(self):
        r = self.client.get("/", {"q": "orthophoniste beziers"})
        self.assertContains(r, "Alex Fictif")
        r2 = self.client.get("/", {"q": "orthophoniste lyon"})
        self.assertNotContains(r2, "Alex Fictif")
        self.assertNotContains(r2, "Camille Exemple")

    def test_filtre_bilan_inconnu_exclu_du_oui(self):
        _praticien(nom="Sans info bilans", ville="Nantes", departement="44", adeli="10000000004", fait_bilans=None, telephone="02 00 00 00 00")
        rebuild_fts()
        r = self.client.get("/", {"bilans": "oui"})
        self.assertContains(r, "Camille Exemple")
        self.assertNotContains(r, "Sans info bilans")


class FormulairesTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        self.p = _praticien()
        rebuild_fts()

    def test_suggestion_praticien_ok(self):
        r = self.client.post(
            "/suggerer",
            {
                "nom": "Nouveau Pro",
                "type": "Psychologue",
                "ville": "Lille",
                "departement": "59",
                "telephone": "03 00 00 00 00",
                "ages": ["Enfant"],
                "adeli": "12345678901",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 302)
        self.assertEqual(SuggestionPraticien.objects.count(), 1)

    def test_suggestion_sans_rpps_refusee(self):
        r = self.client.post(
            "/suggerer",
            {
                "nom": "Sans Id",
                "type": "Psychologue",
                "ville": "Lille",
                "departement": "59",
                "telephone": "03 00 00 00 00",
                "ages": ["Enfant"],
            },
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(SuggestionPraticien.objects.count(), 0)
        self.assertContains(r, "RPPS")

    def test_honeypot_ne_cree_rien(self):
        r = self.client.post(
            "/suggerer",
            {
                "nom": "Bot",
                "type": "Psychologue",
                "ville": "Lille",
                "departement": "59",
                "telephone": "03 00 00 00 00",
                "ages": ["Enfant"],
                "adeli": "12345678901",
                "adresse_complement": "spam",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 302)
        self.assertEqual(SuggestionPraticien.objects.count(), 0)

    def test_signalement(self):
        r = self.client.post(
            f"/signaler?id={self.p.id}",
            {
                "id": str(self.p.id),
                "motif": "Doublon",
                "detail": "Cette fiche semble en double avec une autre.",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Signalement.objects.count(), 1)

    def test_suggestion_livre(self):
        r = self.client.post(
            "/ressources/livres/suggerer",
            {"titre": "Titre démo", "auteur": "Auteur", "jeton_temps": jeton_formulaire()},
        )
        self.assertEqual(r.status_code, 302)

    def test_suggestion_association(self):
        r = self.client.post(
            "/associations/suggerer",
            {"nom": "Asso test", "ville": "Lyon", "departement": "69", "jeton_temps": jeton_formulaire()},
        )
        self.assertEqual(r.status_code, 302)


class ContactEmailTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        self.p = _praticien()
        self.contact = PraticienContact.objects.create(
            praticien=self.p, email="praticien-demo@example.org", actif=True
        )

    def test_email_jamais_affiche(self):
        r = self.client.get(f"/praticien/{self.p.id}")
        self.assertContains(r, "Écrire au praticien")
        self.assertNotContains(r, "praticien-demo@example.org")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_envoi_contact(self):
        from django.core import mail
        import time

        r = self.client.post(
            f"/praticien/{self.p.id}/contact",
            {
                "nom": "Parent Demo",
                "email": "parent@example.org",
                "message": "Bonjour, je souhaite un rendez-vous.",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["praticien-demo@example.org"])
        self.assertNotIn("praticien-demo@example.org", r.url)

    def test_desactivation_get_ne_coupe_pas(self):
        token = self.contact.token_desact
        r = self.client.get(f"/api/contact?desactiver={token}")
        self.assertEqual(r.status_code, 200)
        self.contact.refresh_from_db()
        self.assertTrue(self.contact.actif)
        r2 = self.client.post("/api/contact", {"desactiver": token})
        self.assertEqual(r2.status_code, 200)
        self.contact.refresh_from_db()
        self.assertFalse(self.contact.actif)


class AdminAccesTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        User = get_user_model()
        self.user = User.objects.create_superuser("adminpoc", "admin@example.org", "MotDePasseLong1!")

    def test_admin_chemin_non_standard(self):
        r = self.client.get("/admin")
        self.assertEqual(r.status_code, 404)
        r2 = self.client.get("/gestion-interne/")
        self.assertIn(r2.status_code, {200, 302})

    def test_admin_login_requis(self):
        r = self.client.get("/gestion-interne/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/gestion-interne/login/", r.url)

    def test_admin_connecte(self):
        self.client.login(username="adminpoc", password="MotDePasseLong1!")
        r = self.client.get("/gestion-interne/")
        self.assertEqual(r.status_code, 200)

    @override_settings(ADMIN_ALLOWED_CIDRS=["10.0.0.0/8"])
    def test_admin_refuse_hors_reseau(self):
        r = self.client.get("/gestion-interne/login/", REMOTE_ADDR="127.0.0.1")
        self.assertEqual(r.status_code, 403)

    @override_settings(ADMIN_ALLOWED_CIDRS=["127.0.0.0/8"])
    def test_admin_autorise_reseau(self):
        r = self.client.get("/gestion-interne/login/", REMOTE_ADDR="127.0.0.1")
        self.assertEqual(r.status_code, 200)

    @override_settings(
        ADMIN_ALLOWED_CIDRS=["10.0.0.0/8"],
        BEHIND_PROXY=True,
        TRUSTED_PROXY_CIDRS=["192.0.2.0/24"],
    )
    def test_admin_ignore_x_real_ip_usurpe(self):
        r = self.client.get(
            "/gestion-interne/login/",
            REMOTE_ADDR="127.0.0.1",
            HTTP_X_REAL_IP="10.1.2.3",
        )
        self.assertEqual(r.status_code, 403)

    @override_settings(
        ADMIN_ALLOWED_CIDRS=["10.0.0.0/8"],
        BEHIND_PROXY=True,
        TRUSTED_PROXY_CIDRS=["127.0.0.1/32"],
    )
    def test_admin_accepte_x_real_ip_du_proxy(self):
        r = self.client.get(
            "/gestion-interne/login/",
            REMOTE_ADDR="127.0.0.1",
            HTTP_X_REAL_IP="10.1.2.3",
        )
        self.assertEqual(r.status_code, 200)

    def test_login_admin_limite(self):
        for _ in range(10):
            self.client.post(
                "/gestion-interne/login/",
                {"username": "adminpoc", "password": "faux"},
                REMOTE_ADDR="127.0.0.1",
            )
        r = self.client.post(
            "/gestion-interne/login/",
            {"username": "adminpoc", "password": "faux"},
            REMOTE_ADDR="127.0.0.1",
        )
        self.assertEqual(r.status_code, 429)

    def test_publication_suggestion_admin(self):
        s = SuggestionPraticien.objects.create(
            nom="Publiable",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            telephone="04 00 00 00 09",
            ages="Adulte",
            adeli="10987654321",
        )
        s.publier()
        self.assertTrue(Praticien.objects.filter(nom="Publiable").exists())


class MaintenanceTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        SiteSetting.set("maintenance_actif", "1")
        SiteSetting.set("maintenance_message", "Pause technique.")

    def test_visiteur_redirige(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.url, "/maintenance")
        page = self.client.get("/maintenance")
        self.assertEqual(page.status_code, 503)
        self.assertContains(page, "Pause technique.", status_code=503)


class ImportSqliteTests(TestCase):
    def test_importer_sqlite_compte_seulement(self):
        import sqlite3
        import tempfile
        from io import StringIO
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.sqlite3"
            src = sqlite3.connect(source)
            src.execute(
                "CREATE TABLE praticiens (id INTEGER, nom TEXT, type TEXT, ville TEXT, departement TEXT, statut TEXT, adeli TEXT)"
            )
            src.execute(
                "INSERT INTO praticiens VALUES (9, 'Import Fictif', 'Psychologue', 'Lyon', '69', 'publie', '10000000009')"
            )
            src.commit()
            src.close()
            sortie = StringIO()
            call_command("importer_sqlite", source=str(source), vider=True, stdout=sortie)
            texte = sortie.getvalue()
            self.assertIn("praticiens: 1", texte)
            self.assertNotIn("Import Fictif", texte)
            self.assertTrue(Praticien.objects.filter(pk=9, nom="Import Fictif").exists())


class ImportDumpTests(TestCase):
    def test_parse_insert(self):
        from annuaire.mysql_dump import iter_inserts

        sql = "INSERT INTO `praticiens` (`id`, `nom`, `type`) VALUES (1, 'Camille \\'Exemple', 'Psychologue');\n"
        rows = list(iter_inserts(sql))
        self.assertEqual(rows[0][0], "praticiens")
        self.assertEqual(rows[0][2][0][1], "Camille 'Exemple")

    def test_vider_et_import_dans_une_transaction(self):
        from django.core.management import call_command
        from io import StringIO
        import tempfile
        from pathlib import Path

        _praticien(nom="Avant import", adeli="10000000077")
        sql = (
            "INSERT INTO `praticiens` (`id`, `nom`, `type`, `ville`, `departement`, `telephone`, `statut`) "
            "VALUES (42, 'Apres import', 'Psychologue', 'Lyon', '69', '04 00 00 00 42', 'publie');\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            chemin = Path(tmp) / "dump.sql"
            chemin.write_text(sql, encoding="utf-8")
            call_command("importer_mysql", dump=str(chemin), vider=True, stdout=StringIO())
        self.assertFalse(Praticien.objects.filter(nom="Avant import").exists())
        self.assertTrue(Praticien.objects.filter(nom="Apres import").exists())


class DurcissementTests(TestCase):
    def setUp(self):
        call_command("createcachetable")

    def test_url_javascript_non_rendue(self):
        p = _praticien(site_web="javascript:alert(1)", telephone="04 00 00 00 08", adeli="10000000008")
        p.refresh_from_db()
        self.assertFalse(p.site_web)
        r = self.client.get(f"/praticien/{p.id}")
        self.assertNotContains(r, "javascript:")

    def test_signalement_fiche_masquee_refuse(self):
        cachee = _praticien(nom="Cachee", statut=Praticien.Statut.MASQUEE, adeli="10000000009")
        r = self.client.post(
            "/signaler",
            {
                "id": str(cachee.id),
                "motif": "Doublon",
                "detail": "Cette fiche semble en double avec une autre.",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 404)
        self.assertEqual(Signalement.objects.count(), 0)

    def test_jeton_absent_ne_cree_pas_de_suggestion(self):
        r = self.client.post(
            "/suggerer",
            {
                "nom": "Sans jeton",
                "type": "Psychologue",
                "ville": "Lille",
                "departement": "59",
                "telephone": "03 00 00 00 00",
                "ages": ["Enfant"],
                "adeli": "12345678901",
            },
        )
        self.assertEqual(r.status_code, 302)
        self.assertEqual(SuggestionPraticien.objects.count(), 0)

    def test_sauvegarde_sqlite(self):
        import sqlite3
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.sqlite3"
            src = sqlite3.connect(source)
            src.execute("PRAGMA journal_mode=WAL")
            src.execute("CREATE TABLE t (id INTEGER)")
            src.execute("INSERT INTO t VALUES (1)")
            src.commit()
            cible = Path(tmp) / "copie.sqlite3"
            dst = sqlite3.connect(cible)
            src.backup(dst)
            dst.close()
            src.close()
            relu = sqlite3.connect(cible)
            self.assertEqual(relu.execute("SELECT id FROM t").fetchone()[0], 1)
            relu.close()

    @override_settings(ADMIN_2FA_OBLIGATOIRE=True)
    def test_admin_exige_le_second_facteur(self):
        User = get_user_model()
        user = User.objects.create_superuser("admin2fa", "a@example.org", "MotDePasseLong1!")
        secret = "JBSWY3DPEHPK3PXP"
        AdminTOTP.objects.create(user=user, secret=secret, confirme=True)
        self.client.login(username="admin2fa", password="MotDePasseLong1!")
        r = self.client.get("/gestion-interne/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/gestion-interne/2fa", r.url)
        mauvais = self.client.post("/gestion-interne/2fa", {"code": "000000"})
        self.assertContains(mauvais, "Code incorrect")
        ok = self.client.post("/gestion-interne/2fa", {"code": code_totp(secret)})
        self.assertEqual(ok.status_code, 302)
        admin = self.client.get("/gestion-interne/")
        self.assertEqual(admin.status_code, 200)

    @override_settings(
        ADMIN_ALLOWED_CIDRS=["100.64.0.20/32"],
        BEHIND_PROXY=True,
        TRUSTED_PROXY_CIDRS=["100.64.0.10/32"],
    )
    def test_admin_via_npm_et_netbird(self):
        # Le conteneur voit l'IP NetBird du VPS ; NPMplus pose l'IP NetBird du poste admin.
        refuse = self.client.get(
            "/gestion-interne/login/",
            REMOTE_ADDR="100.64.0.10",
            HTTP_X_REAL_IP="203.0.113.9",
        )
        self.assertEqual(refuse.status_code, 403)
        ok = self.client.get(
            "/gestion-interne/login/",
            REMOTE_ADDR="100.64.0.10",
            HTTP_X_REAL_IP="100.64.0.20",
        )
        self.assertEqual(ok.status_code, 200)
        usurpe = self.client.get(
            "/gestion-interne/login/",
            REMOTE_ADDR="203.0.113.9",
            HTTP_X_REAL_IP="100.64.0.20",
        )
        self.assertEqual(usurpe.status_code, 403)
