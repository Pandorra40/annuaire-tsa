from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse


def id_video_youtube(url: str) -> str | None:
    try:
        u = urlparse(url.strip())
    except ValueError:
        return None
    host = (u.hostname or "").removeprefix("www.").lower()
    ident = None
    if host == "youtu.be":
        ident = (u.path or "").lstrip("/").split("/")[0] or None
    elif host in {"youtube.com", "m.youtube.com", "youtube-nocookie.com"}:
        if u.path == "/watch":
            ident = (parse_qs(u.query).get("v") or [None])[0]
        else:
            m = re.match(r"^/(?:shorts|embed|v)/([^/]+)", u.path or "")
            ident = m.group(1) if m else None
    if ident and re.fullmatch(r"[A-Za-z0-9_-]{11}", ident):
        return ident
    return None


def url_chaine_youtube(url: str) -> str | None:
    try:
        u = urlparse(url.strip())
    except ValueError:
        return None
    host = (u.hostname or "").removeprefix("www.").lower()
    if host not in {"youtube.com", "m.youtube.com"}:
        return None
    path = (u.path or "").rstrip("/")
    m = re.match(
        r"^/(@[A-Za-z0-9._-]{3,30}|channel/UC[A-Za-z0-9_-]{22}|c/[A-Za-z0-9._-]{1,60}|user/[A-Za-z0-9._-]{1,60})(?:/videos)?$",
        path,
    )
    if not m:
        return None
    return f"https://www.youtube.com/{m.group(1)}/videos"
