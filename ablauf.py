"""Ablauf-Übersicht wie n8n (seit 12.12.2026, Julius' Wunsch).

Baut aus den Dashboard-Daten (store.dashboard + Extras aus server.py) eine Landkarte: je Kanal eine Bahn mit
Stationen (Skript → Rendern → Prüfung → Upload → Kanal → Lernen), dazu Mia. Jede Station hat einen Status
(ok, work, warn, err, off), eine Kennzahl und einen Satz. Oben steht, wo es gerade hakt.
Liest nur, was das Dashboard schon hat (keine Dateien, kein Netz), damit /api/dashboard schnell bleibt.
"""
import datetime as dt
import os

ORDER = {"err": 0, "warn": 1, "work": 2, "ok": 3, "off": 4}


def _node(id, name, icon, status, value, info, link, agent=None, fluss=0, was=""):
    """`fluss` = wie viele Dinge gerade zur nächsten Station unterwegs sind (0 bis 4, nur Anzeige auf dem Board),
    `was` = was das ist („Videos“, „Skripte“ …). Daraus laufen die Leuchtpunkte auf den Kabeln (Baukasten, 18.12.2026)."""
    return {"id": id, "name": name, "icon": icon, "status": status, "value": value, "info": info,
            "link": link, "agent": agent, "fluss": max(0, min(4, int(fluss or 0))), "was": was}


def _agent(d, aid):
    return next((a for a in d.get("agents") or [] if a.get("id") == aid), {}) or {}


def _agent_status(a, fallback="ok"):
    s = a.get("state")
    return {"arbeitet": "work", "fehler": "err", "aus": "off", "wartet": "warn"}.get(s, fallback)


def _hhmm(iso):
    try:
        return dt.datetime.fromisoformat(iso).strftime("%H:%M")
    except (TypeError, ValueError):
        return None


def _age_h(iso, now):
    try:
        t = dt.datetime.fromisoformat(iso)
        if t.tzinfo is None and now.tzinfo is not None:
            t = t.replace(tzinfo=now.tzinfo)
        return (now - t).total_seconds() / 3600
    except (TypeError, ValueError):
        return None


def _when(iso, now):
    """"heute 18:00" / "morgen 12:00" / "Fr 12:00"."""
    try:
        t = dt.datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return None
    days = (t.date() - now.date()).days
    pre = "heute" if days == 0 else "morgen" if days == 1 else ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"][t.weekday()]
    return f"{pre} {t:%H:%M}"


def main_lane(d, now):
    q = d.get("queue") or []
    ready = sum(1 for x in q if x.get("ready"))
    posted = [p for p in d.get("posted") or [] if p.get("kind") != "clip" and p.get("channel") not in ("clips",)]
    autor, studio, pub = _agent(d, "autor"), _agent(d, "studio"), _agent(d, "publisher")
    analyst = _agent(d, "analyst")
    nodes = []

    # 1. Skripte
    st = "err" if not q else "warn" if len(q) < 5 else "ok"
    if _agent_status(autor) in ("err", "work"):
        st = _agent_status(autor) if st == "ok" or _agent_status(autor) == "err" else st
    info = ("Keine Skripte mehr. Die tägliche Aufgabe muss neue schreiben." if not q else
            f"Reicht für ca. {max(1, len(q) // max(1, len(d.get('slots') or [5])))} Tage." if len(q) >= 5 else
            "Nur noch wenige Skripte, morgen früh kommen neue.")
    if autor.get("error"):
        if len(q) >= 5:   # genug Skripte da: gelb statt rot, der nächste Lauf versucht es von selbst wieder
            st = "warn"
            info += " Das letzte Abholen hat nicht geklappt, die App versucht es von selbst wieder."
        else:
            info = "Abholen klappt nicht: " + str(autor["error"])[:120]
    nodes.append(_node("skript", "Skripte", "doc", st, f"{len(q)} warten", info, "hauptkanal/plan", "autor",
                       fluss=len(q) - ready, was="Skripte"))

    # 2. Rendern (Vorrat)
    rs = _agent_status(studio)
    st = rs if rs in ("work", "err", "off") else ("ok" if ready else "warn" if q else "off")
    task = studio.get("task")
    info = (task + "." if task else f"{ready} fertig im Vorrat, die App rendert rund um die Uhr vor." if ready else
            "Noch nichts vorgerendert. Zum Sendeplatz wird direkt gerendert (dauert länger)." if q else "Nichts zu rendern.")
    if studio.get("error"):
        info = "Rendern hakt: " + str(studio["error"])[:120]
    nodes.append(_node("render", "Rendern", "film", st, f"{ready} fertig", info, "hauptkanal/plan", "studio",
                       fluss=ready, was="fertige Videos"))

    # 3. Prüfung (letzte geprüfte Uploads)
    checked = [p for p in posted if (p.get("look") or {}).get("pruefung")][-5:]
    bad = [p for p in checked if p["look"]["pruefung"].get("status") == "fehler"]
    hint = [p for p in checked if p["look"]["pruefung"].get("status") == "hinweis"]
    if not checked:
        st, val, info = "off", "–", "Noch kein geprüftes Video."
    elif checked[-1]["look"]["pruefung"].get("status") == "fehler":
        last = checked[-1]
        st, val = "err", "Fehler"
        info = f"„{last.get('title', '')[:40]}“: " + "; ".join(last["look"]["pruefung"].get("issues") or [])[:120]
    elif bad or hint:
        st, val = "warn", f"{len(checked) - len(bad) - len(hint)} von {len(checked)} ok"
        p = (bad or hint)[-1]
        info = f"Zuletzt Hinweis bei „{p.get('title', '')[:40]}“: " + "; ".join(p["look"]["pruefung"].get("issues") or [])[:100]
    else:
        st, val, info = "ok", f"{len(checked)} von {len(checked)} ok", "Bild, Ton und Lautstärke der letzten Videos stimmen."
    nodes.append(_node("pruefung", "Prüfung", "check", st, val, info, "zuschauer/hook", "studio", fluss=len(checked), was="geprüfte Videos"))

    # Test seit 26.12.2026: 3D-Videos vom PC, die auf diesem Kanal alte Shorts ersetzen
    neu = [k for k in d.get("pc") or [] if k.get("id") in ("hauptkanal", "aura")]
    if neu:
        w, g, n = (sum(int(x.get(k) or 0) for x in neu) for k in ("wartet", "geplant", "skripte"))
        nodes.append(_node("neu3d", "3D vom PC", "film", "warn" if w else "ok" if g or n else "off", f"{w} warten auf dich" if w else f"{g} geplant" if g else f"{n} Skript{'e' if n != 1 else ''}",
                           "Ansehen und freigeben, dann lädt die App sie von selbst hoch." if w else "Der Held mit Superkraft (2 am Tag), dazu Größenvergleiche, Technik und Erdkunde in 3D. Jedes neue Video ersetzt einen alten Short.",
                           "durchblick", fluss=min(w + g, 4), was="Videos"))

    # 4. Upload
    today = now.date().isoformat()
    done = sum(1 for p in posted if str(p.get("posted_at") or "")[:10] == today and not p.get("lang"))
    slots = d.get("slots") or []
    ps = _agent_status(pub)
    nxt = _when(pub.get("next_run"), now) if pub.get("next_run") else None
    if not d.get("connected"):
        st, info = "err", "Hauptkanal nicht verbunden. Unter Kanäle verbinden neu anmelden."
    elif ps in ("err", "off", "work"):
        st = ps
        info = {"err": "Upload hakt: " + str(pub.get("error") or "")[:120], "off": "Der Publisher ist ausgeschaltet.",
                "work": (pub.get("task") or "Lädt gerade hoch") + "."}[ps]
    else:
        st, info = "ok", (f"Nächster Upload {nxt} Uhr." if nxt else "Heute ist alles hochgeladen.")
    nodes.append(_node("upload", "Upload", "up", st, f"{done} von {len(slots)} heute", info, "hauptkanal/plan", "publisher",
                       fluss=done, was="Uploads heute"))

    # 5. Kanal
    ch = d.get("channel") or {}
    if d.get("expired"):
        st, info = "err", "Verbindung abgelaufen. Unter Kanäle verbinden neu anmelden."
    elif not d.get("connected"):
        st, info = "err", "Nicht verbunden."
    else:
        st, info = "ok", (ch.get("title") or "60 Sekunden Wissen") + " ist verbunden."
    subs = ch.get("subscribers") if ch.get("subscribers") is not None else ch.get("subs")
    nodes.append(_node("kanal", "Hauptkanal", "yt", st, (f"{subs} Abos" if subs is not None else "verbunden" if st == "ok" else "getrennt"),
                       info, "hauptkanal/videos"))

    # 6. Lernen (Zahlen holen)
    age = _age_h(d.get("stats_updated_at"), now)
    an = _agent_status(analyst)
    if an in ("err", "off"):
        st, info = an, ("Zahlen holen hakt: " + str(analyst.get("error") or "")[:120]) if an == "err" else "Der Analyst ist aus."
    elif age is None:
        st, info = "warn", "Noch keine Aufrufe geholt."
    elif age > 6:
        st, info = "warn", f"Zahlen sind {int(age)} Stunden alt."
    else:
        st, info = ("work" if an == "work" else "ok"), "Aufrufe sind frisch, der Lernmodus nimmt öfter, was läuft."
    nodes.append(_node("lernen", "Lernen", "brain", st, f"{len(posted)} Videos", info, "zuschauer/best", "analyst"))
    return {"id": "haupt", "name": "Hauptkanal", "sub": "60 Sekunden Wissen", "nodes": nodes}


