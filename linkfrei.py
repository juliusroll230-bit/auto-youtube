"""Keine Links in Titeln, Beschreibungen, Tags und Kommentaren (seit 15.12.2026, Julius' Regel).

Julius 15.12.: „bei keiner der Videos in die Beschreibung Links rein, sonst geht das Video nicht online.“
Gilt für alle Kanäle (Hauptkanal, Clipi, Wissen/Pixelkörper, Englisch, Quiet Corner, lange Videos, Shorts).
`yt.py` schickt jeden Text, der zu YouTube geht, durch `clean`. Quellen werden mit `quelle` zu reinem Text
(„Nature (Laskar 1993 …)“ statt der Adresse). @-Namen bleiben als Name ohne @ stehen (YouTube macht sonst einen Link daraus).
"""
import re
from urllib.parse import urlsplit

TLDS = ("com|de|org|net|gov|edu|io|be|ly|gg|tv|co|me|app|info|eu|at|ch|uk|us|to|link|shop|store|xyz|ai|fm|"
        "page|site|online|blog|news|dev|so|ws|cc|nl|fr|es|it|pl|ru|jp|ca|au|int|mil|gl|sh|li|club|live")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
URL = re.compile(r"(?:\b[a-z][a-z0-9+.-]*://|\bwww\.)[^\s<>\"'“”„»«]+", re.I)
DOMAIN = re.compile(r"(?<![@\w.-])(?:[a-zA-Z0-9-]+\.)+(?:" + TLDS + r")\b(?:/[^\s<>\"'“”„»«]*)?")
HANDLE = re.compile(r"(?<![\w@])@([A-Za-z0-9_][A-Za-z0-9_.-]*[A-Za-z0-9_])")
EMPTY_BRACKETS = re.compile(r"\(\s*[:;,.-]*\s*\)|\[\s*\]")
ONLY_PUNCT = re.compile(r"^[\s•\-–—*·:;,.|>👉➡️🔗]*$")


def has_link(text):
    t = text or ""
    return bool(URL.search(t) or DOMAIN.search(t) or EMAIL.search(t) or HANDLE.search(t))


def clean(text):
    """Entfernt Adressen (http, www., example.com/…), E-Mails und macht @Namen zu Namen. Räumt leere Reste auf."""
    if not text:
        return text or ""
    t = EMAIL.sub("", text)
    t = URL.sub("", t)
    t = DOMAIN.sub("", t)
    t = HANDLE.sub(r"\1", t)
    t = EMPTY_BRACKETS.sub("", t)
    lines = []
    for line in t.split("\n"):
        line = re.sub(r"[ \t]{2,}", " ", line).rstrip()
        line = re.sub(r"\s+([,.;:!?])", r"\1", line)
        if line.strip() and ONLY_PUNCT.match(line):
            continue
        lines.append(line)
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return out


def _site(url):
    host = (urlsplit(url if "://" in url else "http://" + url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if "doi.org" in host:
        doi = urlsplit(url).path.strip("/")
        return f"Fachartikel, DOI {doi}" if re.fullmatch(r"10\.\d+/[\w.()/-]+", doi) and not DOMAIN.search(doi) else "Fachartikel"
    if "wikipedia.org" in host:
        return "Wikipedia"
    parts = host.split(".")
    name = parts[-2] if len(parts) >= 2 else host
    if name in ("co", "com", "gov", "ac", "org") and len(parts) >= 3:
        name = parts[-3]
    if parts[0] in ("nasa", "science") and len(parts) > 2 and parts[-2] == "nasa":
        name = "nasa"
    return {"nasa": "NASA", "mit": "MIT", "esa": "ESA", "who": "WHO", "nih": "NIH", "bbc": "BBC",
            "arxiv": "arXiv", "weather": "US Wetterdienst"}.get(name, name[:1].upper() + name[1:])


def _nackt(s):
    """Nur Buchstaben und Ziffern, damit „Mental Floss“ und „mentalfloss.com“ als gleich gelten."""
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss"))


def quelle(text):
    """Eine Quelle als Text ohne Link: Name der Seite plus Notiz in Klammern, falls vorhanden."""
    text = (text or "").strip()
    m = URL.search(text) or DOMAIN.search(text)
    if not m:
        return clean(text)
    site = _site(m.group(0))
    rest = clean(text[:m.start()] + text[m.end():]).strip()
    if not rest:
        return site
    if rest.startswith("(") and rest.endswith(")"):
        rest = rest[1:-1].strip()
    return f"{site} ({rest})" if _nackt(site) not in _nackt(rest) else rest


def quellen(items):
    """Liste von Quellen ohne Links, doppelte Namen nur einmal."""
    out = []
    for q in items or []:
        s = quelle(q)
        if s and s not in out:
            out.append(s)
    return out
