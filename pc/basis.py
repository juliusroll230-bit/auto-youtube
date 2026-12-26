"""Gemeinsame Blender-Teile aller PC-Kanäle: Material, Schrift, Bildeinstellungen, Rendern mit Weitermachen, MP4 mit Ton.

Läuft in Blender 5.3 (Grafikkarte, EEVEE) und zum Testen mit „pip install bpy numpy“ (Cycles auf der CPU).
"""
import argparse
import glob
import hashlib
import json
import math
import os
import shutil
import sys
import time
import wave

import anfang

HIER = os.path.dirname(os.path.abspath(__file__))
SCHRIFT = os.path.join(HIER, "..", "fonts", "InterDisplay-Black.otf")
SR = 44100


def argumente(**zusatz):
    """Gleiche Schalter für alle Kanäle. zusatz: name=dict(...) für add_argument."""
    roh = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    for name, w in zusatz.items():
        p.add_argument(w.pop("kurz", "--" + name), **w)
    p.add_argument("--anfang", choices=["a", "b"], default="a", help="b = zweiter Anfang des Skripts (anfang.py)")
    p.add_argument("--aus", default="ausgabe")
    p.add_argument("--breite", type=int, default=1080)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--motor", choices=["eevee", "cycles"], default="eevee")
    p.add_argument("--proben", type=int, default=32)
    p.add_argument("--bilder", default="", help="nur diese Bilder rendern (z. B. 1,200,700), kein Video")
    return p.parse_args(roh)


def material(name, **werte):
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    for k, v in werte.items():
        if k in b.inputs:
            b.inputs[k].default_value = v
    return m, b


def leuchten(name, farbe, staerke=1.0):
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree
    n.nodes.clear()
    aus, e = n.nodes.new("ShaderNodeOutputMaterial"), n.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*farbe, 1)
    e.inputs["Strength"].default_value = staerke
    n.links.new(e.outputs[0], aus.inputs["Surface"])
    return m


def objekt(name, daten, material=None):
    import bpy
    o = bpy.data.objects.new(name, daten)
    bpy.context.scene.collection.objects.link(o)
    if material:
        daten.materials.append(material)
    return o


def kugel_netz(name, teile=32, ringe=20):
    import bmesh
    import bpy
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=teile, v_segments=ringe, radius=1)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me)
    bm.free()
    return me


def text(name, inhalt, groesse, ort, material, breit=None):
    import bpy
    c = bpy.data.curves.new(name, "FONT")
    if os.path.exists(SCHRIFT):
        c.font = bpy.data.fonts.load(SCHRIFT, check_existing=True)
    c.body, c.size, c.align_x, c.align_y = inhalt, groesse, "CENTER", "CENTER"
    if breit:
        c.text_boxes[0].width = breit
        c.text_boxes[0].x = -breit / 2
    o = objekt(name, c, material)
    o.location = ort
    o.rotation_euler = (math.pi / 2, 0, 0)
    return o


def einstellen(s, a, anzahl):
    """Bildgröße, Motor und Farben der Szene s. a: Argumente (breite, fps, motor, proben)."""
    import bpy
    s.render.resolution_x, s.render.resolution_y = a.breite, a.breite * 8 // 9 * 2
    s.render.resolution_percentage = 100
    s.render.fps = a.fps
    s.render.film_transparent = False
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 96
    s.render.use_persistent_data = True
    s.frame_start, s.frame_end = 1, anzahl
    if a.motor == "cycles":
        if "cycles" not in bpy.context.preferences.addons:
            bpy.ops.preferences.addon_enable(module="cycles")
        s.render.engine = "CYCLES"
        if hasattr(s.render, "compositor_device"):
            s.render.compositor_device = "CPU"                             # sonst sucht das Leuchten (durchblick) eine Grafikkarte
        s.cycles.samples, s.cycles.use_denoising = a.proben, True
        s.cycles.max_bounces, s.cycles.transparent_max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces = 4, 8, 1, 2
    else:
        s.render.engine = "BLENDER_EEVEE"
        s.eevee.taa_render_samples = a.proben
        if hasattr(s.eevee, "use_raytracing"):
            s.eevee.use_raytracing = True


def fingerabdruck(a):
    """Ändert sich, sobald Code, Skript oder Einstellungen anders sind."""
    h = hashlib.sha1(repr(sorted((k, v) for k, v in vars(a).items() if k not in ("aus", "bilder"))).encode())
    dateien = glob.glob(os.path.join(HIER, "**", "*.py"), recursive=True) + ([a.skript] if getattr(a, "skript", None) else [])
    for p in sorted(dateien):
        with open(p, "rb") as f:
            h.update(f.read())
    return h.hexdigest()


def bildordner(a, aus, name):
    """Probebilder (--bilder) kommen in einen eigenen, jedes Mal leeren Ordner, damit sie nie im fertigen Video landen.
    Nach einem Abbruch geht es bei den fertigen Bildern weiter, aber nur, wenn Skript, Code und Einstellungen noch dieselben sind."""
    ordner = os.path.join(aus, name + ("-probe" if a.bilder else "-bilder"))
    merk, jetzt = os.path.join(ordner, "stand.txt"), fingerabdruck(a)
    try:
        with open(merk, encoding="utf-8") as f:
            gleich = f.read() == jetzt and not a.bilder
    except OSError:
        gleich = False
    if not gleich:
        shutil.rmtree(ordner, ignore_errors=True)
        os.makedirs(ordner)
        with open(merk, "w", encoding="utf-8") as f:
            f.write(jetzt)
    return ordner


