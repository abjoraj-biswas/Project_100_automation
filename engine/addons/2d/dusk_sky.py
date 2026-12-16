"""Evening sky with twinkling stars (2D twin of engine/addons/3d/dusk_sky.py)."""
from engine.kit import *


def dusk_sky(p, x=0, y=500, s=1.0, t=0.0):
    """Night sky filling the frame above a soft dark hill whose top is at y."""
    night_sky(p, t, top=(34, 40, 92), low=(108, 96, 160))
    hill(p, top=y, col=(76, 128, 112), col2=(64, 110, 100))
