"""2D twin of the night_dim add-on: softly darkens the whole picture toward deep navy."""
from PIL import Image


def night_dim(p, x=0, y=0, s=1.0, t=0.0, img=None, level=0.4):
    """Blend the whole image `img` toward night navy; level 0 = unchanged. Call it last. (p, x, y unused.)"""
    if img is None or level <= 0:
        return
    navy = Image.new(img.mode, img.size, (20, 26, 60) + ((255,) if img.mode == "RGBA" else ()))
    img.paste(Image.blend(img, navy, min(0.8, level)))
