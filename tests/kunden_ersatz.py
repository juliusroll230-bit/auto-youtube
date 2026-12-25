"""Nachgebaute Dienste für die Tests des Kunden-Service: ntfy (Nachrichten) und Google Drive (Dateien). Nur für Tests, kein Netz.

Nachgebaut ist, was die Upload-Seite und `briefkasten.py` davon benutzen: Nachrichten je Thema mit `since` als Zeilen (json) oder Ereignisse (sse),
bei Google der Zugang, Ordner, der Upload in Stücken (308 bis alles da ist), Liste, Herunterladen, Löschen und die Freigabe für fremde Seiten (CORS):
wie beim echten Google gilt sie nur für die Seite, deren Adresse beim Anlegen des Uploads im Feld „Origin“ stand.
"""
import hashlib
import json
import queue
import re
import secrets
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Basis(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def antwort(self, code, body=b"", kopf=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        self.send_response(code)
        for k, v in (kopf or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def koerper(self):
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    @property
    def teile(self):
        u = urllib.parse.urlsplit(self.path)
        return u.path, {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}


def starte(handler, **felder):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), type("H", (handler,), {"d": type("Daten", (), felder)}))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    srv.url = f"http://127.0.0.1:{srv.server_address[1]}"
    srv.d = srv.RequestHandlerClass.d
    return srv


# --- ntfy -------------------------------------------------------------------------------------

class Ntfy(Basis):
    CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "GET, PUT, POST"}

    def do_OPTIONS(self):
        self.antwort(200, b"", self.CORS)

    def do_POST(self):
        text = self.koerper()
        if self.d.sperre:
            return self.antwort(429, {"code": 42908, "error": "limit reached: daily message quota reached"}, self.CORS)
        assert len(text) <= 4096, "ntfy nimmt höchstens 4096 Zeichen je Nachricht"
        m = {"id": secrets.token_hex(6), "time": int(time.time()), "event": "message", "topic": self.teile[0].strip("/"), "message": text.decode()}
        with self.d.lock:
            self.d.post.append(m)
            for themen, q in self.d.hoerer:
                if m["topic"] in themen:
                    q.put(m)
        self.antwort(200, m, self.CORS)

    def do_GET(self):
        pfad, q = self.teile
        themen, art = pfad.strip("/").split("/")
        themen = themen.split(",")
        sse = art == "sse"
        self.send_response(200)
        for k, v in {**self.CORS, "Content-Type": "text/event-stream" if sse else "application/x-ndjson", "Connection": "close"}.items():
            self.send_header(k, v)
        self.end_headers()
        self.close_connection = True

        def raus(m):
            zeile = json.dumps(m)
            if sse:
                zeile = ("" if m["event"] == "message" else f"event: {m['event']}\n") + "data: " + zeile + "\n"
            self.wfile.write((zeile + "\n").encode())
            self.wfile.flush()
        mein = (themen, queue.Queue())
        try:
            raus({"id": "o", "time": int(time.time()), "event": "open", "topic": ",".join(themen)})
            with self.d.lock:
                self.d.hoerer.append(mein)
                alt = [m for m in self.d.post if m["topic"] in themen]
            since = q.get("since", "")
            if since and since != "none":
                if since.isdigit():
                    alt = [m for m in alt if m["time"] >= int(since)]
                elif any(m["id"] == since for m in self.d.post):
                    ab = next(i for i, m in enumerate(self.d.post) if m["id"] == since)
                    alt = [m for m in self.d.post[ab + 1:] if m["topic"] in themen]
                for m in alt:
                    raus(m)
            while not self.d.aus:
                try:
                    raus(mein[1].get(timeout=0.5))
                except queue.Empty:
                    raus({"id": "k", "time": int(time.time()), "event": "keepalive", "topic": ",".join(themen)})
        except OSError:
            pass
        finally:
            with self.d.lock:
                if mein in self.d.hoerer:
                    self.d.hoerer.remove(mein)


def ntfy():
    return starte(Ntfy, post=[], hoerer=[], lock=threading.Lock(), aus=False, sperre=False)


# --- Google -----------------------------------------------------------------------------------------

