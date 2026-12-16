"""Procedural horror sound (no samples, no downloads): a low drone + room tone bed, ducked under the narrator, and
scene sound effects. Used by engine/build.py when script.json "music": {"style": "horror"}.

    bed = horror_bed(n, total, cfg, voice)        # drone + room tone, ducked where the voice speaks
    sfx = sfx_track(n, script, segs)              # every scene's "sfx" placed on the timeline
    mix = limit(voice + bed + sfx, PEAK_DB)       # peak <= -1 dBFS (the review checks the encoded file too)

Scene SFX in script.json: "sfx": ["creak", {"name": "door", "at": 2.5}] (at = seconds into the scene, default 0.4).
Names: wind, creak, footsteps, door, knock, thunder, phone_ring, music_box, heartbeat, whisper_wind, drip, glass.
"""
import numpy as np

SR = 48000
PEAK_DB = -1.0
SFX_NAMES = ["wind", "creak", "footsteps", "door", "knock", "thunder", "phone_ring", "music_box", "heartbeat",
             "whisper_wind", "drip", "glass"]


def _noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n).astype(np.float32)


def _fft_filter(x, lo, hi):
    """Band filter by FFT mask with soft (1-octave) edges: numpy only, fast for long noise beds."""
    n = len(x)
    if n < 4:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if lo > 0:
        g *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi:
        g *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * g, n).astype(np.float32)


def _lowpass(x, a):
    """Low-pass; a in (0, 1) like a one-pole coefficient (smaller = darker): cutoff ~ a * SR / (2 pi)."""
    return _fft_filter(x, 0, a * SR / (2 * np.pi))


def _bandpass(x, lo, hi):
    return _fft_filter(x, lo, hi)


def _env(n, attack, release):
    t = np.arange(n) / SR
    e = np.minimum(1.0, t / max(attack, 1e-3)) * np.exp(-np.maximum(0, t - attack) / max(release, 1e-3))
    return e.astype(np.float32)


def horror_bed(n, total, cfg, voice=None):
    """Drone (detuned low sines with a slow swell) + room tone (dark noise), faded in/out, ducked under the voice."""
    t = np.arange(n, dtype=np.float32) / SR
    base = cfg.get("root_hz", 55.0)
    drone = np.zeros(n, np.float32)
    for k, (mul, amp) in enumerate(((1.0, 1.0), (1.005, 0.7), (1.5, 0.35), (2.01, 0.25), (0.5, 0.5))):
        lfo = 0.6 + 0.4 * np.sin(2 * np.pi * (0.03 + 0.011 * k) * t + k)
        drone += amp * lfo * np.sin(2 * np.pi * base * mul * t + 0.3 * np.sin(2 * np.pi * 0.07 * t + k))
    room = _lowpass(_noise(n, 7), 0.02)
    room /= max(1e-6, np.abs(room).max())
    bed = drone / max(1e-6, np.abs(drone).max()) * 0.8 + room * 0.35
    vol = cfg.get("volume", 0.16)
    bed *= vol / max(1e-6, np.abs(bed).max())
    fade = np.minimum(1, np.minimum(t / 2.5, np.maximum(0, total - t) / 3.0))
    bed *= fade
    if voice is not None:
        bed *= duck_gain(voice, cfg.get("duck_db", -9.0))
    return bed


def duck_gain(voice, duck_db=-9.0, hop=1200):
    """Gain curve (0..1) that dips the bed by duck_db while the voice speaks (smoothed attack/release)."""
    n = len(voice)
    m = len(voice) // hop + 1
    rms = np.array([np.sqrt(np.mean(voice[i * hop:(i + 1) * hop] ** 2)) if i * hop < n else 0 for i in range(m)])
    on = (rms > 0.02).astype(np.float32)
    sm = np.convolve(on, np.ones(9) / 9, mode="same")             # ~0.2 s smoothing
    g = 1 - (1 - 10 ** (duck_db / 20)) * np.clip(sm * 1.5, 0, 1)
    return np.interp(np.arange(n), np.arange(m) * hop, g).astype(np.float32)