def clipi_lane(d, now):
    c = d.get("clipi") or {}
    cc = d.get("clip_channel") or {}
    clipper = _agent(d, "clipper")
    totals = d.get("clip_totals") or {}
    nodes = []
    inbox = int(totals.get("inbox") or 0)
    nodes.append(_node("eingang", "Eingang", "inbox", "work" if c.get("busy") else "ok" if (inbox or c.get("waiting")) else "off",
                       f"{inbox} Videos", "Videos, die du reingezogen hast." if inbox else "Zieh Videos in den Reiter Clipi.", "clipi"))
    cs = _agent_status(clipper)
    failed = c.get("failed") or []
    st = "err" if failed else cs if cs in ("work", "off", "err") else "ok"
    info = (f"„{failed[0].get('name', '')[:40]}“ hakt: {str(failed[0].get('error') or '')[:100]}" if failed else
            (clipper.get("task") or "Schneidet") + "." if cs == "work" else "Schneidet Clips mit Untertiteln von selbst.")
    nodes.append(_node("schnitt", "Schneiden", "cut", st, f"{c.get('waiting', 0)} fertig", info, "clipi", "clipper"))
    why = c.get("why")
    st = "ok" if not why else "err" if not cc.get("connected") else "warn"
    nxt = _hhmm(c.get("next")) if c.get("next") else None
    info = why or (f"Nächster Clip {nxt} Uhr." if nxt else "Läuft.")
    if not c.get("waiting") and not why and cc.get("connected"):
        st, info = "warn", "Keine fertigen Clips. Zieh neue Videos rein."
    nodes.append(_node("upload", "Upload", "up", st, f"{c.get('today', 0)} von {c.get('per_day', 0)} heute", info, "clipi"))
    st = "err" if cc.get("expired") or not cc.get("connected") else "ok"
    nodes.append(_node("kanal", "Clipi", "yt", st, "verbunden" if st == "ok" else "getrennt",
                       "Clip-Kanal ist verbunden." if st == "ok" else "Clip-Kanal neu verbinden (Kanäle verbinden).", "kanal/kanaele"))
    return {"id": "clipi", "name": "Clipi", "sub": "Clip-Kanal", "nodes": nodes}


def _reicht(n, am_tag):
    tage = n // am_tag
    return f"Reicht noch ca. {tage} Tage." if tage > 1 else "Reicht noch ca. 1 Tag." if tage else "Reicht keinen Tag mehr, der Kanal sendet gerade seltener."


def en_lane(d, now):
    e = d.get("en") or {}
    if not e:
        return None
    nodes = []
    w = int(e.get("waiting") or 0)
    nodes.append(_node("skript", "Skripte", "doc", "ok" if w >= 2 else "warn" if w else "err", f"{w} warten",
                       _reicht(w, len(e.get("hours") or []) or 2) if w else "Keine englischen Skripte mehr.", "en"))
    nodes.append(_node("render", "Rendern", "film", "ok" if e.get("ready") else "off" if not w else "warn",
                       "1 fertig" if e.get("ready") else "0 fertig",
                       ("Fertig: „" + str(e["ready"])[:50] + "“") if e.get("ready") else "Wird vor dem Sendeplatz gerendert.", "en"))
    if e.get("error"):
        st, info = "err", "Upload hakt: " + str(e["error"])[:120]
    elif not e.get("on"):
        st, info = "off", "Der englische Kanal ist ausgeschaltet."
    elif not e.get("connected"):
        st, info = "off", "Noch nicht verbunden, darum wird nichts hochgeladen."
    else:
        st, info = "ok", (f"Nächster Upload {_when(e['next'], now)} Uhr." if e.get("next") else "Läuft.")
    nodes.append(_node("upload", "Upload", "up", st, f"{e.get('total', 0)} online", info, "en"))
    st = "err" if e.get("expired") else "ok" if e.get("connected") else "off"
    if not (e.get("on") and e.get("connected")):   # Kanal aus oder nicht verbunden: Wartendes ist kein Haken
        for n in nodes[:2]:
            if n["status"] == "warn":
                n["status"] = "off"
    nodes.append(_node("kanal", "EN-Kanal", "yt", st, "verbunden" if st == "ok" else "getrennt" if st == "err" else "nicht verbunden",
                       "Englischer Kanal." if st == "ok" else "Unter Kanäle verbinden > Englisch anmelden.", "kanal/kanaele"))
    return {"id": "en", "name": "Englisch", "sub": "In this town …", "nodes": nodes}


