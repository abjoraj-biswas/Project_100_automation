"""Playful, kid-safe sound effects for the kids channels (STORY_ADVENTURE, docs/style-guide.md). All procedural (no
samples, no licences): short, soft, bright. Never creepy: no drones, thunder, heartbeats or whispers (those are the
horror channel's, engine/horror_audio.py, and are refused here).

script.json scene: "sfx": ["pop", {"name": "chime", "at": 2.0, "gain": 0.8}]   (at = seconds into the scene)
"""
import numpy as np

SR = 48000
SFX_NAMES = ["pop", "boing", "whoosh", "chime", "sparkle", "tiptoe", "giggle", "knock_soft", "splash", "ding"]
SFX_GAIN = {"pop": 0.22, "boing": 0.2, "whoosh": 0.16, "chime": 0.16, "sparkle": 0.14, "tiptoe": 0.18, "giggle": 0.14,
            "knock_soft": 0.2, "splash": 0.16, "ding": 0.16}


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _env(t, a=0.005, d=0.2):
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def sfx(name, seed=0):
    rng = np.random.default_rng(seed)
    if name == "pop":                  # a cork-like pop: fast downward blip
        t = _t(0.12); f = 900 * np.exp(-t * 30) + 300
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(t, 0.002, 0.03)).astype(np.float32)
    if name == "boing":                # springy wobble
        t = _t(0.5); f = 220 + 160 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 5) + 120 * np.exp(-t * 6)
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(t, 0.004, 0.18)).astype(np.float32)
    if name == "whoosh":               # soft filtered-noise sweep
        t = _t(0.6); n = rng.standard_normal(len(t))
        k = np.ones(40) / 40; n = np.convolve(n, k, mode="same")
        return (n * np.sin(np.pi * t / 0.6) ** 2 * 0.9).astype(np.float32)
    if name in ("chime", "ding"):      # bell partials (a clue appears / the answer)
        t = _t(1.2 if name == "chime" else 0.7); base = 1046.5 if name == "chime" else 880.0
        x = sum(a * np.sin(2 * np.pi * base * r * t) for a, r in ((1, 1), (0.5, 2.0), (0.25, 3.01)))
        return (x * _env(t, 0.003, 0.35 if name == "chime" else 0.22) / 1.75).astype(np.float32)
    if name == "sparkle":              # quick rising twinkles
        out = np.zeros(int(0.8 * SR), np.float32)
        for i, f in enumerate((1318.5, 1568.0, 1760.0, 2093.0, 2637.0)):
            t = _t(0.3); x = np.sin(2 * np.pi * f * t) * _env(t, 0.002, 0.08)
            st = int(i * 0.09 * SR); out[st:st + len(x)] += x.astype(np.float32)[:len(out) - st]
        return out / 1.5
    if name == "tiptoe":               # four soft wooden taps
        out = np.zeros(int(1.2 * SR), np.float32)
        for i in range(4):
            t = _t(0.06); x = np.sin(2 * np.pi * (600 + 80 * (i % 2)) * t) * _env(t, 0.001, 0.015)
            st = int(i * 0.28 * SR); out[st:st + len(x)] += x.astype(np.float32)
        return out
    if name == "giggle":               # a little "hee-hee" from pitched blips
        out = np.zeros(int(0.9 * SR), np.float32)
        for i in range(5):
            t = _t(0.11); f = 700 + 90 * np.sin(2 * np.pi * 18 * t) - 60 * i
            x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.11) ** 2
            st = int(i * 0.15 * SR); out[st:st + len(x)] += x.astype(np.float32)
        return out * 0.8
    if name == "knock_soft":           # two gentle knocks on a toy box
        out = np.zeros(int(0.6 * SR), np.float32)
        for i in range(2):
            t = _t(0.1); x = (np.sin(2 * np.pi * 180 * t) + 0.4 * np.sin(2 * np.pi * 360 * t)) * _env(t, 0.001, 0.03)
            st = int(i * 0.22 * SR); out[st:st + len(x)] += x.astype(np.float32)
        return out / 1.4
    if name == "splash":               # a small puddle splash
        t = _t(0.5); n = rng.standard_normal(len(t)); n = np.convolve(n, np.ones(6) / 6, mode="same")
        return (n * _env(t, 0.003, 0.12)).astype(np.float32)
    raise ValueError(f"unknown kids sfx '{name}' (one of: {', '.join(SFX_NAMES)})")


def sfx_track(n, scenes, segs):
    """Every scene's "sfx" placed at scene start + at (default 0.4 s). Unknown names are skipped (the review lists them)."""
    out = np.zeros(n, np.float32)
    for sc, s in zip(scenes, segs):
        for k, e in enumerate(sc.get("sfx") or []):
            e = {"name": e} if isinstance(e, str) else dict(e)
            try:
                x = sfx(e.get("name"), seed=hash((str(sc.get("id")), k)) % 1000) * SFX_GAIN.get(e.get("name"), 0.15) * e.get("gain", 1.0)
            except ValueError:
                continue
            st = int((s["start"] + float(e.get("at", 0.4))) * SR)
            if st >= n:
                continue
            m = min(len(x), n - st)
            out[st:st + m] += x[:m]
    return out
