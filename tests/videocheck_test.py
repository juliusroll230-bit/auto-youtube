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
print("videocheck ok")
