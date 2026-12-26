"""Bereich „Kunden“ in der Zentrale im echten Browser: klar getrennt von den eigenen Kanälen, jeder Schritt von Anlegen bis Freigabe.
Braucht Chromium (CHROME_PATH), kein Netz. SCHAU=<Ordner> speichert Bilder von jeder Ansicht."""
import json, os, subprocess, sys, tempfile, threading
os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["SCRIPTS_REPO"] = "jemand/videos"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import briefkasten, kunden, kundenschnitt, server, social, store  # noqa: E401
from http.server import ThreadingHTTPServer
from playwright.sync_api import expect, sync_playwright

store.init()
store.save_config(ntfy_on=False, analytics_client_id="cid", analytics_client_secret="geheim-client")
srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASIS = f"http://127.0.0.1:{srv.server_address[1]}/"
SCHAU = os.environ.get("SCHAU")
briefkasten.wecken = lambda: None

tmp = tempfile.mkdtemp()
film, bild = os.path.join(tmp, "film.mp4"), os.path.join(tmp, "bild.jpg")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=540x960:d=2:r=30", "-pix_fmt", "yuv420p", film], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-frames:v", "1", bild], check=True)
CHECK = [{"name": "Startet sofort", "ok": True, "text": "Kein Hallo, kein Intro."}, {"name": "Offene Frage", "ok": True, "text": "Macht neugierig."},
         {"name": "Alle 2 bis 3 s neues Bild", "ok": True, "text": "Längstes Bild: 2,6 Sekunden."}, {"name": "Sauberes Ende", "ok": False, "text": "Der letzte Satz bricht ab."}]


def schnitt(quelle, ordner, k, v, melde):
    out = []
    for i in (1, 2):
        name = f"{v['id']}-{i}"
        for endung, daten in ((".mp4", film), (".jpg", bild), (".roh.mp4", film)):
            open(os.path.join(ordner, name + endung), "wb").write(open(daten, "rb").read())
        open(os.path.join(ordner, name + ".json"), "w").write("{}")
        out.append({"datei": name + ".mp4", "bild": name + ".jpg", "plan": name + ".json", "roh": name + ".roh.mp4", "haken": "Warum ist das Brot noch warm?",
                    "worte": "Warum ist das Brot noch warm? Weil wir um fünf Uhr anfangen.", "sekunden": 31, "titel": f"Warum ist das Brot noch warm? {i}", "check": CHECK, "von": i * 40, "bis": i * 40 + 31})
    return out


gebaut = []
kundenschnitt.schneiden = schnitt
kundenschnitt.neu_bauen = lambda ordner, c, k: gebaut.append((c["haken"], c["worte"])) or {"sekunden": 29}
FEHLER = []


def seite(b, breite, hoehe):
    s = b.new_context(viewport={"width": breite, "height": hoehe}, locale="de-DE", timezone_id="Europe/Berlin").new_page()
    s.on("console", lambda m: FEHLER.append(m.text) if m.type == "error" else None)
    s.on("pageerror", lambda e: FEHLER.append(str(e)))
    return s


