"""Video-Prüfung nach dem Rendern (echtes ffmpeg, kein Netz)."""
import os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import videocheck

d = tempfile.mkdtemp()


def make(name, video, audio, extra=()):
    path = os.path.join(d, name)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", video, "-f", "lavfi", "-i", audio, *extra,
                    "-t", "6", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", path], check=True)
    return path


good = make("good.mp4", "testsrc2=s=1080x1920:r=30:d=6", "sine=f=300:d=6", ("-af", "loudnorm=I=-14:TP=-1.5"))
r = videocheck.check(good)
assert r["status"] == "ok", r

black = make("black.mp4", "color=black:s=1080x1920:r=30:d=6", "anullsrc=r=48000:cl=stereo")
r = videocheck.check(black)
assert r["status"] == "fehler" and {i["check"] for i in r["issues"]} >= {"ton", "bild"}, r

wide = make("wide.mp4", "testsrc2=s=1920x1080:r=30:d=6", "sine=f=300:d=6", ("-af", "loudnorm=I=-14:TP=-1.5"))
r = videocheck.check(wide)
assert r["status"] == "fehler" and r["issues"][0]["check"] == "format", r
assert videocheck.check(wide, short=False)["status"] == "ok"

quiet = make("quiet.mp4", "testsrc2=s=1080x1920:r=30:d=6", "sine=f=300:d=6", ("-af", "volume=0.05"))
r = videocheck.check(quiet)
assert any(i["check"] == "ton" for i in r["issues"]), r
assert videocheck.summary(r).startswith("Video-Prüfung:")

# Die ersten 3 Sekunden: Bewegung, Helligkeit, Bildwechsel, Ton und erster Satz, am fertigen Video gemessen
good = make("schnitt.mp4", "testsrc2=s=1080x1920:r=30:d=6,negate=enable='gt(t,1.5)'", "sine=f=300:d=6")
r = videocheck.anfang(good, [[0.0, "Vier Wörter sind es."], [2.0, "Und noch vier Wörter."], [4.0, "Ende."]])
assert r == {"stark": True, "punkte": [], "worte": 6}, r
sagt = lambda *a: " ".join(videocheck.anfang(*a)["punkte"])
assert "sehr dunkel" in sagt(black) and "bewegt sich kaum" in sagt(black) and "kein Ton" in sagt(black)
grau = make("grau.mp4", "color=0x808080:s=1080x1920:r=30:d=6", "sine=f=300:d=6")
assert "fast nichts zu sehen" in sagt(grau) and "bewegt sich kaum" in sagt(grau) and "Ton" not in sagt(grau)
spaet = make("spaet.mp4", "testsrc2=s=1080x1920:r=30:d=6", "sine=f=300:d=6", ("-af", "adelay=1200:all=1"))
assert "erst nach 1,2 Sekunden" in sagt(spaet), sagt(spaet)
assert "Der erste Satz dauert 5,5 Sekunden." in sagt(good, [[0.0, "Ein langer Satz."], [5.5, "Zwei."]]) and videocheck.anfang(good)["stark"]
klein = make("klein.mp4", "testsrc2=s=1080x1920:r=30:d=6[b];color=gray:s=1080x1920:r=30:d=6[a];[b]scale=200:200[c];[a][c]overlay=x=440+40*sin(9*t):y=800", "sine=f=300:d=6")
assert "fast dasselbe Bild" in sagt(klein), sagt(klein)
assert videocheck.anfang(os.path.join(d, "gibts-nicht.mp4")) is None
print("videocheck ok")