def wissen_lane(d, now):
    r = d.get("relax_channel") or {}
    if not r or r.get("umgebaut"):      # der Kanal läuft jetzt als Kindheit ungekürzt (kindheit_lane)
        return None
    name = r.get("name") or "Wissen"
    nodes = []
    open_ = r.get("doku_open")
    open_ = len(r.get("plan") or []) if open_ is None else open_
    nodes.append(_node("skript", "Skripte", "doc", "ok" if open_ >= 3 else "warn" if open_ else "err", f"{open_} warten",
                       _reicht(open_, len(r.get("slots") or []) or 3) if open_ else "Keine neuen Skripte mehr. Die tägliche Aufgabe muss neue schreiben.", "ruhe/plan"))
    phase = r.get("phase") or ""
    nodes.append(_node("render", "Rendern", "film", "work" if phase else "ok", phase or "bereit",
                       (phase + ".") if phase else "Rendert kurz vor dem Sendeplatz.", "ruhe/plan"))
    if r.get("error"):
        st, info = "err", r.get("error_text") or str(r["error"])[:120]
    elif r.get("notice"):
        st, info = "warn", str(r["notice"])[:140]
    elif not r.get("on"):
        st, info = "off", "Der Kanal ist ausgeschaltet."
    elif not r.get("connected"):
        st, info = "off", "Noch nicht verbunden."
    else:
        hrs = ", ".join(str(h) for h in (r.get("slots") or [])[:3])
        st, info = "ok", (f"Lädt um {hrs} Uhr hoch." if hrs else "Läuft.")
    today = now.date().isoformat()
    done = sum(1 for u in r.get("uploads") or [] if str(u.get("posted_at") or u.get("at") or "")[:10] == today)
    nodes.append(_node("upload", "Upload", "up", st, f"{done} heute", info, "ruhe/hoch"))
    st = "err" if r.get("expired") else "ok" if r.get("connected") else "off"
    nodes.append(_node("kanal", name, "yt", st, "verbunden" if st == "ok" else "getrennt" if st == "err" else "nicht verbunden",
                       f"{name} ist verbunden." if st == "ok" else "Unter Kanäle verbinden anmelden.", "ruhe/look"))
    return {"id": "wissen", "name": name, "sub": "Pixel-Videos über den Körper", "nodes": nodes}


def pxen_lane(d, now):
    """Pixel Body: dasselbe Pixel-Video mit englischen Texten auf eigenem Kanal (seit 14.12.2026)."""
    r = d.get("relax_channel") or {}
    px = r.get("pxen")
    if not px or px.get("umgebaut"):      # der Kanal läuft jetzt als Size Ladder (3D-Vergleiche)
        return None
    name = px.get("name") or "Pixel Body"
    conn, exp = bool(px.get("connected")), bool(px.get("expired"))
    st = "err" if exp else "ok" if conn else "off"
    up_info = ("Lädt das englische Video von selbst hoch." if r.get("umgebaut") else "Lädt das englische Video zusammen mit dem deutschen hoch.") if conn else "Wartet, bis der Kanal verbunden ist."
    nodes = [
        _node("texte", "Englische Texte", "doc", "ok" if conn else "off", "aus dem Skript", "Jedes Pixel-Skript hat die Texte auch auf Englisch.", "ruhe/plan"),
        _node("upload", "Upload", "up", st if conn or exp else "off", f"{int(px.get('uploads') or 0)} online", up_info, "ruhe/hoch"),
        _node("kanal", name, "yt", st, "verbunden" if conn else "getrennt" if exp else "nicht verbunden",
              f"{name} ist verbunden." if conn else "Unter Kanäle verbinden anmelden.", "ruhe/look"),
    ]
    return {"id": "pxen", "name": name, "sub": "Pixel-Videos auf Englisch", "nodes": nodes}


def mia_lane(d, now):
    m = d.get("mia") or {}
    if m.get("aus"):   # seit 24.12. ausgeblendet (config mia_on)
        return None
    if not m.get("configured"):
        return {"id": "mia", "name": "Mia", "sub": "Twitch", "nodes": [
            _node("pc", "Mia-PC", "pc", "off", "–", "Noch nicht eingerichtet. Adresse im Reiter Mia eintragen.", "mia")]}
    checks = {c["name"]: c for c in m.get("checks") or []}
    sende = m.get("in_sendezeit")

    def st(c, soft=False):
        if c is None:
            return "off"
        if c.get("ok"):
            return "ok"
        if not sende:
            return "off"
        return "warn" if soft else "err"
    pc = checks.get("Mia-PC erreichbar")
    fig = checks.get("Mia (Figur und Stimme)")
    brain = checks.get("Gehirn (KI)")
    live = checks.get("Live auf Twitch")
    z = m.get("sendezeit") or [16, 22]
    nodes = [
        _node("pc", "Mia-PC", "pc", st(pc), "an" if pc and pc.get("ok") else "aus", (pc or {}).get("info") or "keine Adresse", "mia"),
        _node("figur", "Figur & Stimme", "face", st(fig), "ok" if fig and fig.get("ok") else "–", (fig or {}).get("info") or "wartet auf den PC", "mia"),
        _node("gehirn", "Gehirn (KI)", "brain", st(brain), "ok" if brain and brain.get("ok") else "–", (brain or {}).get("info") or "wartet auf den PC", "mia"),
        _node("show", "Show", "game", "ok" if m.get("spiel") else "off", m.get("spiel") or "–",
              "Spielt gerade gegen den Chat." if m.get("spiel") else f"Sendezeit {z[0]} bis {z[1]} Uhr.", "mia"),
        _node("twitch", "Twitch", "live", st(live, soft=True), (f"{m.get('zuschauer') or 0} schauen" if m.get("live") else "offline"),
              (live or {}).get("info") or "kein Twitch-Name", "mia"),
    ]
    return {"id": "mia", "name": "Mia", "sub": "Twitch", "nodes": nodes}


def ki_lane(d, now):
    """KI-Team (seit 17.12.2026): Schlüssel, vier Agenten und der Chef. Nur Berichte, nichts wird von selbst geändert."""
    k = d.get("ki") or {}
    keys, active, run, last = k.get("keys") or [], k.get("active", 0), k.get("running") or {}, k.get("last")
    if not keys:
        return {"id": "ki", "name": "KI-Team", "sub": "Berichte", "nodes": [
            _node("schluessel", "Schlüssel", "key", "off", "–", "Noch kein Schlüssel. Im Reiter KI-Team eintragen.", "zentrale/ki")]}
    if (k.get("settings") or {}).get("on") is False and not run.get("on"):   # ausgeschaltet: grau, nicht der Fehler vom letzten Lauf
        aus = "Das KI-Team ist ausgeschaltet. Einschalten geht im Reiter KI-Team."
        return {"id": "ki", "name": "KI-Team", "sub": "ausgeschaltet", "nodes": [_node("schluessel", "Schlüssel", "key", "off", f"{len(keys)} da", aus, "zentrale/ki")]
                + [_node(t["id"], t["name"], "brain" if t["id"] == "chef" else "spark", "off", "aus", aus, "zentrale/ki") for t in k.get("team") or []]}
    bad = [x for x in keys if x.get("test") and not x["test"].get("ok")]
    nodes = [_node("schluessel", "Schlüssel", "key", "ok" if active else "err", f"{active} von {len(keys)} ok",
                   "Alle Schlüssel funktionieren." if not bad else f"{bad[0]['label']}: {bad[0]['test'].get('msg', '')}"[:160], "zentrale/ki")]
    res = {r["agent"]: r for r in (last or {}).get("results", [])}
    for t in k.get("team") or []:
        r = res.get(t["id"])
        if run.get("on") and run.get("step") == t["name"]:
            st, val, info = "work", "arbeitet", "Arbeitet gerade."
        elif not active:
            st, val, info = "off", "–", "Kein funktionierender Schlüssel."
        elif r is None:
            st, val, info = "off", "wartet", "Noch kein Bericht."
        elif r["ok"]:
            st, val, info = "ok", _hhmm(last["at"]) + " Uhr", (r["text"] or "")[:160]
        else:
            st, val, info = "warn", "Fehler", (r["text"] or "")[:160]
        nodes.append(_node(t["id"], t["name"], "brain" if t["id"] == "chef" else "spark", st, val, info, "zentrale/ki"))
    offen = len(k.get("offen") or [])
    if active:
        nodes.append(_node("fragen", "Fragen an dich", "spark", "warn" if offen else "ok", f"{offen} offen" if offen else "keine",
                           "Das Team wartet auf dein Ja oder Nein." if offen else "Nichts offen.", "zentrale/ki"))
    return {"id": "ki", "name": "KI-Team", "sub": f"{len(k.get('targets') or [])} Kanäle angesteckt", "nodes": nodes}


