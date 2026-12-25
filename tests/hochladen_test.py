"""Upload-Seite für Kunden (docs/hochladen.html) im echten Browser, mit nachgebautem ntfy und Google, ohne Netz.

SCHAU=<Ordner> legt zusätzlich Bilder jeder Ansicht ab (Handy und Computer).
"""
import http.server
import os
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import store  # noqa: E402

store.init()

from playwright.sync_api import sync_playwright  # noqa: E402

import briefkasten as bk  # noqa: E402
import kunden  # noqa: E402
import kunden_ersatz  # noqa: E402

SCHAU = os.environ.get("SCHAU")
g, bote = kunden_ersatz.google(), kunden_ersatz.ntfy()
bk.NTFY, bk.GOOGLE, bk.TOKEN = bote.url, g.url, g.url + "/token"

roh = open(os.path.join(os.path.dirname(HERE), "docs", "hochladen.html"), encoding="utf-8").read()
for alt, neu in (("https://ntfy.sh", bote.url), ("https://*.googleapis.com", g.url), ("const STUECK = 8 * 1024 * 1024", "const STUECK = 256 * 1024"), ("const TAKT = 1000", "const TAKT = 120")):
    assert alt in roh, alt
    roh = roh.replace(alt, neu)


class Seite(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/hochladen.html":
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(roh.encode())

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Seite)
threading.Thread(target=srv.serve_forever, daemon=True).start()
bk.SEITE = f"http://127.0.0.1:{srv.server_address[1]}/hochladen.html"
store.save_config(analytics_client_id="cid", analytics_client_secret="csec")
assert bk.verbinden("erneuern", bk.SCOPE), bk.stand()

k = kunden.neu("Friseur Müller")
link = f"{bk.SEITE}#{k['code']}"
ordner = tempfile.mkdtemp()


def film(name, groesse):
    p = os.path.join(ordner, name)
    with open(p, "wb") as f:
        f.write(b"\x00\x00\x00\x18ftypmp42" + os.urandom(groesse - 12))
    return p


def warte_auf(was, text, sek=20):
    ende = time.time() + sek
    while time.time() < ende:
        r = was()
        if r:
            return r
        time.sleep(0.05)
    raise AssertionError("Zu lange gewartet: " + text)