class Google(Basis):
    """Zugang (`/token`), Drive (`/drive/v3/…`) und Upload (`/upload/drive/v3/files`)."""

    def cors(self, origin):
        return {"Access-Control-Allow-Origin": origin, "Vary": "Origin", **({"Access-Control-Expose-Headers": "Range, Location"} if self.d.range_sichtbar else {})} if origin else {}

    def darf(self):
        if self.d.api_aus:
            self.antwort(403, {"error": {"code": 403, "message": "Google Drive API has not been used in project 123 before or it is disabled. "
                               "Enable it by visiting https://console.developers.google.com/apis/api/drive.googleapis.com/overview?project=123 then retry."}})
            return False
        if self.headers.get("Authorization") != "Bearer " + self.d.zugang:
            self.antwort(401, {"error": {"code": 401, "message": "Invalid Credentials"}})
            return False
        return True

    def oeffentlich(self, f):
        return {k: f[k] for k in ("id", "name", "mimeType", "size", "md5Checksum", "createdTime", "appProperties") if k in f}

    def do_OPTIONS(self):
        s = self.d.uploads.get(self.teile[1].get("upload_id"))
        if not s or not s["origin"] or s["origin"] != self.headers.get("Origin"):
            return self.antwort(404 if not s else 200)
        self.antwort(200, b"", {**self.cors(s["origin"]), "Access-Control-Allow-Methods": "PUT, POST, GET", "Access-Control-Allow-Headers": "content-range,content-type"})

    def do_POST(self):
        pfad, q = self.teile
        roh = self.koerper()
        if pfad == "/token":
            f = {k: v[0] for k, v in urllib.parse.parse_qs(roh.decode()).items()}
            if f.get("grant_type") == "authorization_code":
                return self.antwort(200, {"access_token": self.d.zugang, "refresh_token": "erneuern", "scope": self.d.scope, "expires_in": 3599})
            if f.get("refresh_token") != "erneuern" or self.d.abgelaufen:
                return self.antwort(400, {"error": "invalid_grant", "error_description": "Token has been expired or revoked."})
            self.d.token_rufe += 1
            return self.antwort(200, {"access_token": self.d.zugang, "expires_in": 3599})
        if not self.darf():
            return
        meta = json.loads(roh or b"{}")
        eltern = (meta.get("parents") or ["root"])[0]
        if eltern != "root" and eltern not in self.d.dateien:
            return self.antwort(404, {"error": {"code": 404, "message": f"File not found: {eltern}."}})
        fid = "g" + secrets.token_hex(8)
        meta = {**meta, "id": fid, "createdTime": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()), "eltern": eltern}
        if pfad == "/drive/v3/files":
            self.d.dateien[fid] = meta
            return self.antwort(200, self.oeffentlich(meta))
        uid = secrets.token_hex(12)
        self.d.uploads[uid] = {"meta": meta, "groesse": int(self.headers["X-Upload-Content-Length"]), "da": b"", "origin": self.headers.get("Origin") if self.d.cors_an else None}
        self.antwort(200, b"", {"Location": f"{self.d.url}/upload/drive/v3/files?uploadType=resumable&upload_id={uid}", **self.cors(self.headers.get("Origin"))})

    def do_PUT(self):
        s = self.d.uploads.get(self.teile[1].get("upload_id"))
        teil = self.koerper()
        if not s:
            return self.antwort(404)
        c = self.cors(s["origin"])
        if self.d.stoerung > 0 and teil:
            self.d.stoerung -= 1
            return self.antwort(503, b"", c)
        if self.d.bremse is not None and teil:
            if self.d.bremse <= 0:
                return self.antwort(503, b"", c)
            self.d.bremse -= 1
        m = re.fullmatch(r"bytes (?:(\d+)-(\d+)|\*)/(\d+)", self.headers.get("Content-Range") or f"bytes 0-{len(teil) - 1}/{len(teil)}")
        assert m and int(m[3]) == s["groesse"], self.headers.get("Content-Range")
        if m[1] is not None:
            von, bis = int(m[1]), int(m[2])
            assert bis - von + 1 == len(teil)
            assert bis + 1 == s["groesse"] or len(teil) % (256 * 1024) == 0, "Stücke müssen ein Vielfaches von 256 KB sein"
            assert von <= len(s["da"]), "Lücke im Upload"
            s["da"] = s["da"][:von] + teil
            self.d.bytes += len(teil)
        if len(s["da"]) < s["groesse"]:
            return self.antwort(308, b"", {**c, **({"Range": f"bytes=0-{len(s['da']) - 1}"} if s["da"] else {})})
        f = {**s["meta"], "size": str(s["groesse"]), "md5Checksum": hashlib.md5(s["da"]).hexdigest(), "daten": s["da"]}
        self.d.dateien[f["id"]] = f
        self.antwort(200, self.oeffentlich(f), c)

    def do_GET(self):
        pfad, q = self.teile
        if not self.darf():
            return
        if pfad == "/drive/v3/about":
            belegt = sum(len(f.get("daten", b"")) for f in self.d.dateien.values())
            return self.antwort(200, {"user": {"emailAddress": "julius@beispiel.de"}, "storageQuota": {"limit": str(self.d.platz), "usage": str(belegt)}})
        if pfad == "/drive/v3/files":
            ordner = re.search(r"'([^']+)' in parents", q.get("q", ""))[1]
            return self.antwort(200, {"files": [self.oeffentlich(f) for f in self.d.dateien.values() if f["eltern"] == ordner]})
        f = self.d.dateien.get(pfad.rsplit("/", 1)[1])
        if not f:
            return self.antwort(404, {"error": {"code": 404, "message": "File not found"}})
        if q.get("alt") != "media":
            return self.antwort(200, self.oeffentlich(f))
        daten = f["daten"]
        if self.d.kaputt:
            daten = daten[:-3] + b"xxx"
        self.antwort(200, daten)

    def do_DELETE(self):
        if self.darf():
            weg = self.d.dateien.pop(self.teile[0].rsplit("/", 1)[1], None)
            self.antwort(204 if weg else 404)


def google():
    srv = starte(Google, dateien={}, uploads={}, zugang="zugang-1", scope="https://www.googleapis.com/auth/drive.file", platz=15 * 1024 ** 3,
                 api_aus=False, abgelaufen=False, cors_an=True, range_sichtbar=True, stoerung=0, bremse=None, bytes=0, kaputt=False, token_rufe=0, url="")
    srv.d.url = srv.url
    return srv
