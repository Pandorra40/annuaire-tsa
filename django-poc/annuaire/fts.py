"""Index SQLite FTS5 pour les contenus publiés."""

from __future__ import annotations

from django.db import connection

FTS_TABLES = {
    "praticien_fts": """
        CREATE VIRTUAL TABLE IF NOT EXISTS praticien_fts USING fts5(
            nom, ville, ville2, departement, departement2, type, texte,
            tokenize = 'unicode61 remove_diacritics 2'
        )
    """,
    "association_fts": """
        CREATE VIRTUAL TABLE IF NOT EXISTS association_fts USING fts5(
            nom, ville, departement, services, texte,
            tokenize = 'unicode61 remove_diacritics 2'
        )
    """,
    "livre_fts": """
        CREATE VIRTUAL TABLE IF NOT EXISTS livre_fts USING fts5(
            titre, auteur, categorie, texte,
            tokenize = 'unicode61 remove_diacritics 2'
        )
    """,
    "video_fts": """
        CREATE VIRTUAL TABLE IF NOT EXISTS video_fts USING fts5(
            titre, chaine, pourquoi, texte,
            tokenize = 'unicode61 remove_diacritics 2'
        )
    """,
}


def ensure_fts() -> None:
    with connection.cursor() as cursor:
        for sql in FTS_TABLES.values():
            cursor.execute(sql)


def rebuild_fts() -> None:
    from .models import Association, Livre, Praticien, Video

    ensure_fts()
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM praticien_fts")
        cursor.execute("DELETE FROM association_fts")
        cursor.execute("DELETE FROM livre_fts")
        cursor.execute("DELETE FROM video_fts")

        for p in Praticien.objects.filter(statut=Praticien.Statut.PUBLIE):
            cursor.execute(
                """
                INSERT INTO praticien_fts(rowid, nom, ville, ville2, departement, departement2, type, texte)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    p.id, p.nom, p.ville, p.ville2 or "", p.departement, p.departement2 or "",
                    p.type, p.texte_recherche(),
                ],
            )
        for a in Association.objects.filter(statut=Association.Statut.PUBLIE):
            cursor.execute(
                """
                INSERT INTO association_fts(rowid, nom, ville, departement, services, texte)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                [a.id, a.nom, a.ville, a.departement, a.services or "", a.texte_recherche()],
            )
        for livre in Livre.objects.filter(statut=Livre.Statut.PUBLIE):
            cursor.execute(
                """
                INSERT INTO livre_fts(rowid, titre, auteur, categorie, texte)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [livre.id, livre.titre, livre.auteur, livre.categorie or "", livre.description or ""],
            )
        for v in Video.objects.all():
            cursor.execute(
                """
                INSERT INTO video_fts(rowid, titre, chaine, pourquoi, texte)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [v.id, v.titre, v.chaine, v.pourquoi, f"{v.titre} {v.chaine} {v.pourquoi}"],
            )


def indexer_praticien(praticien) -> None:
    ensure_fts()
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM praticien_fts WHERE rowid = %s", [praticien.id])
        if praticien.statut == praticien.Statut.PUBLIE:
            cursor.execute(
                """
                INSERT INTO praticien_fts(rowid, nom, ville, ville2, departement, departement2, type, texte)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    praticien.id, praticien.nom, praticien.ville, praticien.ville2 or "",
                    praticien.departement, praticien.departement2 or "", praticien.type,
                    praticien.texte_recherche(),
                ],
            )


def supprimer_praticien(praticien_id: int) -> None:
    ensure_fts()
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM praticien_fts WHERE rowid = %s", [praticien_id])


def indexer_association(association) -> None:
    ensure_fts()
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM association_fts WHERE rowid = %s", [association.id])
        if association.statut == association.Statut.PUBLIE:
            cursor.execute(
                """
                INSERT INTO association_fts(rowid, nom, ville, departement, services, texte)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                [
                    association.id, association.nom, association.ville, association.departement,
                    association.services or "", association.texte_recherche(),
                ],
            )


def supprimer_association(association_id: int) -> None:
    ensure_fts()
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM association_fts WHERE rowid = %s", [association_id])


def indexer_livre(livre) -> None:
    ensure_fts()
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM livre_fts WHERE rowid = %s", [livre.id])
        if livre.statut == livre.Statut.PUBLIE:
            cursor.execute(
                """
                INSERT INTO livre_fts(rowid, titre, auteur, categorie, texte)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [livre.id, livre.titre, livre.auteur, livre.categorie or "", livre.description or ""],
            )


def supprimer_livre(livre_id: int) -> None:
    ensure_fts()
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM livre_fts WHERE rowid = %s", [livre_id])


def indexer_video(video) -> None:
    ensure_fts()
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM video_fts WHERE rowid = %s", [video.id])
        cursor.execute(
            """
            INSERT INTO video_fts(rowid, titre, chaine, pourquoi, texte)
            VALUES (%s, %s, %s, %s, %s)
            """,
            [video.id, video.titre, video.chaine, video.pourquoi, f"{video.titre} {video.chaine} {video.pourquoi}"],
        )


def supprimer_video(video_id: int) -> None:
    ensure_fts()
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM video_fts WHERE rowid = %s", [video_id])