with sync_playwright() as pw:
    chrome = os.environ.get("CHROME_PATH", "")
    browser = pw.chromium.launch(**({"executable_path": chrome} if chrome else {}))
    fehler = []

    def oeffne(url, breite=390, hoehe=844, kontext=None):
        ctx = kontext or browser.new_context(viewport={"width": breite, "height": hoehe}, device_scale_factor=2, locale="de-DE")
        s = ctx.new_page()
        s.on("pageerror", lambda e: fehler.append(str(e)))
        s.on("console", lambda m: fehler.append(m.text) if m.type == "error" and "ERR_" not in m.text and "Failed to load" not in m.text else None)
        s.goto(url)
        return s

    def bild(s, name):
        assert s.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{name}: Seite ist breiter als das Bild"
        if SCHAU:
            s.wait_for_timeout(700)
            s.screenshot(path=os.path.join(SCHAU, name + ".png"), full_page=True)

    # --- 1. Ohne oder mit kaputtem Link: klarer Satz, kein Knopf ------------------------------------------------
    s = oeffne(bk.SEITE)
    s.get_by_text("Dieser Link ist unvollständig").first.wait_for()
    assert not s.get_by_role("button", name="Videos auswählen").is_visible()
    bild(s, "handy-link-kaputt")

    # --- 2. Zentrale ist aus: freundlich warten und von selbst weitermachen ----------------------------------------
    s = oeffne(link)
    s.get_by_text("Einen Moment").first.wait_for()
    s.get_by_text("antwortet gerade nicht").first.wait_for(timeout=20000)
    bild(s, "handy-offline")
    threading.Thread(target=bk.hoeren, daemon=True).start()
    s.get_by_role("heading", name="Friseur Müller").wait_for(timeout=20000)
    knopf = s.get_by_role("button", name="Videos auswählen")
    knopf.wait_for()
    bild(s, "handy-start")
    s.get_by_text("Tipps für starke Videos").first.click()
    bild(s, "handy-tipps")
    s.get_by_text("Tipps für starke Videos").first.click()

    # --- 3. Zwei Videos wählen, eins davon war falsch, Satz dazu, hochladen --------------------------------------------
    a, b, x = film("Mein Salon.mp4", 900_000), film("IMG_4711.MOV", 700_000), film("privat.mp4", 50_000)
    with s.expect_file_chooser() as fc:
        knopf.click()
    fc.value.set_files([a, x, b])
    assert s.locator("#liste li").count() == 3
    s.get_by_role("button", name="privat.mp4 entfernen").click()
    assert s.locator("#liste li").count() == 2
    s.get_by_placeholder("Worum geht es?").first.fill("Warum hält ein Schnitt nur 2 Wochen?")
    bild(s, "handy-auswahl")
    g.d.stoerung = 2                                                  # Google hat zweimal Schluckauf
    s.get_by_role("button", name="2 Videos hochladen").click()
    s.get_by_text("Bitte diese Seite offen lassen").first.wait_for()
    s.get_by_text("Alles angekommen").first.wait_for(timeout=30000)
    bild(s, "handy-fertig")
    assert g.d.stoerung == 0
    v = warte_auf(lambda: len(l := [v for v in kunden.laden()["videos"] if v["status"] == "wartet"]) == 2 and l, "beide Videos in der Zentrale")
    assert [(x["name"], x["notiz"]) for x in v] == [("Mein Salon", "Warum hält ein Schnitt nur 2 Wochen?"), ("IMG_4711", "")]
    assert all(open(kunden.pfad(x), "rb").read() == open(p, "rb").read() for x, p in zip(v, (a, b)))
    assert "Zentrale" not in s.locator("body").inner_text(), "Der Kunde erfährt nichts von der Zentrale"

    # --- 4. Verbindung bricht ab, Seite wird geschlossen, später dasselbe Video: geht an derselben Stelle weiter ---------------
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    s = oeffne(link, kontext=ctx)
    gross = film("lang.mp4", 1_500_000)
    s.get_by_role("button", name="Videos auswählen").wait_for()
    s.locator("input[type=file]").set_input_files(gross)
    g.d.bremse = 3                                                    # nach drei Stücken antwortet Google nicht mehr
    s.get_by_role("button", name="1 Video hochladen").click()
    s.get_by_text("Gleich geht es weiter").first.wait_for(timeout=20000)
    bild(s, "handy-unterbrochen")
    s.close(run_before_unload=False)
    g.d.bremse = None
    vorher = len(g.d.uploads)
    s = oeffne(link, kontext=ctx)
    s.get_by_role("button", name="Videos auswählen").wait_for()
    s.locator("input[type=file]").set_input_files(gross)
    g.d.bytes = 0
    s.get_by_role("button", name="1 Video hochladen").click()
    s.get_by_text("Alles angekommen").first.wait_for(timeout=30000)
    assert len(g.d.uploads) == vorher and g.d.bytes == 1_500_000 - 3 * 256 * 1024, (len(g.d.uploads), vorher, g.d.bytes)
    v = warte_auf(lambda: next((v for v in kunden.laden()["videos"] if v["name"] == "lang" and v["status"] == "wartet"), None), "fortgesetztes Video")
    assert open(kunden.pfad(v), "rb").read() == open(gross, "rb").read()

    # Dasselbe, wenn Google die Stelle nicht verrät (Kopfzeile „Range“ für die Seite unsichtbar)
    g.d.range_sichtbar = False
    zwei = film("ohne-range.mp4", 1_100_000)
    s.get_by_role("button", name="Weitere Videos hochladen").click()
    s.locator("input[type=file]").set_input_files(zwei)
    g.d.stoerung = 1
    s.get_by_role("button", name="1 Video hochladen").click()
    v = warte_auf(lambda: next((v for v in kunden.laden()["videos"] if v["name"] == "ohne-range" and v["status"] == "wartet"), None), "Upload ohne Range")
    assert open(kunden.pfad(v), "rb").read() == open(zwei, "rb").read()
    g.d.range_sichtbar = True

    # --- 5. Absage der Zentrale: Grund steht am Video, die anderen laufen weiter -----------------------------------------------
    s = oeffne(link, 1366, 850)
    s.get_by_role("button", name="Videos auswählen").wait_for()
    bild(s, "pc-start")
    text = os.path.join(ordner, "liste.txt")
    open(text, "w").write("hallo")
    s.locator("input[type=file]").set_input_files([text, film("gut.mp4", 60_000)])
    bild(s, "pc-auswahl")
    s.get_by_role("button", name="2 Videos hochladen").click()
    s.get_by_text("Bitte ein Video hochladen").first.wait_for(timeout=20000)
    warte_auf(lambda: any(v["name"] == "gut" and v["status"] == "wartet" for v in kunden.laden()["videos"]), "gutes Video trotz Absage daneben")
    s.get_by_text("1 von 2 angekommen").first.wait_for()
    bild(s, "pc-absage")
    s.get_by_role("button", name="liste.txt entfernen").click()
    s.get_by_text("Alles angekommen").first.wait_for()

    # --- 6. Tastatur und Bildschirmleser ------------------------------------------------------------------------------------------
    s = oeffne(link)
    s.get_by_role("button", name="Videos auswählen").wait_for()
    s.keyboard.press("Tab")
    assert s.evaluate("document.activeElement.textContent").strip().startswith("Videos auswählen")
    assert s.locator("[aria-live]").count() >= 1 and s.evaluate("document.documentElement.lang") == "de"
    browser.close()

assert not fehler, fehler
print("hochladen_test ok")