def stimmen_lane(d, now):
    """Stimmen (seit 19.12.2026): jede ElevenLabs-Stimme mit Namen am Kanal, Test-Kandidaten markiert. Nur Anzeige."""
    import stimmen
    has_key = bool((d.get("eleven") or {}).get("has_key"))
    weg = (d.get("eleven") or {}).get("fehler") if has_key else ""
    import guthaben
    gut = (d.get("eleven") or {}).get("guthaben") or {}
    da = f"{gut['prozent']} % übrig" if "prozent" in gut else "Schlüssel da"
    nodes = [_node("el", "ElevenLabs", "key", "err" if weg else "warn" if not has_key or guthaben.knapp(gut) else "ok", "geht nicht" if weg else da if has_key else "kein Schlüssel",
                   f"{weg}. Die neuen Kanäle warten so lange." if weg else gut.get("text") or "Der Schlüssel steht in den Einstellungen." if has_key
                   else "Schlüssel unter Kanäle > Erweitert eintragen. Ohne ihn bauen die neuen Kanäle keine Videos.", "kanaele/erweitert")]
    neben = [v for v in stimmen.register() if v["channel"] == "Nebenfiguren"]
    for v in stimmen.register():
        if v in neben:
            continue
        st = "ok" if has_key else "off"
        info = f"{v['role']} auf {v['channel']} ({'Deutsch' if v['lang'] == 'de' else 'Englisch'})."
        if v["test"]:
            info += " Gegenstimme im Wochen-Test."
        nodes.append(_node("v_" + v["id"], v["name"], "mic", st, v["channel"], info, "kanaele/erweitert"))
    if neben:
        nodes.append(_node("v_neben", "Nebenfiguren", "mic", "ok" if has_key else "off", f"{len(neben)} Stimmen", "Sprechen nur Figuren in Szenen: " + ", ".join(v["name"] for v in neben) + ".", "kanaele/erweitert"))
    reg = stimmen.register()
    sub = f"{len(reg)} Stimmen, {sum(1 for v in reg if v['test'])} im Test"
    return {"id": "stimmen", "name": "Stimmen", "sub": sub, "nodes": nodes}


def rechner_lane(d, now):
    """Julius' PC (seit 24.12.2026): was Blender dort gerade rendert (pc_status.py, der PC meldet sich selbst). Prozent und Bild stehen in d["pc_status"],
    hier nur Wörter, die sich selten ändern, damit das Board nicht alle paar Sekunden neu aufgebaut wird."""
    s = d.get("pc_status") or {}
    base = {"id": "rechner", "name": "Dein PC"}
    if not s.get("da"):
        return {**base, "sub": "rendert mit Blender", "nodes": [_node("rendern", "Rendern", "film", "off", "noch nie gemeldet",
                "Der PC meldet sich, sobald dort der Schlüssel eingetragen ist und start.bat läuft (Kanäle > PC-Videos).", "durchblick")]}
    was = s.get("zustand") if s.get("live") else ""
    uhr = dt.datetime.fromtimestamp(s["gesehen"], now.tzinfo)
    zuletzt = f"{uhr:%H:%M} Uhr" if uhr.date() == now.date() else f"{uhr:%d.%m.} um {uhr:%H:%M} Uhr"
    nodes = []
    for nid, name, icon, wort, info in (("rendert", "Rendern", "film", "läuft gerade", "Blender rechnet das Video Bild für Bild aus."),
                                        ("schneidet", "Schneiden", "cut", "läuft gerade", "Bilder und Ton werden zu einem Video."),
                                        ("schickt", "Schicken", "up", "läuft gerade", "Das fertige Video kommt in die Zentrale.")):
        an = was == nid
        nodes.append(_node(nid, name, icon, "work" if an else "warn" if s.get("still") and nid == "rendert" else "ok", wort if an else "–" if was else "Pause",
                           info if an or not s.get("still") else f"Seit {zuletzt} nichts gehört. Der PC muss an sein, dann rendert er von selbst weiter.", "durchblick", fluss=1 if an else 0, was="Video"))
    return {**base, "sub": "rendert gerade" if was else f"zuletzt an: {zuletzt}", "nodes": nodes}


def videos(d, now):
    """{Bahn: {titel, station, text, bild, prozent}}: das Video, das in dieser Bahn gerade unterwegs ist (fährt im Baukasten unter den Stationen mit)."""
    out = {k: dict(v) for k, v in (d.get("pc_videos") or {}).items()}
    q = d.get("queue") or []
    if q:
        fertig = next((x for x in q if x.get("ready")), None)
        x = fertig or q[0]
        baut = not fertig and _agent(d, "studio").get("state") == "arbeitet"
        nxt = _when(_agent(d, "publisher").get("next_run"), now)
        out["haupt"] = {"titel": x.get("title") or "", "station": "upload" if fertig else "render" if baut else "skript",
                        "text": (nxt or "fertig") if fertig else "wird gebaut" if baut else "kommt als Nächstes", "bild": f"api/thumb/{x['slug']}.jpg" if x.get("slug") else ""}
        if baut:
            out["haupt"]["live"] = True
    e = d.get("en") or {}
    if e.get("ready") and e.get("on") and e.get("connected"):
        out["en"] = {"titel": str(e["ready"]), "station": "upload", "text": _when(e.get("next"), now) or "fertig", "bild": f"api/thumb/{e['ready_slug']}.jpg" if e.get("ready_slug") else ""}
    return out