def schau(s, name):
    assert s.evaluate("document.documentElement.scrollWidth <= innerWidth"), name + ": Seite lässt sich seitlich schieben"
    if SCHAU:
        s.wait_for_timeout(700)
        s.screenshot(path=os.path.join(SCHAU, name + ".png"), full_page=True)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH"))
    s = seite(b, 1366, 860)
    s.goto(BASIS)

    # 1. Klar getrennt: der Schalter tauscht die ganze Navigation aus
    eigen, kw = s.locator(".side .nav:not(.nav-k)"), s.locator(".side .nav-k")
    expect(eigen).to_be_visible()
    expect(kw).to_be_hidden()
    s.goto(BASIS + "#clipi")
    s.locator(".side .welt a", has_text="Kunden").click()
    expect(s.locator("#v-kunden h1")).to_have_text("Kunden")
    expect(kw).to_be_visible()
    expect(eigen).to_be_hidden()
    expect(s.locator("#v-clipi")).to_be_hidden()
    expect(s.locator("#errBar")).to_be_hidden()
    s.locator(".side .welt a", has_text="Meine Kanäle").click()
    expect(s.locator("#v-clipi")).to_be_visible()          # zurück genau dahin, wo man war
    expect(kw).to_be_hidden()
    s.goto(BASIS + "#kunden")
    expect(s.locator("#kwBody")).to_contain_text("Google Drive verbinden")
    schau(s, "pc-leer")
    print("getrennt ok")

    # 2. Google Drive: der Knopf führt zur Google-Anmeldung
    ziele = []
    s.route("https://accounts.google.com/**", lambda r: ziele.append(r.request.url) or r.fulfill(body="google"))
    s.get_by_role("button", name="Google Drive verbinden").first.click()
    s.wait_for_url("https://accounts.google.com/**")
    assert "drive.file" in ziele[0] and "cid" in ziele[0]
    for wert, text in (("ok", "Google Drive ist verbunden"), ("haken", "Häkchen"), ("abgebrochen", "abgebrochen")):
        s.goto(BASIS + f"?drive={wert}#kunden")
        expect(s.locator(".toast").first).to_contain_text(text)
        assert "drive=" not in s.url
    store.save_config(drive_token="t", drive_stand={"konto": "test@example.com", "geprueft": store.now().isoformat()})

    # 3. Kunde anlegen, Link verschicken
    s.goto(BASIS + "?a=1#kunden")
    s.get_by_role("button", name="Kunde hinzufügen").first.click()
    dlg = s.locator("#kwDlg")
    dlg.get_by_label("Name").fill("Bäckerei <b>Krümel</b>")
    dlg.get_by_label("Satz am Ende").fill("Jetzt vorbestellen")
    dlg.get_by_role("button", name="Anlegen").click()
    expect(s.locator("#v-kunden h1")).to_have_text("Bäckerei <b>Krümel</b>")   # Text bleibt Text
    kid = kunden.laden()["kunden"][0]["id"]
    assert s.url.endswith(f"#kunden/{kid}/videos"), s.url
    link = kunden.uebersicht(seite=briefkasten.SEITE)["kunden"][0]["link"]
    expect(s.locator(".kw-link code")).to_have_text(link)
    from urllib.parse import unquote
    wa = s.get_by_role("link", name="Per WhatsApp schicken").get_attribute("href")
    assert wa.startswith("https://wa.me/?text=") and link in unquote(wa)
    s.get_by_role("button", name="QR-Code zeigen").click()
    expect(dlg.locator("img")).to_have_js_property("complete", True)
    assert dlg.locator("img").evaluate("i => i.naturalWidth") > 50
    dlg.get_by_role("button", name="Schließen").click()
    schau(s, "pc-videos-leer")
    print("anlegen ok")

    # 4. Selbst hochladen mit Fortschritt; falsche Dateien geben einen klaren Satz
    s.locator(".kw-drop input").set_input_files([{"name": "notiz.txt", "mimeType": "text/plain", "buffer": b"hallo"}])
    expect(s.locator(".kw-hoch")).to_contain_text("Bitte ein Video hochladen")
    s.locator(".kw-hoch").get_by_role("button", name="Schließen").click()
    s.locator(".kw-drop input").set_input_files(film)
    expect(s.locator(".kw-video")).to_contain_text("film")
    expect(s.locator(".kw-video")).to_contain_text("Wartet auf den Schnitt")
    assert server.kunden_schnitt() is True
    expect(s.locator(".kw-video")).to_contain_text("2 Kurzvideos", timeout=8000)
    schau(s, "pc-videos")
    print("hochladen ok")

    # 5. Freigabe: Titel ändern, Text im Video ändern, freigeben, ablehnen, zurückholen
    expect(s.locator('.side .welt [data-badge="kunden"]')).to_have_text("2")
    s.get_by_role("tab", name="Freigabe").click()
    karten = s.locator(".kw-clip")
    expect(karten).to_have_count(2)
    expect(karten.first).to_contain_text("3 von 4")
    expect(karten.first).to_contain_text("Der letzte Satz bricht ab.")
    schau(s, "pc-freigabe")
    assert karten.first.locator("video").evaluate("v => { v.muted = true; return v.play().then(() => v.videoWidth) }") == 540
    karten.first.locator("video").evaluate("v => v.pause()")
    eins, zwei = [c["id"] for c in kunden.laden()["clips"]]
    karten.first.get_by_label("Titel", exact=True).fill("Um fünf Uhr passiert es")
    s.wait_for_timeout(4500)          # neue Daten vom Server dürfen nichts überschreiben, was gerade getippt wird
    expect(karten.first.get_by_label("Titel", exact=True)).to_have_value("Um fünf Uhr passiert es")
    karten.first.get_by_text("Text im Video ändern").click()
    karten.first.get_by_label("Text im Bild am Anfang").fill("Niemand weiß das über Brot")
    expect(karten.first.get_by_role("button", name="Freigeben")).to_be_disabled()     # erst neu bauen, sonst ginge der alte Text online
    karten.first.get_by_role("button", name="Neu bauen").click()
    expect(karten.first).to_contain_text("Wird neu gebaut")
    assert kunden.clip(eins)["titel"] == "Um fünf Uhr passiert es"
    assert server.kunden_schnitt() is True and gebaut[0][0] == "Niemand weiß das über Brot"
    expect(karten.first.get_by_role("button", name="Freigeben")).to_be_enabled(timeout=8000)
    karten.first.get_by_label("Text unter dem Video").fill("Jeden Morgen frisch.")
    karten.first.get_by_role("button", name="Freigeben").click()       # ohne vorher woanders hinzutippen
    expect(karten).to_have_count(1)
    expect(s.locator(".toast")).to_contain_text("wartet, bis")          # noch kein Konto verbunden
    c = kunden.clip(eins)
    assert (c["status"], c["text"], c["titel"]) == ("frei", "Jeden Morgen frisch.", "Um fünf Uhr passiert es"), c
    karten.first.get_by_role("button", name="Ablehnen").click()
    expect(s.locator("#kwBody")).to_contain_text("Alles entschieden")
    s.locator(".toast").get_by_role("button", name="Rückgängig").click()
    expect(karten).to_have_count(1)
    assert kunden.clip(zwei)["status"] == "pruefen"
    print("freigabe ok")

    # 6. Konto des Kunden verbinden, Einstellungen speichern sich selbst
    s.get_by_role("tab", name="Einstellungen").click()
    social._gql = lambda key, frage, var=None: ({"account": {"organizations": [{"id": "o1", "name": "x"}]}} if "organizations {" in frage else
                                                {"channels": [{"id": "c1", "service": "tiktok", "name": "kruemel", "displayName": "Krümel"}]})
    s.locator("#v-kunden").get_by_label("Buffer-Schlüssel").fill("kurz")
    s.get_by_role("button", name="Verbinden", exact=True).click()
    expect(s.locator(".toast")).to_contain_text("Buffer-Schlüssel")
    s.locator("#v-kunden").get_by_label("Buffer-Schlüssel").fill("x" * 40)
    s.get_by_role("button", name="Verbinden", exact=True).click()
    expect(s.locator(".kw-konten")).to_contain_text("Krümel")
    assert "x" * 40 not in s.content()
    s.get_by_role("button", name="9 Uhr", exact=True).click()
    s.get_by_role("button", name="So", exact=True).click()
    expect(s.get_by_role("button", name="So", exact=True)).to_have_attribute("aria-pressed", "false")
    s.get_by_role("button", name="60 s").click()
    s.locator("#v-kunden").get_by_label("Satz am Ende").fill("Jetzt Brot sichern")
    s.locator("#v-kunden").get_by_label("Satz am Ende").press("Tab")
    expect(s.locator("#kwBody")).to_contain_text("Gespeichert")
    s.locator("#v-kunden").get_by_label("Text unter jedem Video").focus()
    s.get_by_role("button", name="30 s").dispatch_event("click")          # Knopf zeigt den neuen Stand auch dann, wenn gerade ein Textfeld aktiv ist
    expect(s.get_by_role("button", name="30 s")).to_have_attribute("aria-pressed", "true")
    s.get_by_role("button", name="60 s").dispatch_event("click")
    expect(s.get_by_role("button", name="60 s")).to_have_attribute("aria-pressed", "true")
    expect(s.get_by_role("button", name="30 s")).to_have_attribute("aria-pressed", "false")
    s.wait_for_function("() => fetch('api/kunden').then(r => r.json()).then(d => d.kunden[0].aufruf === 'Jetzt Brot sichern')")
    k = kunden.laden()["kunden"][0]
    assert (k["zeiten"], k["tage"], k["laenge"]) == ([9, 17], [0, 1, 2, 3, 4, 5], 60), k
    schau(s, "pc-einstellungen")
    print("einstellungen ok")

    # 7. Geplant & online
    s.get_by_role("tab", name="Geplant & online").click()
    expect(s.locator("#kwBody")).to_contain_text("Um fünf Uhr passiert es")
    kunden.aendere(lambda d: d["clips"].append({**kunden.clip(zwei, d), "id": "c-on", "status": "online", "online_at": store.now().isoformat(), "post": {"tiktok": {"id": "p1", "at": store.now().isoformat()}}}))
    kunden.aendere(lambda d: d["clips"].append({**kunden.clip(zwei, d), "id": "c-err", "titel": "Klappt nicht", "status": "fehler", "fehler": {"tiktok": {"text": "Buffer sagt nein", "at": store.now().isoformat(), "n": 3, "unklar": False}}}))
    s.reload()
    expect(s.locator("#kwBody")).to_contain_text("Buffer sagt nein")
    schau(s, "pc-online")
    s.locator(".kw-zeile", has_text="Klappt nicht").get_by_role("button", name="Nochmal versuchen").click()
    expect(s.locator("#kwBody")).not_to_contain_text("Buffer sagt nein")
    s.goto(BASIS + "?b=1#kunden")
    expect(s.locator(".kw-kunde")).to_have_count(1)
    expect(s.locator(".kw-wartet a")).to_have_count(1)
    schau(s, "pc-uebersicht")
    print("geplant ok")

    # 8. Handy: gleicher Inhalt, nichts ragt raus, Schalter oben
    m = seite(b, 390, 844)
    m.goto(BASIS + "#kunden")
    expect(m.locator(".topbar .welt")).to_be_visible()
    expect(m.locator("#tabbar")).to_be_hidden()
    expect(m.locator("#gbar")).to_contain_text("Krümel")
    schau(m, "handy-uebersicht")
    m.locator(".kw-wartet a").first.click()
    expect(m.locator(".kw-clip")).to_have_count(1)
    schau(m, "handy-freigabe")
    for name, ansicht in (("Videos", "videos"), ("Geplant & online", "online"), ("Einstellungen", "einstellungen")):
        m.get_by_role("tab", name=name).click()
        schau(m, "handy-" + ansicht)
    m.locator(".topbar .welt a", has_text="Meine Kanäle").click()
    expect(m.locator("#tabbar")).to_be_visible()
    schau(m, "handy-eigen")
    print("handy ok")

    # 9. Alle anderen Reiter bleiben heil
    s.goto(BASIS + "#zentrale")
    for a in s.evaluate("Array.from(document.querySelectorAll('.side .nav:not(.nav-k) a[data-tab]')).map(a => a.getAttribute('href'))"):
        s.evaluate("h => { location.hash = h }", a)
        s.wait_for_timeout(120)
        assert s.evaluate("document.querySelectorAll('section.view:not([hidden])').length") == 1 and s.locator("#v-kunden").is_hidden(), a
        assert s.evaluate("document.documentElement.scrollWidth <= innerWidth"), a
    print("andere Reiter ok")

    # 9b. Kennt der Server die Adresse der Upload-Seite nicht, gibt es einen klaren Hinweis statt eines leeren Links
    echt, briefkasten.SEITE = briefkasten.SEITE, ""
    s.goto(BASIS + f"?b=1#kunden/{kid}/videos")
    expect(s.locator("#v-kunden")).to_contain_text("Der Upload-Link fehlt")
    expect(s.get_by_text("Per WhatsApp schicken")).to_have_count(0)
    briefkasten.SEITE = echt

    # 10. Löschen nur mit Rückfrage
    s.goto(BASIS + f"?c=1#kunden/{kid}")
    s.locator("#kwHead .dots summary").click()
    s.get_by_role("button", name="Kunde löschen").click()
    dlg.get_by_role("button", name="Abbrechen").click()
    assert len(kunden.laden()["kunden"]) == 1
    briefkasten.kunde_weg = lambda k: None
    s.locator("#kwHead .dots summary").click()
    s.get_by_role("button", name="Kunde löschen").click()
    dlg.get_by_role("button", name="Endgültig löschen").click()
    expect(s.locator("#v-kunden h1")).to_have_text("Kunden")
    assert kunden.laden()["kunden"] == [] and s.url.endswith("#kunden")
    s.goto(BASIS + "?d=1#kunden/k-gibtesnicht/videos")
    expect(s.locator("#v-kunden h1")).to_have_text("Kunden")
    print("loeschen ok")
    b.close()

FEHLER = [f for f in FEHLER if "400" not in f]      # erwartete Absagen (falsche Datei, falscher Schlüssel)
assert not FEHLER, FEHLER
print("Alles ok")

# Die Zentrale malt beim Laden im Hintergrund noch Vorschaubilder mit einem eigenen Browser.
# Endet Python mittendrin, stürzt es ab (Code 139), obwohl alles geprüft ist. Darum erst fertig werden lassen.
srv.shutdown()
for t in threading.enumerate():
    if "process_request_thread" in t.name:
        t.join(120)
assert not [t.name for t in threading.enumerate() if "process_request_thread" in t.name], "Eine Anfrage hängt noch"
print("kunden_ui_test ok")
