"""Which story videos are Shorts, and the vertical (9:16) frame + safe zone they use.

A story video is a Short when its template is STORY_ADVENTURE or its duration_range ends at <= 60 s. Shorts are
rendered 1080x1920 (3D and 2D backup); everything else stays 1920x1080. (News/football Shorts and the horror teaser
are already 1080x1920: engine/news_gfx.py Layout, engine/build.py build_teaser.)

Safe zone for on-screen text in a 1080x1920 Short (same numbers as engine/news_gfx.py Layout.safe): x 60..930
(the right-hand 150 px ~ 14 % are YouTube's buttons), y 150..1526 (under the top bar, above the bottom 20 % where the
title/caption/channel name sit). The hook title stays in the upper third (y <= 640).
"""
LANDSCAPE = (1920, 1080)
PORTRAIT = (1080, 1920)
SAFE_PORTRAIT = (60, 150, 930, 1526)
MAX_SHORT_S = 60.0


def is_short(script):
    if (script.get("template") or "").upper() == "STORY_ADVENTURE":
        return True
    rng = script.get("duration_range") or []
    return len(rng) == 2 and float(rng[1]) <= MAX_SHORT_S and script.get("format") != "news"


def out_size(script):
    return PORTRAIT if is_short(script) else LANDSCAPE


def safe_zone(w, h):
    """(x0, y0, x1, y1) where on-screen text must stay. Landscape: the whole frame minus a small margin."""
    if h > w:
        return SAFE_PORTRAIT
    return (0, 0, w, h)


def box_issues(name, box, w, h):
    """Problems with one text box [x0, y0, x1, y1] (output px) in a w x h frame."""
    x0, y0, x1, y1 = box
    if h <= w:
        return []
    s = safe_zone(w, h); out = []
    if x0 < s[0] - 1 or x1 > s[2] + 1:
        out.append(f"{name} spans x {x0:.0f}-{x1:.0f} px, outside the safe zone x {s[0]}-{s[2]} "
                   f"(the right {w - s[2]} px are YouTube's buttons)")
    if y0 < s[1] - 1 or y1 > s[3] + 1:
        out.append(f"{name} spans y {y0:.0f}-{y1:.0f} px, outside the safe zone y {s[1]}-{s[3]} "
                   f"(the bottom 20 % is covered by the title and caption)")
    return out