# Kanäle, deren Videos auf Julius' PC in Blender entstehen (22.12.2026): (id, Unterzeile, Agent, was er tut, Stimme)
PC_BAHNEN = {
    "durchblick": ("Durchblick", "Wissen, das man sehen kann", "Claude", "Schreibt neue Videos und prüft jede Zahl mit zwei Quellen.", "Kevin"),
    "kugeln": ("Kugel-Mühle", "Vier Kugel-Mühlen und ein Schnitt-Video am Tag", None, "", None),
    "stadt": ("In this town", "Kleine Geschichten mit einer verrückten Regel", "Claude", "Schreibt jeden Morgen neue Geschichten.", "In This Town Froh"),
    "nische": ("3D-Vergleiche", "Größe, Tempo und Tiefe nebeneinander", "Claude", "Sucht jeden Morgen echte Zahlen mit Quellen und schreibt daraus Vergleiche.", "Marcus"),
    "technik": ("Maschinen von innen", "Was in Waschmaschine, Motor und Co. passiert", "Claude", "Baut Maschinen aus Einzelteilen und prüft jede Zahl mit zwei Quellen.", "Marcus"),
    "schief": ("Schiefstadt", "In dieser Stadt, im Look alter Konsolenspiele", "Claude", "Schreibt jeden Morgen neue Geschichten.", "Julian"),
    "reich": ("Klotz und Kohle", "Lange Videos: wie bekannte Marken reich wurden", "Claude", "Schreibt jede Woche eine wahre Geschichte und prüft sie mit zwei Quellen.", "Finn"),
    "rich": ("Blocky Billions", "Dieselben langen Videos auf Englisch", "Claude", "Schreibt alle zwei Wochen die englische Fassung.", "Marcus"),
    "kindheit": ("Kindheit ungekürzt", "Lange Videos: das echte Buch hinter deiner Kinderserie", "Claude", "Liest das alte Buch nach und schreibt alle zwei Wochen eine Geschichte.", "Enniah"),
}
# Alter Kanal, der für diesen umgebaut wird (Text beim Verbinden)
PC_UMBAU = {"kugeln": "How Is It Built?", "schief": "Wie wird das gebaut?", "reich": "Natur-Pixel", "rich": "Nature Pixel", "kindheit": "Pixelkörper", "nische": "Pixel Body"}
TAGE = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")


def pc_lane(kid, d, now):
    """Bahn eines PC-Kanals: Agent, Blender, Videos in der Zentrale, Upload, Kanal. Was der PC gerade rendert, steht in d["pc_status"] (pc_status.py).
    Kanäle mit „server“ baut die App selbst (serverbau.py)."""
    name, sub, agent, tut, stimme = PC_BAHNEN[kid]
    x = (d.get("xk") or {}).get(kid) or {}
    pc = next((k for k in d.get("pc") or [] if k.get("id") == kid), {})
    ersatz = bool(pc.get("ersatz"))
    conn, exp = bool(x.get("connected")) or ersatz, bool(x.get("expired"))
    ch = x.get("channel") or ((d.get("en") or {}).get("channel") if ersatz else None) or {}
    wartet, geplant, fehler, oben = (int(pc.get(k) or 0) for k in ("wartet", "geplant", "fehler", "hochgeladen"))
    da = wartet + geplant + oben
    s = d.get("pc_status") or {}
    rendert = bool(s.get("live")) and s.get("kanal") == kid and s.get("zustand") != "schickt"      # der PC sitzt gerade an einem Video für diesen Kanal
    baut = ((d.get("pc_videos") or {}).get(kid) or {}).get("station") == "bauen"
    n = pc.get("skripte")                                            # so viele Skripte warten auf den PC (None: dieser Kanal hat keine aus dem Repo)
    dran = not pc.get("server") and bool(s.get("da")) and not s.get("still") and (n is None or n > 0)   # der PC lebt und hat hier Arbeit
    nodes = []
    if agent and n is not None:
        nodes.append(_node("agent", agent, "brain", "ok" if n else "warn" if conn and not pc.get("pause") else "off", f"{n} Skript{'e' if n != 1 else ''} bereit" if n else "keine Skripte",
                           tut + (" Der PC holt sie sich von selbst." if n else " Gerade sind alle verbraucht, morgen früh kommen neue."), "durchblick", fluss=min(n, 4), was="Skripte"))
    elif agent:
        nodes.append(_node("agent", agent, "brain", "ok" if da else "off", "alle 2 Wo." if pc.get("woche") is not None else "jede Woche" if pc.get("lang") else "täglich" if pc.get("server") else "dein PC",
                           tut + ("" if pc.get("server") else " Die Zentrale sieht nur die fertigen Videos."), "durchblick"))
    if pc.get("server") and (d.get("eleven") or {}).get("fehler"):
        nodes.append(_node("bauen", "Bauen", "film", "warn", "wartet auf die Stimme",
                           f"{d['eleven']['fehler']}. Die App versucht es jede Stunde wieder, die Ersatz-Stimme spricht hier nie.", "kanal/erweitert"))
    elif pc.get("server"):
        nodes.append(_node("bauen", "Bauen", "film", "work" if baut else "ok" if da else "off", "baut gerade" if baut else "Server",
                           "Baut die Videos selbst, der PC muss dafür nicht an sein." if da else "Das erste Video kommt ein paar Minuten nach dem Start.", "durchblick"))
    else:
        nodes.append(_node("blender", "Blender", "film", "work" if rendert else "ok" if da or dran else "off", "rendert" if rendert else "wartet auf den PC" if dran and not wartet + geplant else "dein PC",
                           f"Rendert gerade „{s.get('titel') or 'ein neues Video'}“." if rendert else
                           "Der PC baut immer nur ein Video auf einmal. " + (f"Gerade ist {s['kanalname']} dran, danach kommt dieser Kanal." if s.get("live") and s.get("kanalname") else "Dieser Kanal kommt beim nächsten Lauf dran.") if dran and not wartet + geplant else "Rendert die Videos und schickt sie her. Der PC muss dafür an sein." if da else "Noch kein Video angekommen. Der PC muss an sein und die Aufgabe dort laufen.", "durchblick"))
    if stimme == "Kevin" or pc.get("lang"):
        key = bool((d.get("eleven") or {}).get("has_key"))
        nodes.append(_node("stimme", stimme, "mic", "ok" if key else "off", "Stimme",
                           ("Etwa 9.000 Credits je Video." if pc.get("lang") else "Etwa 230 Credits je Video.") if key else "Noch kein ElevenLabs-Schlüssel eingetragen.", "kanal/erweitert"))
    if pc.get("freigabe"):
        nodes.append(_node("freigabe", "Freigabe", "check", "warn" if wartet else "ok", f"{wartet} warten" if wartet else "nichts offen",
                           "Ansehen und freigeben, dann lädt die App sie von selbst hoch." if wartet else "Nichts wartet auf dich.", "durchblick", fluss=min(wartet, 4), was="Videos"))
    if pc.get("pause"):
        up = ("off", "pausiert", "Du hast diesen Kanal angehalten.")
    elif fehler:
        up = ("err", f"{fehler} Fehler", "Ein Upload hat dreimal nicht geklappt. Der Grund steht im Reiter PC-Videos.")
    elif wartet and not pc.get("freigabe"):
        up = ("warn", f"{wartet} prüfen", "Die Prüfung hat etwas gefunden. Bitte ansehen und freigeben oder ablehnen.")
    else:
        up = ("ok" if conn and (da or dran) else "off", f"{geplant} geplant" if geplant or not dran else "wartet auf Videos", "Läuft von selbst zu den Sendezeiten" + (": " + ("jeder zweite " if pc.get("woche") is not None else "") + "".join(TAGE[t] + ", " for t in pc.get("tage") or []) + ", ".join(str(h) for h in pc["slots"]) + " Uhr." if pc.get("slots") else "."))
    nodes.append(_node("upload", "Upload", "up", up[0], up[1], up[2], "durchblick", fluss=min(geplant, 4), was="Videos"))
    u, g = pc.get("urteil") or {}, pc.get("gewinner") or []
    if oben:
        nodes.append(_node("lernen", "Lernen", "brain", {"laeuft": "ok", "laeuft_nicht": "warn"}.get(u.get("stand"), "ok"),
                           f"{len(g)} Gewinner" if g else "läuft nicht" if u.get("stand") == "laeuft_nicht" else f"{u.get('n', 0)} von {u.get('bis', 20)}",
                           (f"„{g[0]['titel']}“ hat über 10.000 Aufrufe, jetzt kommen Varianten davon. " if g else "") + u.get("text", ""), "durchblick"))
    nodes.append(_node("kanal", ch.get("title") or name, "yt", "err" if exp else "ok" if conn else "off",
                       "Ersatz-Kanal" if ersatz else "verbunden" if conn else "getrennt" if exp else "nicht verbunden",
                       (f"Läuft auf {ch.get('title') or 'Tiny Town Tales'}, bis du einen eigenen Kanal verbindest." if ersatz else f"{name} ist verbunden.") if conn
                       else f"Im Baukasten auf Kanal hinzufügen tippen und bei Google deinen Kanal „{PC_UMBAU[kid]}“ auswählen, er wird umgebaut." if kid in PC_UMBAU
                       else "YouTube-Kanal anlegen, dann im Baukasten auf Kanal hinzufügen tippen.", "kanal/kanaele"))
    return {"id": kid, "name": name, "sub": sub, "nodes": nodes}


