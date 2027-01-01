"""Recherche FTS5 : plusieurs mots = ET, accents ignorés, préfixe."""

from __future__ import annotations

import re

from django.db import connection

from .fts import ensure_fts
from .texte import jetons_recherche, normaliser_recherche


def _escape_fts_token(jeton: str) -> str | None:
    n = normaliser_recherche(jeton)
    n = re.sub(r"[^a-z0-9]+", "", n)
    if not n:
        return None
    return n


def _match_ids(table: str, terme: str) -> list[int] | None:
    """None = pas de filtre. Liste (éventuellement vide) = ids correspondants, ordre bm25."""
    q = (terme or "").strip()[:120]
    if not q:
        return None
    jetons = [_escape_fts_token(j) for j in jetons_recherche(q)]
    jetons = [j for j in jetons if j]
    if not jetons:
        return None

    ensure_fts()
    # Préfixe pour coller à une saisie partielle (ortho → orthophoniste).
    match = " AND ".join(f"{j}*" for j in jetons)
    sql = f"SELECT rowid FROM {table} WHERE {table} MATCH %s ORDER BY bm25({table})"
    with connection.cursor() as cursor:
        try:
            cursor.execute(sql, [match])
        except Exception:
            return []
        return [int(row[0]) for row in cursor.fetchall()]


def ids_praticiens(terme: str) -> list[int] | None:
    return _match_ids("praticien_fts", terme)


def ids_associations(terme: str) -> list[int] | None:
    return _match_ids("association_fts", terme)


def ids_livres(terme: str) -> list[int] | None:
    return _match_ids("livre_fts", terme)


def ids_videos(terme: str) -> list[int] | None:
    return _match_ids("video_fts", terme)


def filtrer_queryset(qs, ids: list[int] | None):
    if ids is None:
        return qs
    if not ids:
        return qs.none()
    preserved = {pk: i for i, pk in enumerate(ids)}
    objets = [obj for obj in qs.filter(pk__in=ids)]
    objets.sort(key=lambda o: preserved.get(o.pk, 10**9))
    return objets
