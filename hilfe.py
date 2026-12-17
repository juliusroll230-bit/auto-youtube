"""Knopf „Beheben“ und „Neuer Kanal“ (seit 17.12.2026, Julius' Wunsch).

Julius 17.12.: „wenn da irgendwas hakt, dass ich auf den Knopf Beheben gehen kann und es dann automatisch angeschaut
und behoben wird oder eine Nachricht geschickt wird.“ Die Zentrale kann Claude nicht direkt erreichen (sie läuft im
Heimnetz). Darum: 1. ein sicherer Schritt, den die App selbst kann (Skripte neu holen, Zahlen neu laden, Eingang prüfen),
2. eine Nachricht über ntfy (dasselbe Thema, das Claude liest, wenn Julius es als „Eigenes Thema“ einträgt),
3. ein fertiger Prompt zum Kopieren. Nie etwas posten oder hochladen, nie Zugangsdaten in die Nachricht.
"""
import re

# Stationen, bei denen die App selbst etwas Ungefährliches tun kann (Agent der Station -> Satz).
SAFE = {
    "autor": "Ich hole die neuen Skripte noch einmal.",
    "analyst": "Ich lade die Zahlen von YouTube neu.",
    "clipper": "Ich prüfe den Clip-Eingang noch einmal.",
}
# Kanal-Bahn -> Endpunkt zum Verbinden (gleiche Wege wie unter Kanäle verbinden)
CONNECT = {"haupt": "api/connect", "clipi": "api/clipchannel/connect", "wissen": "api/relax/connect",
           "pxen": "api/pxen/connect", "en": "api/en/connect"}
SECRET = re.compile(r"(token|secret|schlüssel|key|passwort|password)\S*\s*[:=]\s*\S+", re.I)


def _clean(text, n=300):
    t = SECRET.sub(r"\1: ***", str(text or "")).replace("\n", " ").strip()
    return t[:n]


def find(ablauf, lane_id, node_id=""):
    """Sucht Bahn und Station in den Ablauf-Daten. Ohne Station: die schlechteste der Bahn."""
    lane = next((l for l in (ablauf or {}).get("lanes") or [] if l.get("id") == lane_id), None)
    if not lane:
        return None, None
    nodes = lane.get("nodes") or []
    node = next((n for n in nodes if n.get("id") == node_id), None) if node_id else None
    if node is None:
        order = {"err": 0, "warn": 1, "work": 2, "ok": 3, "off": 4}
        bad = sorted(nodes, key=lambda n: order.get(n.get("status"), 9))
        node = bad[0] if bad else None
    return lane, node


def needs_connect(lane, node):
    """Fehlt die Verbindung, hilft nur neu verbinden (macht Julius bei Google)."""
    return bool(node and node.get("id") == "kanal" and node.get("status") in ("err", "warn", "off")
                and lane and lane.get("id") in CONNECT)


def safe_step(node):
    a = (node or {}).get("agent")
    return a if a in SAFE else None


def recent_errors(events, n=4):
    own = ("Beheben-Nachricht", "Kanal-Wunsch")
    return [_clean(e.get("text"), 200) for e in (events or [])
            if e.get("level") in ("error", "warn") and not str(e.get("text", "")).startswith(own)][-n:]


def prompt(lane, node, errors):
    """Fertiger Prompt zum Kopieren (Julius mag das)."""
    lines = [f"Shorts-Zentrale: Beim Kanal „{lane.get('name')}“ hakt die Station „{node.get('name')}“.",
             f"Meldung: {_clean(node.get('info')) or 'keine'}"]
    if errors:
        lines.append("Letzte Warnungen: " + " | ".join(errors))
    lines.append("Bitte im Repo juliusroll230-bit/auto-youtube nachsehen, warum das passiert, und es beheben "
                 "(PR, Tests laufen lassen). Erklär mir kurz und einfach, was du gemacht hast.")
    return "\n".join(lines)


def message(lane, node, did, errors):
    """Kurze Push-Nachricht: was hakt, was die App schon versucht hat."""
    parts = [f"{lane.get('name')} · {node.get('name')}: {_clean(node.get('info'), 200) or 'hakt'}"]
    if did:
        parts.append("Schon versucht: " + did)
    if errors:
        parts.append("Zuletzt: " + errors[-1])
    parts.append("#beheben")
    return "\n".join(parts)


def wunsch_prompt(name, idee):
    name, idee = _clean(name, 60), _clean(idee, 500)
    return (f"Shorts-Zentrale: Ich will einen neuen Kanal „{name}“ hinzufügen. Idee: {idee or 'noch offen'}.\n"
            "Bitte im Repo juliusroll230-bit/auto-youtube eine neue Bahn bauen (ablauf.CHANNELS + *_lane, eigener Token, "
            "Knopf zum Verbinden, Sendeplan, Skripte), wie bei Pixel Body. Sag mir, was ich bei YouTube selbst machen muss.")


def record(store, entry, keep=40):
    """Merkt sich Anfragen in hilfe.json (für die Zentrale und zum Nachsehen)."""
    data = store.read("hilfe.json", []) or []
    data = (data + [entry])[-keep:]
    store.write("hilfe.json", data)
    return data