# ---------------------------------------------------------------- effects
def sfx(name, seed=0):
    """One effect as a mono float32 array (peak ~0.9 before the per-effect gain)."""
    rng = np.random.default_rng(seed)
    if name in ("wind", "whisper_wind"):
        n = int(SR * (4.0 if name == "wind" else 2.5)); t = np.arange(n) / SR
        x = _bandpass(_noise(n, seed + 1), 250 if name == "wind" else 1500, 900 if name == "wind" else 4000)
        swell = np.sin(np.pi * t / t[-1]) ** 2 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.6 * t))
        out = x * swell
    elif name == "creak":
        n = int(SR * 1.3); t = np.arange(n) / SR
        f = 180 + 90 * np.sin(2 * np.pi * 0.8 * t) + 40 * rng.standard_normal() * t
        ph = 2 * np.pi * np.cumsum(f) / SR
        saw = (ph / np.pi) % 2 - 1
        grain = (np.sin(2 * np.pi * 23 * t) > 0.2).astype(np.float32)        # stick-slip judder
        out = _bandpass(saw.astype(np.float32) * (0.5 + 0.5 * grain), 300, 2500) * np.sin(np.pi * t / t[-1])
    elif name == "footsteps":
        n = int(SR * 2.4); out = np.zeros(n, np.float32)
        for k in range(4):
            st = int((0.1 + 0.55 * k + 0.03 * rng.standard_normal()) * SR)
            m = int(0.18 * SR)
            thump = _lowpass(_noise(m, seed + k), 0.08) * _env(m, 0.004, 0.05)
            out[st:st + m] += thump[: max(0, min(m, n - st))]
    elif name == "door":
        a = sfx("creak", seed + 3)
        m = int(0.5 * SR); thud = _lowpass(_noise(m, seed + 4), 0.05) * _env(m, 0.003, 0.12)
        out = np.concatenate([a, thud * 1.4])
    elif name == "knock":
        n = int(SR * 1.4); out = np.zeros(n, np.float32)
        for k in range(3):
            st = int((0.05 + 0.32 * k) * SR); m = int(0.12 * SR)
            hit = _bandpass(_noise(m, seed + k), 120, 900) * _env(m, 0.002, 0.03)
            out[st:st + m] += hit
    elif name == "thunder":
        n = int(SR * 4.0)
        out = _lowpass(_noise(n, seed + 5), 0.01) * _env(n, 0.05, 1.2)
        out += 0.4 * _lowpass(_noise(n, seed + 6), 0.04) * _env(n, 0.02, 0.4)
    elif name == "phone_ring":
        n = int(SR * 2.2); t = np.arange(n) / SR
        on = ((t % 1.0) < 0.6).astype(np.float32) * (np.sin(2 * np.pi * 20 * t) > 0)
        out = (np.sin(2 * np.pi * 440 * t) + np.sin(2 * np.pi * 480 * t)) * 0.5 * on
    elif name == "music_box":
        notes = [76, 79, 83, 81, 76, 74, 79, 76]
        n = int(SR * 0.42 * len(notes) + SR); out = np.zeros(n, np.float32)
        for k, mnote in enumerate(notes):
            f = 440 * 2 ** ((mnote - 69) / 12) * (1 + 0.004 * np.sin(k)); st = int(k * 0.42 * SR); m = int(1.0 * SR)
            tt = np.arange(m) / SR
            out[st:st + m] += (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2.01 * f * tt)) * np.exp(-tt * 4)
    elif name == "heartbeat":
        n = int(SR * 3.0); out = np.zeros(n, np.float32)
        for k in range(3):
            for d, a in ((0.0, 1.0), (0.22, 0.7)):
                st = int((0.1 + 0.9 * k + d) * SR); m = int(0.15 * SR); tt = np.arange(m) / SR
                out[st:st + m] += a * np.sin(2 * np.pi * 50 * tt) * np.exp(-tt * 30)
    elif name == "drip":
        n = int(SR * 2.0); out = np.zeros(n, np.float32)
        for k in range(3):
            st = int((0.2 + 0.6 * k) * SR); m = int(0.08 * SR); tt = np.arange(m) / SR
            out[st:st + m] += np.sin(2 * np.pi * (1400 - 6000 * tt) * tt) * np.exp(-tt * 60)
    elif name == "glass":
        n = int(SR * 1.5); t = np.arange(n) / SR
        out = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * (3 + k)) for k, f in enumerate((2100, 3300, 4700))) / 3
        out += 0.3 * _bandpass(_noise(n, seed), 3000, 9000) * _env(n, 0.001, 0.05)
    else:
        raise ValueError(f"unknown sfx '{name}' (one of: {', '.join(SFX_NAMES)})")
    out = np.asarray(out, np.float32)
    return out * (0.9 / max(1e-6, np.abs(out).max()))


SFX_GAIN = {"wind": 0.18, "whisper_wind": 0.12, "creak": 0.22, "footsteps": 0.3, "door": 0.25, "knock": 0.35,
            "thunder": 0.3, "phone_ring": 0.16, "music_box": 0.14, "heartbeat": 0.4, "drip": 0.18, "glass": 0.2}


def sfx_track(n, scenes, segs):
    """Every scene's "sfx" placed at scene start + at; segs from build.voice_and_captions (same order as scenes)."""
    out = np.zeros(n, np.float32)
    for sc, s in zip(scenes, segs):
        for k, e in enumerate(sc.get("sfx") or []):
            e = {"name": e} if isinstance(e, str) else dict(e)
            try:
                x = sfx(e["name"], seed=hash((str(sc.get("id")), k)) % 1000) * SFX_GAIN.get(e["name"], 0.2) * e.get("gain", 1.0)
            except ValueError:
                continue                                   # the review lists unknown names (horror_issues)
            st = int((s["start"] + float(e.get("at", 0.4))) * SR)
            if st >= n:
                continue
            m = min(len(x), n - st)
            out[st:st + m] += x[:m]
    return out


def limit(x, peak_db=PEAK_DB, margin_db=0.6):
    """Soft-knee peak limiter: samples above the knee are compressed with tanh, then the whole mix is scaled so the
    peak sits margin_db under peak_db (AAC encoding can overshoot a little; the review measures the encoded file)."""
    ceiling = 10 ** ((peak_db - margin_db) / 20)
    knee = ceiling * 0.8
    y = x.copy()
    over = np.abs(y) > knee
    y[over] = np.sign(y[over]) * (knee + (ceiling - knee) * np.tanh((np.abs(y[over]) - knee) / (ceiling - knee)))
    pk = np.abs(y).max()
    return (y * (ceiling / pk) if pk > ceiling else y).astype(np.float32)
