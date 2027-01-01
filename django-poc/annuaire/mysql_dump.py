"""Lecture d'un dump MySQL / MariaDB (INSERT) sans pilote MySQL."""

from __future__ import annotations

import re
from typing import Iterator

INSERT_RE = re.compile(
    r"INSERT INTO\s+`?(?P<table>[a-zA-Z0-9_]+)`?\s*(?:\((?P<cols>[^)]+)\))?\s*VALUES\s*(?P<values>.+?);\s*$",
    re.IGNORECASE | re.DOTALL,
)


def _split_sql_values(bloc: str) -> list[str]:
    rows = []
    courant = []
    profondeur = 0
    dans_chaine = False
    escape = False
    quote = ""
    for ch in bloc:
        if dans_chaine:
            courant.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == quote:
                dans_chaine = False
            continue
        if ch in {"'", '"'}:
            dans_chaine = True
            quote = ch
            courant.append(ch)
            continue
        if ch == "(":
            profondeur += 1
            if profondeur == 1:
                courant = []
                continue
        if ch == ")":
            profondeur -= 1
            if profondeur == 0:
                rows.append("".join(courant))
                courant = []
                continue
        if profondeur >= 1:
            courant.append(ch)
    return rows


def _parse_row(row: str) -> list:
    valeurs = []
    courant = []
    dans_chaine = False
    escape = False
    quote = ""
    i = 0
    while i < len(row):
        ch = row[i]
        if dans_chaine:
            if escape:
                mapping = {"n": "\n", "r": "\r", "t": "\t", "0": "\0"}
                courant.append(mapping.get(ch, ch))
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == quote:
                dans_chaine = False
            else:
                courant.append(ch)
            i += 1
            continue
        if ch in {"'", '"'}:
            dans_chaine = True
            quote = ch
            i += 1
            continue
        if ch == ",":
            valeurs.append(_coerce("".join(courant).strip()))
            courant = []
            i += 1
            continue
        courant.append(ch)
        i += 1
    if courant or row.endswith(","):
        valeurs.append(_coerce("".join(courant).strip()))
    return valeurs


def _coerce(brut: str):
    if brut.upper() == "NULL" or brut == "":
        return None
    if brut.startswith("'") and brut.endswith("'"):
        return brut[1:-1]
    if re.fullmatch(r"-?\d+", brut):
        return int(brut)
    if re.fullmatch(r"-?\d+\.\d+", brut):
        return float(brut)
    return brut


def iter_inserts(sql: str) -> Iterator[tuple[str, list[str] | None, list[list]]]:
    # Recolle les INSERT éventuellement coupés sur plusieurs lignes.
    tampon = []
    for ligne in sql.splitlines():
        if not tampon and not ligne.lstrip().upper().startswith("INSERT INTO"):
            continue
        tampon.append(ligne)
        if ligne.rstrip().endswith(";"):
            stmt = "\n".join(tampon)
            tampon = []
            m = INSERT_RE.match(stmt.strip())
            if not m:
                continue
            table = m.group("table")
            cols = None
            if m.group("cols"):
                cols = [c.strip().strip("`") for c in m.group("cols").split(",")]
            rows = [_parse_row(r) for r in _split_sql_values(m.group("values"))]
            yield table, cols, rows
