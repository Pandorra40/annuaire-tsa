from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .texte import jetons_recherche, normaliser_recherche

DATA_FILE = Path(__file__).resolve().parent / "data" / "cra.json"


@lru_cache(maxsize=1)
def charger_cra() -> dict:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def centres() -> list[dict]:
    return list(charger_cra()["centres"])


def description_intimagir() -> str:
    return charger_cra().get("description_intimagir") or ""


def filtrer_centres(terme: str = "", categorie: str = "CRA", region: str = "") -> list[dict]:
    resultats = centres()
    if categorie and categorie != "tous":
        resultats = [c for c in resultats if c.get("categorie") == categorie]
    if region:
        resultats = [c for c in resultats if c.get("region") == region]
    q = (terme or "").strip()
    if not q:
        return resultats
    jetons = [normaliser_recherche(j) for j in jetons_recherche(q)]
    retenus = []
    for c in resultats:
        blob = normaliser_recherche(
            " ".join(
                [
                    c.get("nom") or "",
                    c.get("region") or "",
                    c.get("ville") or "",
                    " ".join(c.get("departements") or []),
                    c.get("specialisation") or "",
                    c.get("adresse") or "",
                    c.get("publicConcerne") or "",
                ]
            )
        )
        if all(j in blob for j in jetons):
            retenus.append(c)
    return retenus


def regions() -> list[str]:
    vues = []
    for c in centres():
        r = c.get("region")
        if r and r not in vues:
            vues.append(r)
    return vues
