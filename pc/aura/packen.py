"""Fertige Bilder je Einstellung zu einem MP4 packen, mit Blenders eigenem Videoschnitt (am PC gibt es kein ffmpeg).
blender -b --factory-startup --python packen.py -- <bilder> <ziel>"""
import os, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan import EINSTELLUNGEN, FPS

quelle, ziel = (os.path.abspath(x) for x in sys.argv[sys.argv.index("--") + 1:][:2])
os.makedirs(ziel, exist_ok=True)
for n, a, b in EINSTELLUNGEN:
    B = [f"{i:05d}.jpg" for i in range(round(a * FPS), round(b * FPS))]
    fehlt = [x for x in B if not os.path.exists(f"{quelle}/{x}")]
    if fehlt:
        print(n, "fehlt", len(fehlt), fehlt[:3], flush=True)
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    im = bpy.data.images.load(f"{quelle}/{B[0]}")
    s.render.resolution_x, s.render.resolution_y = im.size
    s.render.resolution_percentage, s.render.fps = 100, FPS
    s.view_settings.view_transform = "Standard"
    s.frame_start, s.frame_end = 1, len(B)
    v = s.sequence_editor_create()
    st = (v.strips if hasattr(v, "strips") else v.sequences).new_image("bild", f"{quelle}/{B[0]}", 1, 1)
    for x in B[1:]:
        st.elements.append(x)
    i = s.render.image_settings
    if hasattr(i, "media_type"):
        i.media_type = "VIDEO"
    i.file_format = "FFMPEG"
    f = s.render.ffmpeg
    f.format, f.codec, f.constant_rate_factor, f.gopsize = "MPEG4", "H264", "PERC_LOSSLESS", 12
    f.audio_codec = "NONE"
    s.render.use_file_extension = False
    s.render.filepath = f"{ziel}/{n}.mp4"
    bpy.ops.render.render(animation=True)
    print(n, "gepackt", len(B), "Bilder,", round(os.path.getsize(f"{ziel}/{n}.mp4") / 1e6, 1), "MB", flush=True)