def bilder(s, a, ordner, anzahl, setzen, titel=""):
    """Rendert Bild 1 bis anzahl nach ordner/NNNN.jpg. setzen(k) stellt die Szene auf Bild k (ab 0). Fertige Bilder bleiben."""
    import bpy
    os.makedirs(ordner, exist_ok=True)
    with open(os.path.join(ordner, "live.json"), "w", encoding="utf-8") as f:      # für die Anzeige in der Zentrale (melden.py)
        json.dump({"von": anzahl, "titel": titel}, f, ensure_ascii=False)
    wahl = [int(x) for x in a.bilder.split(",") if x] or range(1, anzahl + 1)
    t0, neu = time.time(), 0
    for k in wahl:
        ziel = os.path.join(ordner, f"{k:04d}.jpg")
        if os.path.exists(ziel) and os.path.getsize(ziel) > 2000:
            continue
        setzen(k - 1)
        s.render.filepath = ziel + ".teil.jpg"
        bpy.ops.render.render(write_still=True)
        os.replace(ziel + ".teil.jpg", ziel)
        neu += 1
        if neu % 50 == 0:
            print(f"Bild {k} von {anzahl}, {(time.time() - t0) / neu:.2f} s je Bild", flush=True)


def video(ordner, wav, ziel, a, anzahl, schrift=None):
    """Bilder und Ton mit dem Videoschnitt von Blender zu einem MP4 verbinden (kein ffmpeg nötig).
    schrift(szene, streifen): legt Schrift über das Bild (durchblick/rendern.py), die anderen Kanäle haben sie schon in den Bildern."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = a.breite, a.breite * 8 // 9 * 2, 100
    s.render.fps = a.fps
    s.frame_start, s.frame_end = 1, anzahl
    s.view_settings.view_transform = "Standard"
    schnitt = s.sequence_editor_create()
    streifen = schnitt.strips if hasattr(schnitt, "strips") else schnitt.sequences
    bild = streifen.new_image("Bild", os.path.join(ordner, "0001.jpg"), 1, 1)
    for k in range(2, anzahl + 1):
        bild.elements.append(f"{k:04d}.jpg")
    streifen.new_sound("Ton", wav, 2, 1)
    if schrift:
        schrift(s, streifen)
    i = s.render.image_settings
    if hasattr(i, "media_type"):
        i.media_type = "VIDEO"
    i.file_format = "FFMPEG"
    f = s.render.ffmpeg
    f.format, f.codec, f.constant_rate_factor, f.gopsize = "MPEG4", "H264", "HIGH", a.fps
    f.audio_codec, f.audio_bitrate, f.audio_mixrate = "AAC", 192, SR
    s.render.filepath = ziel
    s.render.use_file_extension = False
    bpy.ops.render.render(animation=True)


def wav(pfad, st):
    """st: Stereo-Feld (-1 bis 1)."""
    with wave.open(pfad, "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((st * 32767).astype("<i2").tobytes())


def kanal(sk, sonst):
    """Für welchen Kanal ein Skript ist: steht vorne im Dateinamen. Die Baukästen vergleich, durchblick und technik bauen auch für den Hauptkanal."""
    return "hauptkanal" if sk["datei"].startswith("hauptkanal-") else sonst


def fertig(a, daten, ordner, st, anzahl, aus, dauer, kanal, ab=(), schrift=None):
    """Ton schreiben, MP4 bauen, Daten für abgeben.py danebenlegen, Einzelbilder löschen.
    ab: wann jeder Satz anfängt (Sekunden). Damit sagt die Zentrale später, bei welchem Satz die Leute gehen (dranbleiben.py)."""
    name = daten["datei"]
    ton = os.path.join(ordner, "ton.wav")
    wav(ton, st)
    mp4 = os.path.join(aus, name + ".mp4")
    video(ordner, ton, mp4 + ".teil.mp4", a, anzahl, schrift)
    os.replace(mp4 + ".teil.mp4", mp4)
    felder = {k: daten[k] for k in ("datei", "titel", "beschreibung", "tags", "frage", "art", "variante_von", "anfang") if k in daten}
    if len(ab):
        felder["saetze"] = [[round(float(t), 2), s] for t, s in zip(ab, anfang.saetze(daten))]
    with open(os.path.join(aus, name + ".json"), "w", encoding="utf-8") as f:
        json.dump({**felder, "kanal": kanal, "sprache": daten.get("sprache", "en"), "kategorie": daten.get("kategorie", "24"), "fuer_kinder": False,
                   "laenge": round(dauer, 1)}, f, ensure_ascii=False, indent=1)
    shutil.rmtree(ordner, ignore_errors=True)
    print(f"Fertig: {mp4}", flush=True)