def durchblick_lane(d, now):
    return pc_lane("durchblick", d, now)


def kugeln_lane(d, now):
    return pc_lane("kugeln", d, now)


def stadt_lane(d, now):
    return pc_lane("stadt", d, now)


def nische_lane(d, now):
    return pc_lane("nische", d, now)


def technik_lane(d, now):
    return pc_lane("technik", d, now)


def schief_lane(d, now):
    return pc_lane("schief", d, now)


def reich_lane(d, now):
    return pc_lane("reich", d, now)


def rich_lane(d, now):
    return pc_lane("rich", d, now)


def kindheit_lane(d, now):
    return pc_lane("kindheit", d, now)


def plan_lane(d, now):
    """Geplante Kanäle ohne eigene Bahn, mit Stimme und Thema. Nur Anzeige, fehlt ganz, wenn keiner geplant ist (seit 22.12.2026)."""
    nodes = []
    xk = d.get("xk") or {}
    for pid, name, paar, stimme, themen in PLAN_CHANNELS:
        if pid in LANE_KANAELE:
            continue
        x = xk.get(pid) or {}
        if x.get("connected") and x.get("expired"):
            nodes.append(_node(pid, name, "yt", "warn", "neu verbinden", f"{paar}: Der Zugang ist abgelaufen. Im Baukasten auf Kanal hinzufügen tippen.", "kanal/kanaele"))
        elif x.get("connected"):
            nodes.append(_node(pid, name, "yt", "ok", "verbunden", f"{paar}: {themen}. Stimme {stimme}. Videos kommen, sobald die Skripte laufen.", "kanal/kanaele"))
        else:
            nodes.append(_node(pid, name, "yt", "off", "noch nicht verbunden",
                               f"{paar}: {themen}. Stimme {stimme}. Kanal in YouTube anlegen, dann im Baukasten auf Kanal hinzufügen tippen.", "kanal/kanaele"))
    return {"id": "plan", "name": "Neue Kanäle", "sub": "Geplant, noch nicht verbunden", "nodes": nodes} if nodes else None


def alt_lane(d, now):
    """Beendete Kanäle (23.12.2026, Julius: „die alten einfach drin lassen, da wird nichts gepostet“). Nur Anzeige, zählt nirgends mit."""
    return {"id": "alt", "name": "Alte Kanäle", "sub": "Beendet, hier wird nichts gepostet",
            "nodes": [_node(a["id"], a["name"], "yt", "off", "beendet", f"{a['grund']} {a['bleibt']}", "zentrale/heute") for a in alte_kanaele(d)]}


def mehr_lane(d, now):
    """Weitere Teile der Zentrale als Module (Baukasten, 18.12.2026): Thumbnails, Kommentare, Community, Geld. Nur lesen, was das Dashboard hat."""
    th, cm, co, mo = d.get("thumbs") or {}, d.get("comments") or {}, d.get("community") or {}, d.get("money") or {}
    nodes = []
    ts = th.get("status") or {}
    miss = int(th.get("missing") or 0)
    if ts and ts.get("ok") is False:
        st, info = "err", "YouTube nimmt die Vorschaubilder gerade nicht an: " + str(ts.get("reason") or "")[:100]
    elif miss:
        st, info = "warn", f"{miss} Videos ohne eigenes Vorschaubild, die App holt das nach."
    else:
        st, info = "ok", "Jedes Video hat sein eigenes Vorschaubild."
    nodes.append(_node("thumbs", "Thumbnails", "doc", st, f"{miss} fehlen" if miss else "alle da", info, "zuschauer/best", fluss=2 if st == "ok" else 0, was="Vorschaubilder"))
    acc = cm.get("access")
    if not cm:
        st, val, info = "off", "–", "Noch keine Daten."
    elif acc and acc != "ok":
        st, val, info = "warn", "wartet", "Die Kommentar-Antworten brauchen noch einen Zugang (Zuschauer-Daten neu verbinden)."
    else:
        n = int(cm.get("today") or 0)
        st, val, info = "ok", f"{n} heute", "Die App antwortet selbst auf Kommentare."
    nodes.append(_node("kommentare", "Kommentare", "inbox", st, val, info, "zuschauer/best", fluss=1 if st == "ok" else 0, was="Antworten"))
    posts = co.get("posts") or []
    open_n = sum(1 for p in posts if not p.get("done"))
    nodes.append(_node("community", "Community", "game", "off" if not co else "warn" if open_n else "ok", f"{open_n} offen" if co else "–",
                       f"{open_n} Beiträge warten darauf, dass du sie postest." if open_n else "Alles gepostet." if co else "Noch keine Daten.",
                       "hauptkanal/community", fluss=min(open_n, 4), was="Beiträge"))
    pay = mo.get("payouts") or []
    nodes.append(_node("geld", "Geld", "up", "ok" if pay else "off", f"{len(pay)} Zahlungen" if pay else "–",
                       "Eingetragene Auszahlungen und Schätzungen." if pay else "Noch nichts eingetragen.", "geld", fluss=min(len(pay), 3), was="Zahlungen"))
    return {"id": "mehr", "name": "Mehr in der Zentrale", "sub": "Vorschaubilder, Kommentare, Community, Geld", "nodes": nodes}


def video_track(d, now, n_next=5, n_done=3):
    """Jedes Video auf seinem Weg: die nächsten Skripte und die letzten Uploads mit Schritt-Punkten."""
    rows = []
    posted = [p for p in d.get("posted") or [] if p.get("kind") != "clip" and p.get("channel") != "clips" and not p.get("lang")]
    for p in posted[-n_done:][::-1]:
        pr = ((p.get("look") or {}).get("pruefung") or {}).get("status")
        rows.append({"title": p.get("title"), "steps": ["ok", "ok", {"ok": "ok", "hinweis": "warn", "fehler": "err"}.get(pr, "ok"), "ok"],
                     "where": "Online seit " + (_hhmm(p.get("posted_at")) or "") + " Uhr" if str(p.get("posted_at") or "")[:10] == now.date().isoformat()
                     else "Online", "done": True, "video_id": p.get("video_id")})
    studio = _agent(d, "studio")
    for i, x in enumerate((d.get("queue") or [])[:n_next]):
        rendering = i == 0 and studio.get("state") == "arbeitet" and not x.get("ready")
        steps = ["ok", "ok" if x.get("ready") else "work" if rendering else "wait", "ok" if x.get("ready") else "wait", "wait"]
        rows.append({"title": x.get("title"), "steps": steps, "done": False,
                     "where": "Fertig, wartet auf den Sendeplatz" if x.get("ready") else "Wird gerade gerendert" if rendering else "Skript wartet"})
    return rows


