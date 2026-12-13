import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import en_brand
from PIL import Image

d = tempfile.mkdtemp()
files = en_brand.branding(d, "Tiny Town Tales")
for k, size in (("en-banner.jpg", (2560, 1440)), ("en-profil.png", (800, 800)), ("en-wasserzeichen.png", (300, 300))):
    assert k in files, k
    assert Image.open(files[k]).size == size, (k, Image.open(files[k]).size)
assert os.path.getsize(files["en-banner.jpg"]) < 6_000_000
assert "Tiny Town Tales" in en_brand.description("Tiny Town Tales")
print("ok: en_brand")
