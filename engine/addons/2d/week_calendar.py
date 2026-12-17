"""2D twin of the week_calendar prop: a wall calendar with day names, or one loose day paper."""
from engine.kit import *

CAL_RED = (232, 92, 92); CAL_YELLOW = (255, 222, 90); CAL_BLUE = (40, 140, 230); CAL_WHITE = (255, 253, 244)


def week_calendar(p, x, y, s=1.0, t=0.0, item="calendar", rows=("?",), fill=None, fill_at=1.2, mark=None, img=None, tint=None):
    """(x, y) = centre; 320 px wide at s=1, one 62 px row per day. Pass img to draw the day names."""
    rh, w = 62 * s, 320 * s
    h = rh * len(rows)
    top = y - h / 2
    paper = item == "paper"
    if paper:
        p.rect(x - w / 2, top - 20 * s, x + w / 2, top + h + 20 * s, CAL_YELLOW, r=14 * s)
    else:
        p.rect(x - w / 2 - 14 * s, top - 14 * s, x + w / 2 + 14 * s, top + h + 14 * s, CAL_YELLOW if tint == "yellow" else CAL_WHITE, r=14 * s)
        p.rect(x - w / 2 - 14 * s, top - 60 * s, x + w / 2 + 14 * s, top - 8 * s, CAL_RED, r=12 * s)
    for i, word in enumerate(rows):
        ry = top + rh * i
        if word == "?" and fill and t >= fill_at + 0.8:
            word, colour = fill, CAL_YELLOW
        else:
            marked = (255, 165, 60) if tint == "yellow" else CAL_YELLOW
            colour = marked if word == mark else (CAL_BLUE if word == "?" else CAL_WHITE)
        if not paper:
            p.rect(x - w / 2, ry + 4 * s, x + w / 2, ry + rh - 4 * s, colour, r=10 * s)
        if img is not None:
            ctext(img, x, ry + 12 * s, word, size=int(38 * s))