def build(d, now=None):
    now = now or dt.datetime.now()
    lanes = []
    for fn in (main_lane, clipi_lane, wissen_lane, pxen_lane, en_lane, mia_lane, rechner_lane, ki_lane, stimmen_lane, durchblick_lane, kugeln_lane, stadt_lane, nische_lane, technik_lane, schief_lane, reich_lane, rich_lane, kindheit_lane, plan_lane, mehr_lane, alt_lane):
        try:
            lane = fn(d, now)
        except Exception as e:  # noqa: BLE001  Eine kaputte Bahn darf die Übersicht nicht leer machen
            lane = {"id": fn.__name__, "name": fn.__name__.replace("_lane", "").capitalize(), "sub": "",
                    "nodes": [_node("x", "Übersicht", "x", "warn", "?", f"Konnte nicht gelesen werden: {e}", "zentrale/heute")]}
        if lane:
            lane["status"] = min((n["status"] for n in lane["nodes"]), key=lambda s: ORDER.get(s, 9)) if lane["nodes"] else "off"
            lanes.append(lane)
    haken = [{"lane": l["name"], "station": n["name"], "status": n["status"], "info": n["info"], "link": n["link"]}
             for l in lanes for n in l["nodes"] if n["status"] in ("err", "warn")]
    haken.sort(key=lambda h: ORDER[h["status"]])
    try:
        track = video_track(d, now)
    except Exception:  # noqa: BLE001
        track = []
    try:
        kanaele = channels(d, lanes)
    except Exception:  # noqa: BLE001
        kanaele = []
    try:
        unterwegs = videos(d, now)
    except Exception:  # noqa: BLE001
        unterwegs = {}
    return {"lanes": lanes, "videos": unterwegs, "haken": haken, "track": track, "kanaele": kanaele, "alte": alte_kanaele(d),
            "ok": sum(1 for l in lanes for n in l["nodes"] if n["status"] in ("ok", "work")),
            "total": sum(len(l["nodes"]) for l in lanes if l["id"] != "alt"), "at": now.isoformat(timespec="seconds")}


# --- Kanal-Liste für Startseite und Seitenleiste (seit 17.12.2026, Julius' Plan „Zentrale überarbeiten“) -------
# Jeder Kanal ein Eintrag, egal wie viele es werden: Name, Bild, Ampel, Zahlen, Ziel in der Zentrale.
# Kanäle, die Julius selbst bei YouTube anlegt und hier per Gerätecode verbindet (config["xk"]).
# 22.12.2026 Julius: Natur-Pixel, Nature Pixel, Wie wird das gebaut? und How Is It Built? sind raus („aufhören zu posten“).
PLAN_CHANNELS = [
    # (id, Name, Art, Stimme, Themen)
    ("durchblick", "Durchblick", "Zack-D-Stil Deutsch", "Kevin", "Körper, Natur und Technik durchsichtig, Blender-Videos"),
    ("kugeln", "Kugel-Mühle", "Ohne Sprache", "keine", "Kugeln werden gequetscht und verdoppeln sich, bis alles platzt"),
    ("stadt", "In this town", "Englisch", "In This Town Froh", "Kleine Geschichten mit einer verrückten Regel, Blender-Videos"),
    ("nische", "3D-Vergleiche", "Englisch", "Marcus", "Größe, Tempo und Tiefe nebeneinander, Blender-Videos"),
    ("technik", "Maschinen von innen", "Englisch", "Marcus", "Aufgeschnittene Maschinen, die jeder kennt, Blender-Videos"),
    ("schief", "Schiefstadt", "Deutsch", "Julian", "In dieser Stadt: Geschichten mit einer verrückten Regel im Look alter Konsolenspiele"),
    ("reich", "Klotz und Kohle", "Deutsch, lange Videos", "Finn", "Wie bekannte Marken reich wurden, 8 bis 10 Minuten im Look alter Konsolenspiele"),
    ("rich", "Blocky Billions", "Englisch, lange Videos", "Marcus", "Dieselben Geschichten auf Englisch"),
    ("kindheit", "Kindheit ungekürzt", "Deutsch, lange Videos", "Enniah", "Das echte Buch hinter deiner Kinderserie, 8 bis 10 Minuten im Look alter Konsolenspiele"),
]

# Plan-Kanäle mit eigener Bahn (stehen in CHANNELS, nicht in der grauen Bahn „Neue Kanäle“). Verbinden läuft weiter über PLAN_CHANNELS / xk.
LANE_KANAELE = ("durchblick", "kugeln", "stadt", "nische", "technik", "schief", "reich", "rich", "kindheit")


# Beendete Kanäle zum Nachsehen: (id, Name, Thema, seit wann, Grund, was davon geblieben ist). Stehen absichtlich weder in PLAN_CHANNELS
# noch in CHANNELS: man kann sie nicht verbinden, nichts lädt dort hoch, sie zählen nicht mit und melden keine Fehler.
_PIXEL_AUS = "Hat nicht funktioniert: Die Pixel-Videos bekamen fast keine Aufrufe."
ALTE_KANAELE = [
    ("natur", "Natur-Pixel", "Pflanzen, Vulkane, Natur", "22.12.2026", _PIXEL_AUS, "Geht weiter als Klotz und Kohle (lange Videos)."),
    ("nature", "Nature Pixel", "Pflanzen, Vulkane, Natur auf Englisch", "22.12.2026", _PIXEL_AUS, "Geht weiter als Blocky Billions (lange Videos auf Englisch)."),
    ("gebaut", "Wie wird das gebaut?", "Brücken, Tunnel, Autos von innen", "22.12.2026", _PIXEL_AUS, "Geht weiter als Schiefstadt."),
    ("built", "How Is It Built?", "Brücken, Tunnel, Autos von innen auf Englisch", "22.12.2026", _PIXEL_AUS, "Geht weiter als Kugel-Kanal Marble Mill."),
]


# Erst beendet, wenn die Zentrale ihn wirklich umgebaut hat (durchblick_inbox.umwandeln)
ALT_PIXELKOERPER = ("wissen", "Pixelkörper", "Körper-Videos im Pixel-Look", "24.12.2026", _PIXEL_AUS, "Geht weiter als Kindheit ungekürzt (lange Videos). Die alten Videos kommen nach und nach auf privat, gelöscht wird nichts.")

ALT_PIXELBODY = ("pxen", "Pixel Body", "Körper-Videos im Pixel-Look auf Englisch", "24.12.2026", _PIXEL_AUS, "Geht weiter als Size Ladder (3D-Vergleiche vom PC). Die alten Videos kommen nach und nach auf privat, gelöscht wird nichts.")


def alte_kanaele(d):
    """Beendete Kanäle mit Grund und den letzten bekannten Zahlen (nur wenn der Kanal einmal verbunden war)."""
    out, r = [], d.get("relax_channel") or {}
    for kid, name, thema, seit, grund, bleibt in ALTE_KANAELE + ([ALT_PIXELKOERPER] if r.get("umgebaut") else []) + ([ALT_PIXELBODY] if (r.get("pxen") or {}).get("umgebaut") else []):
        ch = ((d.get("xk") or {}).get(kid) or {}).get("channel") or {}
        out.append({"id": kid, "name": name, "sub": thema, "seit": seit, "grund": grund, "bleibt": bleibt, "avatar": ch.get("thumbnail") or "",
                    "views": _num(ch.get("views")), "subs": _num(ch.get("subscribers")), "videos": _num(ch.get("videos"))})
    return out


def _xk(kid):
    return lambda d: (((d.get("xk") or {}).get(kid) or {}).get("connected"), ((d.get("xk") or {}).get(kid) or {}).get("expired"),
                      ((d.get("xk") or {}).get(kid) or {}).get("channel"))


# Neuer Kanal: eine *_lane-Funktion oben und eine Zeile in CHANNELS.
CHANNELS = [
    # (Bahn-id, Reiter, Kanaldaten im Dashboard, Ersatzname)
    ("rechner", "durchblick", lambda d: (bool((d.get("pc_status") or {}).get("da")), False, None), "Dein PC"),
    ("haupt", "hauptkanal", lambda d: (bool(d.get("connected")), bool(d.get("expired")), d.get("channel")), "Hauptkanal"),
    ("clipi", "clipi", lambda d: ((d.get("clip_channel") or {}).get("connected"), (d.get("clip_channel") or {}).get("expired"),
                                  (d.get("clip_channel") or {}).get("channel")), "Clipi"),
    ("wissen", "ruhe", lambda d: ((d.get("relax_channel") or {}).get("connected"), (d.get("relax_channel") or {}).get("expired"),
                                  (d.get("relax_channel") or {}).get("channel")), "Pixelkörper"),
    ("pxen", "ruhe/look", lambda d: (((d.get("relax_channel") or {}).get("pxen") or {}).get("connected"),
                                     ((d.get("relax_channel") or {}).get("pxen") or {}).get("expired"),
                                     ((d.get("relax_channel") or {}).get("pxen") or {}).get("channel")), "Pixel Body"),
    ("en", "en", lambda d: ((d.get("en") or {}).get("connected"), (d.get("en") or {}).get("expired"), (d.get("en") or {}).get("channel")), "Englisch"),
    ("durchblick", "durchblick", _xk("durchblick"), "Durchblick"),
    ("kugeln", "durchblick", _xk("kugeln"), "Kugel-Mühle"),
    ("stadt", "durchblick", _xk("stadt"), "In this town"),
    ("nische", "durchblick", _xk("nische"), "3D-Vergleiche"),
    ("technik", "durchblick", _xk("technik"), "Maschinen von innen"),
    ("schief", "durchblick", _xk("schief"), "Schiefstadt"),
    ("reich", "durchblick", _xk("reich"), "Klotz und Kohle"),
    ("rich", "durchblick", _xk("rich"), "Blocky Billions"),
    ("kindheit", "durchblick", _xk("kindheit"), "Kindheit ungekürzt"),
    ("mia", "mia", lambda d: (bool((d.get("mia") or {}).get("configured")), False, None), "Mia"),
    ("ki", "zentrale/ki", lambda d: (bool((d.get("ki") or {}).get("keys")), False, None), "KI-Team"),
    ("stimmen", "kanal/erweitert", lambda d: (bool((d.get("eleven") or {}).get("has_key")), False, None), "Stimmen"),
]


def _num(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


PROFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "pc-kanaele")


def profil_pfad(kid):
    """Eigenes Profilbild eines PC-Kanals oder None. Nur bekannte Kanäle, nie ein Pfad von außen."""
    import durchblick_inbox
    pfad = os.path.join(PROFILE, kid, "profil.png") if kid in durchblick_inbox.KANAELE else ""
    return pfad if pfad and os.path.exists(pfad) else None


def _alter_name(kid, conn, ch):
    """Heißt der umgebaute Kanal auf YouTube noch anders als geplant? Dann der alte Name (Name und Bild tauscht nur Julius)."""
    import durchblick_inbox
    soll = (durchblick_inbox.KANAELE.get(kid) or {}).get("auftritt") or ""
    ist = (ch.get("title") or "").strip()
    return ist if conn and soll and ist and ist.lower() != soll.lower() else ""


def channels(d, lanes):
    """Alle Kanäle mit Ampel (schlechteste Station), Aufrufen und Abos. Hauptkanal-Aufrufe wie überall in der Zentrale
    (Summe der eigenen Shorts, letzter Verlaufspunkt), sonst die Aufrufe des YouTube-Kanals."""
    by = {l["id"]: l for l in lanes}
    hist = d.get("history") or []
    last = hist[-1] if hist else {}
    out = []
    for lid, tab, get, fallback in CHANNELS:
        lane = by.get(lid)
        if lane is None:
            continue
        conn, exp, ch = get(d)
        ch = ch or {}
        views, subs = _num(ch.get("views")), _num(ch.get("subscribers"))
        if lid == "haupt" and last.get("views") is not None:
            views = _num(last.get("views"))
        if lid == "mia":
            m = d.get("mia") or {}
            subs = _num(m.get("follower"))
        worst = next((n for n in sorted(lane["nodes"], key=lambda n: ORDER.get(n["status"], 9))), None)
        ueber = next((((d.get("en") or {}).get("channel") or {}).get("title") or "Tiny Town Tales" for k in d.get("pc") or [] if k.get("id") == lid and k.get("ersatz")), "") if not conn else ""
        out.append({"id": lid, "ueber": ueber, "name": (ch.get("title") or lane.get("name") or fallback), "short": lane.get("name") or fallback,
                    "sub": lane.get("sub") or "", "tab": tab, "avatar": f"api/pc/profil?id={lid}" if profil_pfad(lid) else ch.get("thumbnail") or "", "handle": ch.get("handle") or "",
                    "connected": bool(conn), "expired": bool(exp), "views": views, "subs": subs,
                    "youtube": lid not in ("mia", "ki", "stimmen", "rechner"), "ki_ziel": lid in (d.get("ki") or {}).get("targets", []), "status": lane.get("status") or "off",
                    "info": (worst or {}).get("info") if worst and worst["status"] in ("err", "warn") else "",
                    "videos": _num(ch.get("videos")), "yt_alt": _alter_name(lid, conn, ch)})
    xk = d.get("xk") or {}
    for pid, name, paar, stimme, themen in PLAN_CHANNELS:
        if pid in LANE_KANAELE:
            continue
        x = xk.get(pid) or {}
        conn, ch = bool(x.get("connected")), x.get("channel") or {}
        out.append({"id": pid, "name": ch.get("title") or name, "short": name, "sub": themen, "tab": "kanal/kanaele",
                    "avatar": ch.get("thumbnail") or "", "handle": ch.get("handle") or "",
                    "connected": conn, "expired": bool(x.get("expired")), "views": _num(ch.get("views")), "subs": _num(ch.get("subscribers")),
                    "youtube": True, "ki_ziel": False, "status": ("warn" if x.get("expired") else "ok") if conn else "off", "info": "",
                    "videos": _num(ch.get("videos")), **({} if conn else {"geplant": True})})
    return out
