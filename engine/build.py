"""Build one video from <video_dir>/src/script.json + <video_dir>/src/scenes.py.

  python3 -m engine.build <video_dir> --preview   # storyboard sheet only (fast): review/preview.png
  python3 -m engine.build <video_dir>             # voice -> mix -> captions -> render final.mp4 -> automated review

Outputs in <video_dir>: final.mp4, captions.srt, review/ (preview.png, frames.png, auto_review.json), .work/ (cache).
"""
import argparse, asyncio, copy, difflib, glob, hashlib, importlib.util, inspect, json, math, os, re, subprocess, sys, unicodedata, wave
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.kit import W, H, SS, FPS, FONT, INK, font, OUT_W, OUT_H  # noqa: E402
K = OUT_W / W  # drawing space -> output pixels (1.5 for 1080p; text keeps this size in 9:16 too)
PORTRAIT = False                    # set per video by configure(): Shorts render 1080x1920 (engine/shorts.py)
SAFE = (0, 0, OUT_W, OUT_H)         # where on-screen text must stay (9:16: out of YouTube's buttons and bottom 20 %)


def configure(script):
    """Output frame for this video: 1080x1920 for Shorts (STORY_ADVENTURE or <= 60 s), else 1920x1080."""
    global OUT_W, OUT_H, PORTRAIT, SAFE
    from engine import shorts
    OUT_W, OUT_H = shorts.out_size(script)
    PORTRAIT = OUT_H > OUT_W
    SAFE = shorts.safe_zone(OUT_W, OUT_H)
    FRAME_X.clear(); FRAME_X.update({sc["id"]: float(sc.get("frame_x", 0.5)) for sc in script.get("scenes", [])})


def fit_frame(img, x=0.5):
    """A drawn/rendered frame -> OUT_W x OUT_H. A 16:9 frame into a 9:16 Short is cropped to a 9:16 window centred
    on x (0..1 of the width; the 2D canvas is 2x supersampled, so the crop stays sharp) - characters come out ~1.8x
    bigger, centred."""
    if PORTRAIT and img.width > img.height:
        cw = int(round(img.height * OUT_W / OUT_H))
        x0 = int(round(min(max(x * img.width - cw / 2, 0), img.width - cw)))
        img = img.crop((x0, 0, x0 + cw, img.height))
    return img.resize((OUT_W, OUT_H), Image.LANCZOS) if img.size != (OUT_W, OUT_H) else img
from engine.log import log  # noqa: E402

SR = 48000
LEAD, TAIL, END_TAIL = 0.45, 0.65, 1.4
# STORY_ADVENTURE pacing (docs/style-guide.md): 45-60 s, no silence over 1 s anywhere, a new shot every 2-4 s
SA_LEAD, SA_TAIL, SA_END_TAIL, SA_MAX_HOLD = 0.12, 0.33, 1.0, 0.35
SCENE1_MIN = 2.5      # s: STORY_ADVENTURE scene 1 lasts at least this long so its action reads
S1_SAID_BY, S1_GAP_MAX = 1.92, 0.7   # s: scene 1's words end by then (review: 2 s); designed silence after them


def pacing(script):
    """(lead, tail, end_tail, max hold) for this script: tight for STORY_ADVENTURE, the classic padding otherwise."""
    if (script.get("template") or "").upper() == "STORY_ADVENTURE":
        return SA_LEAD, SA_TAIL, SA_END_TAIL, SA_MAX_HOLD
    return LEAD, TAIL, END_TAIL, None


def load(video_dir):
    src = os.path.join(video_dir, "src")
    script = json.load(open(os.path.join(src, "script.json")))
    from engine import counting
    if counting.expand(script):          # "count" -> the counting card, written back so review and FIX see it
        json.dump(script, open(os.path.join(src, "script.json"), "w"), indent=1, ensure_ascii=False)
    spec = importlib.util.spec_from_file_location("scenes", os.path.join(src, "scenes.py"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return script, mod


def read_wav(path):
    with wave.open(path) as wf:
        return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def write_wav(path, data, sr=SR):
    with wave.open(path, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((np.clip(data, -1, 1) * 32767).astype(np.int16).tobytes())


# ---------------- voice ----------------
def tts_text(narration):
    """The narration as spoken and shown: a space after .!?,;: when a letter follows ("new.Bibi" -> "new. Bibi")."""
    return re.sub(r"([.!?,;:])(?=[A-Za-z])", r"\1 ", narration)


def synthesize(text, voice, rate, mp3, pitch=None):
    """edge-tts -> mp3. -> the voice engine's word timings [(start_s, end_s, word)] in the mp3's time, or None when
    this edge-tts gives none. Failures are raised as 'edge-tts failed: ...'."""
    try:
        import edge_tts
    except ImportError:  # no Python package: the command-line tool, without word timings
        subprocess.run(["edge-tts", "--voice", voice, f"--rate={rate}", *([f"--pitch={pitch}"] if pitch else []),
                        "--text", text, "--write-media", mp3], check=True, capture_output=True)
        return None
    kw = {"rate": rate, **({"pitch": pitch} if pitch else {})}
    if "boundary" in inspect.signature(edge_tts.Communicate).parameters:
        kw["boundary"] = "WordBoundary"  # edge-tts 7+ sends sentence boundaries unless asked (older: words by default)
    words = []

    async def stream():
        with open(mp3, "wb") as f:
            async for chunk in edge_tts.Communicate(text, voice, **kw).stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    start = chunk["offset"] / 1e7  # 100 ns ticks from the start of the mp3
                    words.append((start, start + chunk["duration"] / 1e7, chunk["text"]))
    try:
        asyncio.run(stream())  # (not stream_sync(): that one can hang for good when the stream fails)
    except Exception as e:
        if os.path.exists(mp3):
            os.remove(mp3)
        raise RuntimeError(f"edge-tts failed for {text[:60]!r}: {type(e).__name__}: {e}") from e
    return words or None


def lead_trim(mp3, wav, thr=0.01):
    """Seconds of leading silence the ffmpeg trim cut from the mp3 (moves edge-tts word times onto the clip): the
    first sample above -40 dBFS is the same moment of speech in the decoded mp3 and in the trimmed wav."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp3, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         check=True, capture_output=True).stdout

    def first(a):
        loud = np.flatnonzero(np.abs(a) > thr)
        return int(loud[0]) if len(loud) else 0
    return (first(np.frombuffer(raw, np.int16).astype(np.float32) / 32768) - first(read_wav(wav))) / SR


PITCH_RE = re.compile(r"^[+-]\d{1,3}Hz$")


def voice_pitch(script, sc=None):
    """The narrator's voice pitch ("-6Hz"): scene "voice_pitch", script "voice_pitch", then the legacy "pitch" key, then
    the channel's channels.yaml pitch. Anything that is not an edge-tts pitch (e.g. a story pitch sentence) is ignored."""
    for v in ((sc or {}).get("voice_pitch"), script.get("voice_pitch"), (sc or {}).get("pitch"), script.get("pitch")):
        if isinstance(v, str) and PITCH_RE.match(v.strip()):
            return v.strip()
    try:
        import yaml
        p = yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"].get(script.get("channel", ""), {}).get("pitch")
        return p if isinstance(p, str) and PITCH_RE.match(p) else None
    except Exception:
        return None


PAUSE_DB, PAUSE_KEEP, PAUSE_MAX = -45, 0.35, 0.45   # STORY_ADVENTURE: silences inside a clip over 0.45 s -> 0.35 s


def tighten_clip(wav, words):
    """Shorten every silence inside a voice clip (TTS pauses after "Oh!", "Pop!", "...?") that is longer than PAUSE_MAX
    to PAUSE_KEEP s, and move the word timings with it. -> words (or None)."""
    a = read_wav(wav); hop = SR // 100                                # 10 ms frames
    n = len(a) // hop
    if n < 3:
        return words
    rms = np.sqrt(np.mean(a[:n * hop].reshape(n, hop).astype(np.float64) ** 2, axis=1))
    quiet = rms < 10 ** (PAUSE_DB / 20)
    loud = np.flatnonzero(~quiet)
    if len(loud) < 2:
        return words
    cuts, i = [], int(loud[0])
    while i < loud[-1]:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if (j - i) / 100 > PAUSE_MAX:
                keep = int(PAUSE_KEEP * 100)
                cuts.append((i + keep // 2, j - (keep - keep // 2)))       # remove the middle, keep PAUSE_KEEP s
            i = j
        else:
            i += 1
    if not cuts:
        return words
    parts, prev = [], 0
    for c0, c1 in cuts:
        parts.append(a[prev * hop:c0 * hop]); prev = c1
    parts.append(a[prev * hop:])
    write_wav(wav, np.concatenate(parts))

    def moved(t):
        f, gone = t * 100, 0
        for c0, c1 in cuts:
            if f >= c1:
                gone += c1 - c0
            elif f > c0:
                gone += f - c0
        return round(t - gone / 100, 3)
    return [[moved(s_), moved(e_), w] for s_, e_, w in words] if words else words


def tts(script, work):
    """edge-tts per scene, cached by text+voice+rate; leading/trailing silence trimmed so speech starts at 0.
    The voice engine's word timings are kept next to each clip (s<id>_<key>.words.json, in clip time) for captions."""
    os.makedirs(work, exist_ok=True)
    out = {}
    for sc in script["scenes"]:
        voice = sc.get("voice", script["voice"]); rate = sc.get("rate", script.get("rate", "-3%"))
        pitch = voice_pitch(script, sc)                       # horror: a slower, deeper narrator ("-6Hz")
        text = tts_text(sc["narration"])
        tight = pacing(script)[3] is not None
        key = hashlib.sha1(f"{voice}|{rate}|{text}{'|' + pitch if pitch else ''}{'|tight' if tight else ''}".encode()).hexdigest()[:10]
        wav = os.path.join(work, f"s{sc['id']}_{key}.wav")
        if not os.path.exists(wav):
            mp3, part, wj = wav[:-4] + ".mp3", wav[:-4] + ".part.wav", wav[:-4] + ".words.json"
            if os.path.exists(wj):
                os.remove(wj)
            bounds = synthesize(text, voice, rate, mp3, pitch)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-af",
                            "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,"
                            "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.2,areverse",
                            "-ar", str(SR), "-ac", "1", part], check=True)
            ws = None
            if bounds:
                shift = lead_trim(mp3, part)
                ws = [[round(a - shift, 3), round(b - shift, 3), w] for a, b, w in bounds]
            if tight:
                ws = tighten_clip(part, ws)
            if ws:
                json.dump({"source": "edge_tts", "words": ws}, open(wj, "w"))
            os.replace(part, wav)  # the clip appears only once its word timings are saved
        out[sc["id"]] = wav
    return out


# ---------------- music bed ----------------
MUSIC = {  # style: (notes (midi), beat seconds, decay, harmonic)
    "pluck":   ([60, 64, 67, 64, 65, 69, 67, 64, 62, 65, 69, 65, 64, 67, 72, 67], 0.50, 4.0, 0.30),
    "bouncy":  ([60, 67, 64, 67, 62, 69, 65, 69, 64, 72, 67, 72, 65, 69, 67, 60], 0.36, 6.0, 0.35),
    "lullaby": ([67, 64, 60, 64, 65, 62, 59, 62, 64, 60, 57, 60, 62, 59, 55, 59], 0.85, 1.6, 0.10),
    "nature":  ([62, 66, 69, 66, 64, 67, 71, 67, 62, 69, 74, 69, 64, 67, 71, 74], 0.60, 3.0, 0.20),
    # STORY_ADVENTURE (kids): curious, playful, exciting; a skipping major tune with a soft bass on the beat
    "adventure": ([67, 72, 71, 72, 74, 72, 69, 67, 65, 69, 72, 69, 67, 71, 74, 79], 0.40, 5.0, 0.30),
}


def music_bed(n, total, cfg):
    style = cfg.get("style", "pluck")
    if style == "none" or style not in MUSIC:
        return np.zeros(n, np.float32)
    notes, beat, decay, harm = MUSIC[style]
    beat = cfg.get("beat", beat)
    m = np.zeros(n, np.float32)
    for k in range(int(total / beat)):
        f = 440 * 2 ** ((notes[k % len(notes)] - 69) / 12); st = int(k * beat * SR)
        tt = np.arange(min(int(beat * 2 * SR), n - st)) / SR
        m[st:st + len(tt)] += ((np.sin(2 * np.pi * f * tt) + harm * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * decay)).astype(np.float32)
        if style in ("bouncy", "adventure") and k % 2 == 0:  # soft bass on the beat
            fb = f / 4; m[st:st + len(tt)] += (0.5 * np.sin(2 * np.pi * fb * tt) * np.exp(-tt * 8)).astype(np.float32)
    m *= cfg.get("volume", 0.06) / max(1e-6, np.abs(m).max())
    i = np.arange(n) / SR
    return m * np.minimum(1, np.minimum(i / 1.0, (total - i) / 1.5))


KNOCK_TAPS = (0.45, 0.8, 1.15)    # engine/blender_render.py: when the knock paw hits the door
BRING_WALK = 1.4


def _timed_actions(st):
    a = (st.get("host") or st.get("bibi") or {}).get("action", "idle")
    return [{"action": a, "at": 0.0}] if isinstance(a, str) else \
        [x if isinstance(x, dict) else {"action": x, "at": 0.0} for x in (a or [])]


def prepare_stage(st):
    """Stage details the engine fills in by itself (a copy; the script keeps what was written):
    give / bring: the held thing (story_item place hand) is handed to the friend beside the host: "give_to" points at
    that friend's side (never in front of its face) and starts after the offer (give 0.8 s, bring after the walk);
    kid_door + knock: the door shakes on each knock."""
    from engine import catalog
    st = copy.deepcopy(st)
    acts = _timed_actions(st)
    props = st.get("props") or []
    hand_over = next((a for a in acts if a.get("action") in ("give", "bring")), None)
    if hand_over:
        friend = next((p for p in props if isinstance(p, dict) and (p.get("name") in catalog.CHARACTERS or
                       p.get("name") == "grownup") and isinstance(p.get("dx"), (int, float)) and p.get("move") != "hold_paw"), None)
        held = next((p for p in props if isinstance(p, dict) and p.get("name") == "story_item" and p.get("place") == "hand"
                     and not p.get("give_to")), None)
        if friend and held:
            fdx = float(friend["dx"]); sgn = 1 if fdx > 0 else -1
            at = float(hand_over.get("at", 0.0)) + (0.8 if hand_over["action"] == "give" else BRING_WALK + 0.25)
            held["give_to"] = {"dx": round(fdx - sgn * 0.17, 3), "dy": round(float(friend.get("dy", 0.0) or 0.0) - 0.08, 3),
                               "z": 0.26 if friend.get("name") != "grownup" else 0.45, "at": round(at, 2), "dur": 0.8}
    if any(a.get("action") == "hug" for a in acts):   # hugging a grown-up: she hugs back (arm round the child)
        for p in props:
            if isinstance(p, dict) and p.get("name") == "grownup" and p.get("move") in (None, "idle", "smile", "wave"):
                p["move"] = "hug"
                break
    kn = next((a for a in acts if a.get("action") == "knock"), None)
    if kn:
        for p in props:
            if isinstance(p, dict) and p.get("name") == "kid_door" and "knock_at" not in p:
                p["knock_at"] = float(kn.get("at", 0.0))
    return st


WALK_SHOT_MAX = 3.0   # s: a shot of a walking host is never longer (owner's review): a cut to another framing
CUT_TO = {"wide": "medium", "full": "medium", "medium": "full", "close": "medium", "extreme_close": "medium",
          "over_shoulder": "medium"}


def split_walk_shots(st, dur):
    """A scene where the host walks / runs / hops / tiptoes: every shot longer than WALK_SHOT_MAX s gets a cut in its
    middle to a different framing (the camera follows the walk, so the travel reads in both halves)."""
    acts = {a.get("action") for a in _timed_actions(st)}
    if not acts & {"walk", "run", "hop", "tiptoe"}:
        return st
    st = copy.deepcopy(st)
    cam = st.get("camera") or {}
    shots = [dict(c) for c in (cam if isinstance(cam, list) else [cam]) if isinstance(c, dict)] or [{"shot": "medium"}]
    shots[0]["at"] = 0.0
    out = []
    for i, c in enumerate(shots):
        a = float(c.get("at", 0.0)); b = float(shots[i + 1].get("at", dur)) if i + 1 < len(shots) else dur
        out.append(c)
        k = 1
        while (b - a) / k > WALK_SHOT_MAX:
            k += 1
        for j in range(1, k):
            prev = out[-1].get("shot", "wide")
            out.append({"shot": CUT_TO.get(prev, "medium"), "at": round(a + (b - a) * j / k, 2)})
    st["camera"] = out
    return st


def auto_sfx(sc):
    """The scene's sfx plus the sounds its actions make (unless already listed): a soft knock on each knock tap,
    a giggle for giggle / laugh."""
    out = list(sc.get("sfx") or [])
    names = {(e if isinstance(e, str) else e.get("name")) for e in out}
    for a in _timed_actions(sc.get("stage") or {}):
        at = float(a.get("at", 0.0))
        if a.get("action") == "knock" and "knock_soft" not in names:
            out += [{"name": "knock_soft", "at": round(at + t, 2)} for t in KNOCK_TAPS]
        if a.get("action") in ("giggle", "laugh") and "giggle" not in names:
            out.append({"name": "giggle", "at": round(at + 0.15, 2)})
    return out


def mix_audio(voice, n, total, script, segs):
    """voice + music. Horror (music style "horror"): procedural drone + room tone ducked under the voice, scene SFX,
    then a peak limiter so the mix stays under -1 dBFS (engine/horror_audio.py)."""
    music = script.get("music", {})
    if music.get("style") == "horror":
        from engine import horror_audio as HA
        v = voice * 0.82
        return HA.limit(v + HA.horror_bed(n, total, music, v) + HA.sfx_track(n, script["scenes"], segs),
                        script.get("audio_peak_db", HA.PEAK_DB))
    mix = voice + music_bed(n, total, music)
    scenes = [dict(sc, sfx=auto_sfx(sc)) for sc in script["scenes"]]
    if any(sc.get("sfx") for sc in scenes):   # kids: playful SFX (engine/kids_audio.py), never creepy ones
        from engine import kids_audio as KA
        mix = mix + KA.sfx_track(n, scenes, segs)
        pk = float(np.abs(mix).max())
        if pk > 0.97:
            mix = mix * (0.97 / pk)
    return mix


# ---------------- captions ----------------
def _strength(w):
    """How strong the phrase boundary after word w is: 3 sentence end, 2 ; : -, 1 comma, 0 none."""
    c = w[2][-1] if w[2] else ""
    return 3 if c in ".!?" else 2 if c in ";:—-" else 1 if c == "," else 0


def chunk_words(words, max_words=6, max_chars=36, min_words=2):
    """Caption chunks: 2-6 words broken at natural phrase boundaries (sentence ends, then commas), never one word on
    its own ("Tug, tug!" not "Tug," + "tug!"); a long clause is split into balanced halves."""
    words = list(words)
    if len(words) <= min_words:
        return [words] if words else []
    clauses, cur = [], []
    for w in words:
        cur.append(w)
        if _strength(w) >= 1:
            clauses.append(cur); cur = []
    if cur:
        clauses.append(cur)
    pieces = []
    for c in clauses:
        n, chars = len(c), len(" ".join(x[2] for x in c))
        k = max(math.ceil(n / max_words), math.ceil(chars / max_chars), 1)
        k = min(k, max(1, n // min_words))
        sizes = [n // k + (1 if i < n % k else 0) for i in range(k)]
        i = 0
        for z in sizes:
            pieces.append(c[i:i + z]); i += z
    for _ in range(4 * len(pieces)):   # fold every short piece into a neighbour (or borrow a word from it)
        short = [i for i, p_ in enumerate(pieces) if len(p_) < min_words]
        if not short or len(pieces) == 1:
            break
        j = short[0]
        cand = []
        if j > 0:
            cand.append((_strength(pieces[j - 1][-1]), j - 1))
        if j + 1 < len(pieces):
            cand.append((_strength(pieces[j][-1]), j + 1))
        cand.sort()
        _, nb = cand[0]
        a, b = (nb, j) if nb < j else (j, nb)
        if len(pieces[a]) + len(pieces[b]) <= max_words:
            pieces[a:b + 1] = [pieces[a] + pieces[b]]
        elif nb < j:
            pieces[j] = [pieces[nb][-1]] + pieces[j]; pieces[nb] = pieces[nb][:-1]
        else:
            pieces[j] = pieces[j] + [pieces[nb][0]]; pieces[nb] = pieces[nb][1:]
    pieces = [p_ for p_ in pieces if p_]
    return _no_weak_ends(pieces, max_words, min_words)


# a caption phrase never ends on one of these ("Surprise! A little puppy named | Biscuit trots in." reads broken)
WEAK_END = {"a", "an", "the", "this", "that", "these", "those", "my", "your", "his", "her", "its", "our", "their",
            "is", "are", "was", "were", "be", "am", "has", "have", "had", "do", "does", "did", "can", "will", "would",
            "named", "called", "and", "or", "but", "so", "to", "of", "in", "on", "at", "by", "for", "with", "from",
            "into", "onto", "under", "behind", "inside", "over", "up", "very", "too", "little", "big", "some", "no",
            "not", "if", "as", "than", "who", "what", "where", "which", "here", "there", "it's", "let's", "just"}


def _weak(w):
    return _strength(w) == 0 and re.sub(r"[^a-z']", "", w[2].lower()) in WEAK_END


def _no_weak_ends(pieces, max_words=6, min_words=2):
    """Move each break that falls after a small word: the small words go on to the next phrase, or the next words
    come back to this one, whichever keeps both phrases 2-6 words; else the two merge (<= 6 words)."""
    for _ in range(3 * len(pieces) + 3):
        bad = next((i for i in range(len(pieces) - 1) if pieces[i] and _weak(pieces[i][-1])), None)
        if bad is None:
            break
        a, b = pieces[bad], pieces[bad + 1]
        k = len(a)
        while k > 0 and _weak(a[k - 1]):
            k -= 1
        if k >= min_words and len(b) + len(a) - k <= max_words:
            pieces[bad], pieces[bad + 1] = a[:k], a[k:] + b
            continue
        j = 1
        while j < len(b) and _weak(b[j - 1]):
            j += 1
        if len(a) + j <= max_words and (len(b) - j >= min_words or len(b) == j):
            pieces[bad], pieces[bad + 1] = a + b[:j], b[j:]
            pieces = [p_ for p_ in pieces if p_]
            continue
        if len(a) + len(b) <= max_words:
            pieces[bad:bad + 2] = [a + b]
            continue
        break
    return [p_ for p_ in pieces if p_]


CAPTION_SCALE = {"v": None}   # one caption size for the whole video (make_cues sets it)
CAPTION_SIZE = 0.8            # 9:16: every cue at this size (a 2-6 word phrase fits; a longer one is split, not shrunk)


def caption_scale_for(words):
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    full = " ".join(w[2] for w in words)
    for sc in (1.0, 0.9, 0.8, 0.7, 0.62):
        f = font(46 * K * sc / SS)
        if d.textlength(full, font=f) + 60 * K * sc <= (SAFE[2] - SAFE[0]) or not PORTRAIT:
            return sc
    return 0.62


def transcribe(wav_voice, work, segs, prompt):
    """faster-whisper words of the voice track, each snapped into its scene's voice window -> [[start, end, word, id]].
    Cached in .work/whisper_words.json by voice track + scene layout + prompt: a rebuild with the same voice skips it."""
    key = hashlib.sha1(open(wav_voice, "rb").read() + json.dumps([segs, prompt], sort_keys=True).encode()).hexdigest()
    cache = os.path.join(work, "whisper_words.json")
    if os.path.exists(cache):
        c = json.load(open(cache))
        if c.get("key") == key:
            return c["words"]
    from faster_whisper import WhisperModel
    wav16 = os.path.join(work, "voice16k.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav_voice, "-ar", "16000", "-ac", "1", wav16], check=True)
    model = WhisperModel("small.en", device="cpu", compute_type="int8")
    res, _ = model.transcribe(read_wav(wav16), word_timestamps=True, beam_size=5, language="en", initial_prompt=prompt)
    words = [(w.start, w.end, w.word.strip()) for seg in res for w in seg.words if w.word.strip()]
    # snap every word into the voice window of its scene (whisper drifts into silent gaps)
    snapped, seen = [], set()
    for st, en, txt in words:
        mid = (st + en) / 2
        g = min(segs, key=lambda s: 0 if s["vstart"] <= mid <= s["vend"] else min(abs(mid - s["vstart"]), abs(mid - s["vend"])))
        st2 = min(max(st, g["vstart"]), g["vend"] - 0.05); en2 = max(min(en, g["vend"]), st2 + 0.05)
        if g["id"] not in seen:  # clips are trimmed, so each scene's speech starts exactly at vstart
            seen.add(g["id"])
            if st2 - g["vstart"] < 0.6: st2 = g["vstart"]
        snapped.append([st2, en2, txt, g["id"]])
    json.dump({"key": key, "words": snapped}, open(cache, "w"))
    return snapped


# ---------------- caption timing: the TEXT is always the script's, only the TIMING is measured ----------------
SPEECH_DB = -35   # a 20 ms frame louder than this is speech (the review's caption-sync measure too)
MIN_WORD = 0.06   # s: shortest caption word


def norm_word(s):
    """Letters and digits only, lower case: "Bibi's" -> "bibis", "Bye-bye!" -> "byebye"."""
    return "".join(ch for ch in unicodedata.normalize("NFKD", s.lower()) if ch.isalnum())


def script_words(narration):
    """The narration's words as shown on screen (punctuation and capitals kept). A token without letters or digits
    ("—") rides along with its neighbour."""
    out = []
    for tok in tts_text(narration).split():
        if out and (not norm_word(tok) or not norm_word(out[-1])):
            out[-1] += " " + tok
        else:
            out.append(tok)
    return out


def align(words, timed, min_share=0.5):
    """Match script words to timed words [(start, end, text)] letter by letter (difflib on the normalized letters, so
    a word that the voice engine or Whisper splits or joins differently still matches).
    -> [(start, end) or None] per script word; a word counts as found when half of its letters matched."""
    s_chars, s_owner, t_chars, t_owner = [], [], [], []
    for i, w in enumerate(words):
        for ch in norm_word(w):
            s_chars.append(ch); s_owner.append(i)
    for j, (_, _, w) in enumerate(timed):
        for ch in norm_word(w):
            t_chars.append(ch); t_owner.append(j)
    hits, got = [set() for _ in words], [0] * len(words)
    for a, b, size in difflib.SequenceMatcher(None, "".join(s_chars), "".join(t_chars), autojunk=False).get_matching_blocks():
        for k in range(size):
            hits[s_owner[a + k]].add(t_owner[b + k]); got[s_owner[a + k]] += 1
    return [(min(timed[j][0] for j in h), max(timed[j][1] for j in h))
            if h and got[i] >= min_share * len(norm_word(w)) else None for i, (w, h) in enumerate(zip(words, hits))]


PAUSE = 0.25      # s of quiet before a new sentence


def spread(words, left, right, loud, before):
    """[start, end] for a run of words without measured times between left and right: shared by word length over
    the frames where the voice is speaking (pauses skipped); words that start a sentence go where the speech resumes
    after the longest pauses, when there are enough of them. loud: times of speech frames; before: the word before."""
    n = len(words)
    v = loud[(loud >= left) & (loud < right)] if loud is not None else np.empty(0)
    ends = lambda w: w.rstrip("\"')]”’").endswith((".", "!", "?"))
    starts = [k for k in range(n) if ends(words[k - 1] if k else before)]
    anchors = {}
    if starts and len(v):
        gaps = sorted(zip(np.diff(v, prepend=left), v), reverse=True)[:len(starts)]
        if len(gaps) == len(starts) and gaps[-1][0] >= PAUSE:
            anchors = dict(zip(starts, sorted(t for _, t in gaps)))
    out, cuts = [], sorted(anchors)
    for a, b in zip([0] + cuts, cuts + [n]):
        if a == b:
            continue
        t0, t1 = anchors.get(a, left), anchors.get(b, right)
        f = v[(v >= t0) & (v < t1)]
        w = [len(norm_word(x)) + 1 for x in words[a:b]]
        c = np.concatenate(([0.0], np.cumsum(w))) / sum(w)
        if len(f) >= b - a:  # speaking time
            st, last = [float(f[min(int(c[k] * len(f)), len(f) - 1)]) for k in range(b - a)], float(f[-1]) + 0.02
        else:                # no speech frames to go by: plain time
            st, last = [t0 + c[k] * (t1 - t0) for k in range(b - a)], t1
        out += [[st[k], st[k + 1] if k + 1 < b - a else last] for k in range(b - a)]
    return out


def fill_times(words, matched, on, off, first_at_onset, cap=False, loud=None):
    """[start, end] for every script word: matched words keep their times (inside the speech span on..off); each run
    of unmatched words is spread over the speech between its matched neighbours (or the speech start/end): spread().
    first_at_onset: the first word starts at the speech onset (clips are trimmed, so speech starts there).
    cap: a matched word lasts at most 0.35 s + 0.09 s per letter (Whisper can stretch a word over speech it missed)."""
    times = []
    for w, m in zip(words, matched):
        if m is None:
            times.append(None); continue
        a, b = min(max(m[0], on), off), min(max(m[1], on), off)
        times.append([a, min(b, a + 0.35 + 0.09 * len(norm_word(w))) if cap else b])
    if first_at_onset and times and times[0]:
        times[0][0] = on
    i, n = 0, len(times)
    while i < n:
        if times[i] is not None:
            i += 1; continue
        j = i
        while j < n and times[j] is None:
            j += 1
        left = times[i - 1][1] if i else on
        right = max(left, times[j][0] if j < n else off)
        times[i:j] = spread(words[i:j], left, right, loud, words[i - 1] if i else "")
        i = j
    for k in range(1, n):  # starts always move forward
        times[k][0] = max(times[k][0], times[k - 1][0] + MIN_WORD / 2)
    if n and times[-1][0] > off:  # squeezed past the end of the speech: spread everything instead
        return fill_times(words, [None] * n, on, off, True, loud=loud) if any(matched) else times
    for t in times:
        t[1] = max(t[1], t[0] + MIN_WORD)
    return times


def rms_frames(voice, hop=960):
    """RMS of the voice track per 20 ms, centred windows (== np.convolve(x**2, ones(hop)/hop, "same")[::hop])."""
    x = np.asarray(voice, np.float64) ** 2
    c = np.concatenate(([0.0], np.cumsum(x)))
    i = np.arange(0, len(x), hop)
    return np.sqrt(np.maximum(c[np.minimum(i + hop // 2, len(x))] - c[np.maximum(i - hop // 2, 0)], 0) / hop)


def loud_frames(rms, t0, t1):
    """Times (s) of the 20 ms frames between t0 and t1 whose RMS is above SPEECH_DB: when the voice is speaking."""
    i0, i1 = int(t0 * 50), min(int(t1 * 50), len(rms))
    return (i0 + np.flatnonzero(rms[i0:i1] > 10 ** (SPEECH_DB / 20))) / 50 if i1 > i0 else np.empty(0)


def speech_span(rms, t0, t1):
    """(first, last) speech frame (s) between t0 and t1, or None if it is all quiet."""
    loud = loud_frames(rms, t0, t1)
    return (float(loud[0]), float(loud[-1])) if len(loud) else None


def time_captions(script, clips, segs, rms, whisper):
    """Caption words of every scene = its narration's words, timed by (a) the voice engine's own word timings
    ("edge_tts"), else (b) Whisper's words aligned to the script, words it missed interpolated ("whisper_aligned"),
    else (c) spread evenly (by word length) over the scene's speech ("even"). Gaps are filled by spread().
    -> ([[start, end, word, scene id], ...], {scene id: {"method", "words", "timed"}})"""
    out, info = [], {}
    for sc, s in zip(script["scenes"], segs):
        words = script_words(sc["narration"])
        loud = loud_frames(rms, s["start"], s["start"] + s["dur"])
        on, off = (float(loud[0]), float(loud[-1])) if len(loud) else (s["vstart"], s["vend"])
        times = None
        wj = clips[sc["id"]][:-4] + ".words.json"
        if words and os.path.exists(wj):
            raw = json.load(open(wj))["words"]
            # the voice engine marks each word ~0.1 s before it is audible (and the mp3 adds a little delay): shift the
            # clip's words so its first word starts where the speech is measured to start (at most 0.3 s)
            lag = min(max(on - (s["vstart"] + raw[0][0]), 0.0), 0.3)
            m = align(words, [(s["vstart"] + a + lag, s["vstart"] + b + lag, w) for a, b, w in raw])
            t = fill_times(words, m, on, off, first_at_onset=False, loud=loud)
            if sum(x is not None for x in m) >= 0.6 * len(words) and abs(t[0][0] - on) <= 0.25:
                times, method, found = t, "edge_tts", m
        if times is None and words and whisper:
            m = align(words, [(a, b, x) for a, b, x, g in whisper if g == sc["id"]])
            if any(m):
                times, method, found = fill_times(words, m, on, off, True, cap=True, loud=loud), "whisper_aligned", m
        if times is None:
            found = [None] * len(words)
            times, method = fill_times(words, found, on, off, first_at_onset=True, loud=loud), "even"
        out += [[round(a, 3), round(b, 3), w, sc["id"]] for (a, b), w in zip(times, words)]
        info[str(sc["id"])] = {"method": method, "words": len(words), "timed": sum(x is not None for x in found)}
    return out, info


def make_cues(snapped, segs, total):
    chunks = []
    for s in segs:  # never let a caption span two scenes
        chunks += chunk_words([(a, b, c) for a, b, c, g in snapped if g == s["id"]])
    end_of = {}
    for s in segs:
        for a, b, c, g in snapped:
            if g == s["id"]: end_of[(a, c)] = s["start"] + s["dur"]
    # one caption size for the whole video: a phrase too long for the normal size is split at its best break
    # instead of being shrunk, so every cue keeps the same font size
    if PORTRAIT:
        out = []
        stack = list(chunks)
        while stack:
            x = stack.pop(0)
            if caption_scale_for(x) < CAPTION_SIZE and len(x) >= 4:
                k = max(range(2, len(x) - 1), key=lambda i: (_strength(x[i - 1]), not _weak(x[i - 1]), -abs(i - len(x) / 2)))
                stack[:0] = [x[:k], x[k:]]
            else:
                out.append(x)
        chunks = out
    CAPTION_SCALE["v"] = min([CAPTION_SIZE] + [caption_scale_for(c) for c in chunks]) if PORTRAIT else None
    cues = []
    for ci, c in enumerate(chunks):
        st, en = c[0][0], c[-1][1]
        nxt = chunks[ci + 1][0][0] if ci + 1 < len(chunks) else total
        cues.append((st, min(en + 0.35, nxt, end_of[(c[0][0], c[0][2])] - 0.05), c))
    return cues


def write_srt(path, cues):
    def ts(x):
        ms = int(round(x * 1000)); return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"
    with open(path, "w") as f:
        for k, (st, en, c) in enumerate(cues, 1):
            f.write(f"{k}\n{ts(st)} --> {ts(en)}\n{' '.join(w[2] for w in c)}\n\n")


CAPTION_Y = {}   # cue start (s) -> y0 chosen to keep the caption off every face (9:16; set by place_text)
BUBBLE_AT = {}   # scene id -> (x 0..1, y0 px) or None (dropped: it would cover a face)


def caption_box(words, y=None):
    """-> (font, scale, [x0, y0, x1, y1]) of a caption cue. 16:9: bottom centre. 9:16: centred in the safe zone at
    ~68 % height (above YouTube's bottom 20 %; lower when a face is there), shrunk to fit the safe width."""
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    full = " ".join(w[2] for w in words)
    sc = CAPTION_SCALE["v"] or caption_scale_for(words)
    f = font(46 * K * sc / SS); bw = d.textlength(full, font=f) + 60 * K * sc
    bh = 82 * K * sc
    if PORTRAIT:
        x0 = (SAFE[0] + SAFE[2] - bw) / 2
        y0 = y if y is not None else CAPTION_Y.get(round(words[0][0], 3), OUT_H * 0.68)
    else:
        x0 = (OUT_W - bw) / 2; y0 = 618 * K
    return f, sc, [x0, y0, x0 + bw, y0 + bh]


def draw_caption(img, words, t, accent=(235, 80, 120)):
    d = ImageDraw.Draw(img)   # img is OUT_W x OUT_H here; layout in 1280x720 units * K
    f, sc, (x0, y0, x1, y1) = caption_box(words)
    d.rounded_rectangle([x0, y0, x1, y1], radius=int(28 * K * sc), fill=(255, 255, 255), outline=INK,
                        width=int(round(4 * K)))
    x = x0 + 30 * K * sc
    for k, (s, e, txt) in enumerate(words):
        nxt = words[k + 1][0] if k + 1 < len(words) else e + 0.3
        on = s <= t < max(e, min(nxt, e + 0.3)) and (k + 1 == len(words) or t < nxt)
        d.text((x, y0 + 14 * K * sc), txt, font=f, fill=accent if on else INK)
        x += d.textlength(txt + " ", font=f)


# ---------------- on-screen text: hook title (top third, from frame 0) + speech bubbles (docs/style-guide.md) -------
HOOK_SECONDS = 2.6      # the hook title stays this long (it is on screen from the very first frame)
NO_DIP_BEFORE = 3.2     # no transition (dip) before this time: straight cuts while the hook title is up


def _wrap(d, text, f, max_w):
    lines, cur = [], ""
    for w in text.split():
        if cur and d.textlength(cur + " " + w, font=f) > max_w:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + ([cur] if cur else [])


def hook_box(text):
    """-> (lines, font px, box [x0, y0, x1, y1] in output px). Big bold text, always inside the top third (9:16: and
    inside the safe zone, under YouTube's top bar, left of its buttons)."""
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    top = SAFE[1] if PORTRAIT else 34 * K
    max_w = (SAFE[2] - SAFE[0]) - 72 * K if PORTRAIT else OUT_W * 0.84
    cx = (SAFE[0] + SAFE[2]) / 2 if PORTRAIT else OUT_W / 2
    for px in (int(84 * K), int(72 * K), int(62 * K), int(54 * K), int(48 * K), int(42 * K)):   # biggest that fits
        f = font(px / SS); lines = _wrap(d, text, f, max_w)
        if len(lines) <= (3 if PORTRAIT else 2) and top + px * 1.12 * len(lines) + 34 * K <= OUT_H / 3 - 4 \
                and max(d.textlength(l, font=f) for l in lines) <= max_w:
            break
    lines = lines[:3 if PORTRAIT else 2]
    tw = max(d.textlength(l, font=f) for l in lines)
    lh = px * 1.12
    x0, y0 = cx - tw / 2 - 36 * K, top
    return lines, px, [x0, y0, x0 + tw + 72 * K, y0 + lh * len(lines) + 34 * K]


def draw_hook(img, text, t, accent):
    """The hook title in the top third: fully visible from frame 0, gentle wobble, slides up and away at the end."""
    lines, px, (x0, y0, x1, y1) = hook_box(text)
    out = max(0.0, t - (HOOK_SECONDS - 0.35)) / 0.35            # 0..1 while leaving
    dy = -(y1 + 10) * out * out
    d = ImageDraw.Draw(img); f = font(px / SS)
    d.rounded_rectangle([x0, y0 + dy, x1, y1 + dy], radius=int(30 * K), fill=(255, 255, 255), outline=INK, width=int(round(5 * K)))
    d.rounded_rectangle([x0, y1 + dy - 10 * K, x1, y1 + dy], radius=int(6 * K), fill=accent)
    y = y0 + 14 * K + dy
    for ln in lines:
        d.text(((x0 + x1) / 2, y), ln, font=f, fill=INK, anchor="mt"); y += px * 1.12


def bubble_box(text, x=0.72, k=1.0, y0=None):
    """-> (font, cx, cy, w, h) of a speech bubble at full size k=1 (9:16: inside the safe zone, upper half; y0 = the
    top edge chosen by place_text so it never covers a face)."""
    d = ImageDraw.Draw(Image.new("RGB", (8, 8))); px = int((40 if PORTRAIT else 50) * K); f = font(px / SS)
    tw = d.textlength(text, font=f); w, h = (tw + 60 * K) * (0.7 + 0.3 * k), (px + 40 * K) * (0.7 + 0.3 * k)
    if PORTRAIT:   # top of the safe zone (the hook title's place, gone by then), above the host's head
        cx = min(max(x * OUT_W, SAFE[0] + w / 2 + 4), SAFE[2] - w / 2 - 4)
        cy = (y0 if y0 is not None else SAFE[1] + 30) + (px + 40 * K) / 2
    else:
        cx = min(max(x * OUT_W, w / 2 + 20 * K), OUT_W - w / 2 - 20 * K); cy = 270 * K
    return f, cx, cy, w, h


def draw_bubble(img, text, lt, dur, x=0.72, y0=None):
    """A speech bubble (<= 5 words) in the upper part of the frame, x = 0..1 of the width; pops in at 0.3 s."""
    if lt < 0.3 or lt > dur - 0.25:
        return
    k = min(1.0, (lt - 0.3) / 0.2); k = k * k * (3 - 2 * k)
    d = ImageDraw.Draw(img)
    f, cx, cy, w, h = bubble_box(text, x, k, y0)
    d.polygon([(cx - 30 * K, cy + h / 2 - 4), (cx + 6 * K, cy + h / 2 - 4), (cx - 50 * K, cy + h / 2 + 46 * K)], fill=INK)
    d.polygon([(cx - 24 * K, cy + h / 2 - 8), (cx + 0 * K, cy + h / 2 - 8), (cx - 42 * K, cy + h / 2 + 34 * K)], fill=(255, 255, 255))
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=int(h / 2), fill=(255, 255, 255),
                        outline=INK, width=int(round(4 * K)))
    if k >= 1.0:
        d.text((cx, cy), text, font=f, fill=INK, anchor="mm")


def write_overlays(video_dir, script, segs, cues=()):
    """.work/overlays.json: what text the build put on screen, where and when (the review checks the hook title and,
    in a 9:16 Short, that every text box stays in the safe zone)."""
    r = lambda b: [round(v, 1) for v in b]
    ov = {"frame_w": OUT_W, "frame_h": OUT_H, "safe": list(SAFE), "hook": None, "bubbles": [], "captions": [],
          "countdowns": []}
    if (script.get("hook_title") or "").strip():
        _, px, box = hook_box(script["hook_title"].strip())
        ov["hook"] = dict(text=script["hook_title"].strip(), start=0.0, end=HOOK_SECONDS, box=r(box), frame_h=OUT_H)
    for sc, s in zip(script["scenes"], segs):
        if sc.get("bubble"):
            at = BUBBLE_AT.get(sc["id"], (float(sc.get("bubble_x", 0.72)), None)) if PORTRAIT else (float(sc.get("bubble_x", 0.72)), None)
            if at is None:
                ov.setdefault("bubbles_dropped", []).append(dict(id=sc["id"], text=sc["bubble"], why="would cover a face"))
                continue
            _, cx, cy, w, h = bubble_box(str(sc["bubble"]), at[0], 1.0, at[1])
            ov["bubbles"].append(dict(id=sc["id"], text=sc["bubble"], start=round(s["start"] + 0.3, 2),
                                      end=round(s["start"] + s["dur"] - 0.25, 2),
                                      box=r([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2 + 46 * K])))
    for st, en, c in cues:
        ov["captions"].append(dict(start=round(st, 2), end=round(en, 2), text=" ".join(w[2] for w in c),
                                   words=len(c), box=r(caption_box(c)[2])))
    for b in countdown_boxes(script, segs):
        ov["countdowns"].append(dict(box=r(b)))
    json.dump(ov, open(os.path.join(video_dir, ".work", "overlays.json"), "w"), indent=1)
    return ov



def framing_timeline(video_dir, segs, src):
    """.work/framing.json: every 3D scene's measured subject + face boxes (output px, absolute seconds), from the
    framing.json Blender wrote next to its frames (engine/blender_render.py)."""
    out = {"frame_w": OUT_W, "frame_h": OUT_H, "scenes": {}}
    for s in segs:
        info = src.get(s["id"])
        fp = os.path.join(info[1], "framing.json") if info and info[0] == "blender" else None
        if not fp or not os.path.exists(fp):
            continue
        fj = json.load(open(fp))
        px = lambda b: [round(b[0] * OUT_W, 1), round((1 - b[3]) * OUT_H, 1), round(b[2] * OUT_W, 1), round((1 - b[1]) * OUT_H, 1)] if b else None
        rows = [dict(t=round(s["start"] + (r["f"] - 1) / FPS, 3),
                     subjects=[dict(label=x["label"], kind=x["kind"], box=px(x["box"]), face=px(x.get("face")),
                                   hidden=bool(x.get("hidden")))
                               for x in r["subjects"]]) for r in fj["frames"]]
        out["scenes"][str(s["id"])] = dict(start=round(s["start"], 3), dur=round(s["dur"], 3), shots=fj.get("shots", []), rows=rows)
    json.dump(out, open(os.path.join(video_dir, ".work", "framing.json"), "w"))
    return out


def _faces(fr, sid, t0, t1):
    sc = fr["scenes"].get(str(sid))
    if not sc:
        return []
    return [x["face"] for r in sc["rows"] if t0 - 0.13 <= r["t"] <= t1 + 0.13 for x in r["subjects"] if x.get("face")]


def _hits(box, faces, pad=8):
    x0, y0, x1, y1 = box
    return sum(1 for f in faces if x0 - pad < f[2] and f[0] < x1 + pad and y0 - pad < f[3] and f[1] < y1 + pad)


def place_text(script, segs, cues, fr):
    """9:16: keep every caption and speech bubble off the faces measured in the 3D frames. Captions try 68 %, then
    lower (71 %, 73 %), then higher (62 %, 56 %, 50 %, 44 %); a bubble tries the top-right, top-left, top-centre, then just above the captions; a bubble
    that fits nowhere is dropped (it is optional) and the narration carries the line."""
    CAPTION_Y.clear(); BUBBLE_AT.clear()
    if not PORTRAIT or not fr or not fr.get("scenes"):
        return
    sid_at = lambda t: next((s["id"] for s in segs if s["start"] <= t < s["start"] + s["dur"]), segs[-1]["id"])
    bh = 82 * K
    for st, en, c in cues:
        faces = _faces(fr, sid_at(st), st, en)
        best = None
        # the usual line first, then lower, then higher (small friends' faces sit low in a 9:16 frame)
        for y in (OUT_H * 0.68, OUT_H * 0.71, SAFE[3] - bh - 2, OUT_H * 0.62, OUT_H * 0.56, OUT_H * 0.50, OUT_H * 0.44):
            n = _hits(caption_box(c, y)[2], faces)
            if best is None or n < best[0]:
                best = (n, y)
            if n == 0:
                break
        CAPTION_Y[round(c[0][0], 3)] = best[1]
    for sc, s in zip(script["scenes"], segs):
        if not sc.get("bubble"):
            continue
        faces = _faces(fr, s["id"], s["start"] + 0.3, s["start"] + s["dur"])
        x_pref = float(sc.get("bubble_x", 0.72))
        BUBBLE_AT[sc["id"]] = None
        for x, y0 in ((x_pref, None), (0.28, None), (0.5, None), (x_pref, OUT_H * 0.52), (0.28, OUT_H * 0.52)):
            _, cx, cy, w, h = bubble_box(str(sc["bubble"]), x, 1.0, y0)
            if _hits([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2 + 46 * K], faces) == 0:
                BUBBLE_AT[sc["id"]] = (x, y0); break


# ---------------- frames ----------------
FRAME_X = {}   # scene id -> 2D crop centre (0..1) for 9:16 Shorts: script scene "frame_x", default 0.5


def frame(scenes_mod, sid, lt, dur):
    return fit_frame(scenes_mod.scene(sid, lt, dur), FRAME_X.get(sid, 0.5))


# ---------------- optional Blender renderer (2D stays the default) ----------------
BLENDER_BIN = os.environ.get("BLENDER_BIN", "/Applications/Blender.app/Contents/MacOS/Blender")
BLENDER_PY = os.path.join(ROOT, "engine", "blender_render.py")
# EEVEE render samples per frame: the one default for every Blender render (sent as scene.json "samples"; part of the
# frame cache key). 8 (was 16) renders faster at the same 1920x1080. Override with env BLENDER_SAMPLES, e.g. 16.
BLENDER_SAMPLES = max(1, int(os.environ.get("BLENDER_SAMPLES", "8")))


def _fingerprint(paths):
    h = hashlib.sha1()
    for pth in paths:
        st = os.stat(pth); h.update(f"{pth}|{st.st_size}|{st.st_mtime_ns}".encode())
    return h.hexdigest()


def host_of(script):
    """3D host for a video: script.json "host", else the channel's host module from channels.yaml, else bibi."""
    if script.get("host"):
        return script["host"]
    try:
        import yaml
        ch = yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"].get(script.get("channel", ""), {})
        return ch.get("host", {}).get("module", "bibi")
    except Exception:
        return "bibi"


LESSON_ITEM = {"v": None}   # the script's lesson_item (set by build() before the scenes render)


_ADDON_SRC = {}


def _addons_used(stage):
    """engine/addons/3d/*.py files a scene's render can depend on: add-ons named in its stage (prop names, actions)
    and the add-ons those name in turn. blender_render.py runs an add-on only when a stage names it
    (PROPS[spec["name"]], ADDON_ACTIONS[action]), so any other add-on cannot change this scene's frames."""
    files = {os.path.basename(f)[:-3]: f for f in glob.glob(os.path.join(ROOT, "engine", "addons", "3d", "*.py"))
             if not os.path.basename(f).startswith("_")}
    def src(f):
        if f not in _ADDON_SRC:
            _ADDON_SRC[f] = open(f, encoding="utf-8", errors="ignore").read()
        return _ADDON_SRC[f]
    def named(text):
        words = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text))
        return {n for n in files if n in words}
    todo = named(json.dumps(stage))
    seen = set()
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n); todo |= named(src(files[n])) - seen
    return [files[n] for n in sorted(seen)]


def blender_frames(video_dir, sc, dur, frames=None, host="bibi", hook_s=0.0, precheck_only=False):
    """Render one scene's `stage` block with headless Blender into .work/blender/ (cached by content).
    Returns the frame folder; raises on any failure so the caller can fall back to 2D."""
    st = sc.get("stage")
    if not st:
        raise RuntimeError("scene has no 'stage' block")
    st = split_walk_shots(prepare_stage(st), dur)
    set_file = os.path.join(ROOT, "assets", "blender", "sets", f"{st.get('set')}.blend")
    if not os.path.exists(set_file):
        raise RuntimeError(f"no Blender set '{st.get('set')}'")
    host_blend = os.path.join(ROOT, "assets", "blender", f"{host}.blend")
    if not os.path.exists(host_blend):
        raise RuntimeError(f"no 3D host '{host}' ({os.path.relpath(host_blend, ROOT)} missing)")
    data = dict(id=sc["id"], duration=round(dur, 4), fps=FPS, width=OUT_W, height=OUT_H, samples=BLENDER_SAMPLES, stage=st)
    if OUT_H > OUT_W:      # 9:16 Short: Blender frames the shots for vertical (engine/blender_render.py PORTRAIT_ZOOM)
        data["portrait"] = True
        from engine import catalog   # who/what must be fully in frame (show, don't tell); framing.json comes back
        data["subjects"] = catalog.framed_subjects(st, sc.get("shows"))
        if LESSON_ITEM.get("v"):    # kids-education: shots of the lesson item keep a normal lens (no stretched shapes)
            data["lesson_item"] = LESSON_ITEM["v"]
        if hook_s > 0.05:   # scene 1 under the hook title: Blender keeps the heads below it
            data["hook_s"] = round(hook_s, 2)
    if host != "bibi":  # keeps Bibi cache keys as before
        data["host"] = host
    if frames:
        data["frames"] = frames
    deps = [BLENDER_PY, os.path.join(ROOT, "assets", "blender", "scripts", "common.py"), set_file, host_blend]
    deps += _addons_used(st)   # only the add-ons this scene uses: a fix round editing another add-on keeps its frames
    key = hashlib.sha1((json.dumps(data, sort_keys=True) + _fingerprint(deps)).encode()).hexdigest()[:12]
    out = os.path.join(video_dir, ".work", "blender", f"s{sc['id']}_{key}")
    if os.path.exists(os.path.join(out, "done.json")):
        return out
    os.makedirs(out, exist_ok=True)
    sj = os.path.join(out, "scene.json")
    n = len(frames) if frames else int(round(dur * FPS))
    cmd = [BLENDER_BIN, "-b", "--factory-startup", set_file, "-P", BLENDER_PY, "--", "--scene", sj, "--out", out]
    # staging precheck (Shorts): Blender measures, before rendering, that every required character is >= 70 % visible,
    # every required thing in frame and uncovered and the acting paw in frame and in reach; on a failure it stops with a
    # staging fix, which is applied here and the scene runs again (max PRECHECK_ROUNDS). The cache key stays the
    # script's own staging, so the next build reuses the fixed render. precheck_log.json keeps every round.
    stage, rounds, logs = copy.deepcopy(data["stage"]), [], []
    pp = os.path.join(out, "precheck.json")
    sp_ = os.path.join(out, "staged.json")        # the staging pass (--staging) already found a stage that passes
    if not precheck_only and os.path.exists(sp_):
        try:
            sd = json.load(open(sp_))
            if sd.get("passed"):
                stage = sd["stage"]; rounds = list(sd.get("rounds") or [])
        except (OSError, ValueError):
            pass
    for rnd in range(PRECHECK_ROUNDS + 1):
        if os.path.exists(pp):
            os.remove(pp)
        json.dump(dict(data, stage=stage, precheck_round=rnd, **({"precheck_only": True} if precheck_only else {})),
                  open(sj, "w"), indent=1)
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=90 + 4 * n)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise RuntimeError(f"blender did not run: {e}")
        logs.append(r.stdout + r.stderr)
        open(os.path.join(out, "blender.log"), "w").write("\n\n===== next round =====\n\n".join(logs))
        pre = json.load(open(pp)) if os.path.exists(pp) else None
        if pre:
            rounds.append(dict(round=rnd, ok=pre.get("ok"), problems=pre.get("problems"), fix=pre.get("fix"),
                               checks=pre.get("checks")))
        done = r.returncode == 0 and (os.path.exists(os.path.join(out, "done.json")) or
                                      (precheck_only and "STAGING_OK" in r.stdout))
        if rounds:
            fixed_ = bool(done) and any(not r_.get("ok") for r_ in rounds)   # a reused passing stage is not a "fix"
            json.dump(dict(scene=sc["id"], rounds=rounds, passed=bool(done), fixed=fixed_,
                           stage=stage if stage != data["stage"] else None),
                      open(os.path.join(out, "precheck_log.json"), "w"), indent=1)
        if done and precheck_only:
            json.dump(dict(passed=True, stage=stage, rounds=rounds), open(sp_, "w"), indent=1)
        if done:
            if any(not r_.get("ok") for r_ in rounds):
                print(f"[precheck] scene {sc['id']}: staging fixed before the render ({'; '.join(rounds[0]['problems'])[:160]})", flush=True)
            return out
        same = lambda r_: [re.sub(r"\d+", "#", x) for x in (r_.get("problems") or [])]
        stuck = len(rounds) >= 3 and same(rounds[-1]) == same(rounds[-2]) == same(rounds[-3])   # moving did not help
        if r.returncode == 0 and pre and not pre.get("ok") and pre.get("fix") and rnd < PRECHECK_ROUNDS and not stuck:
            stage = apply_staging_fix(stage, pre["fix"])
            continue
        if pre and not pre.get("ok"):          # moving did not help or no fix left: say what is wrong, not "exit 0"
            raise RuntimeError("staging precheck failed: " + "; ".join(pre.get("problems") or [])[:300])
        why = [l for l in (r.stdout + r.stderr).splitlines() if "BLENDER_RENDER_FAILED" in l or "Error" in l]
        raise RuntimeError((why[-1] if why else f"exit {r.returncode}")[:300])
    raise RuntimeError("staging precheck: no fix found")


PRECHECK_ROUNDS = 3


def apply_staging_fix(stage, fix):
    """Blender's staging fix -> a new stage: {"props": {index: [dx, dy]}, "camera": [shots], "host_to": [x, y]}."""
    st = copy.deepcopy(stage)
    for k, v in (fix.get("props") or {}).items():
        i = int(k)
        if 0 <= i < len(st.get("props", [])) and isinstance(st["props"][i], dict):
            st["props"][i] = dict(st["props"][i], dx=v[0], dy=v[1])
    for k, v in (fix.get("place") or {}).items():        # e.g. a pick_up thing moves from the table to the floor
        i = int(k)
        if 0 <= i < len(st.get("props", [])) and isinstance(st["props"][i], dict):
            st["props"][i] = dict(st["props"][i], place=v)
    for k, v in (fix.get("size") or {}).items():         # e.g. a counting card whose number reads too small
        i = int(k)
        if 0 <= i < len(st.get("props", [])) and isinstance(st["props"][i], dict):
            st["props"][i] = dict(st["props"][i], size=v)
    if fix.get("camera"):
        st["camera"] = fix["camera"]
    if fix.get("hide"):          # set pieces between the camera and the stage (stage "hide": name prefixes)
        st["hide"] = list(dict.fromkeys(list(st.get("hide") or []) + list(fix["hide"])))
    if fix.get("host_to"):
        hk = "host" if "host" in st or "bibi" not in st else "bibi"
        st[hk] = dict(st.get(hk) or {}, to=fix["host_to"])
    return st


def render_sources(video_dir, script, segs, renderer):
    """-> {scene id: ("blender", folder, n_frames) | ("2d", reason)}; also written to .work/render_report.json."""
    src = {}
    if renderer != "blender":
        src = {s["id"]: ("2d", "2d renderer") for s in segs}
    else:
        from concurrent.futures import ThreadPoolExecutor

        def one(pair):
            s, sc = pair
            try:
                hk = (HOOK_SECONDS - s["start"]) if (script.get("hook_title") or "").strip() else 0.0
                d = blender_frames(video_dir, sc, s["dur"], host=host_of(script), hook_s=max(0.0, hk))
                print(f"[blender] scene {s['id']}: {int(round(s['dur'] * FPS))} frames", flush=True)
                return s["id"], ("blender", d, int(round(s["dur"] * FPS)))
            except Exception as e:
                print(f"[blender] scene {s['id']}: FALLBACK to 2D ({e})", flush=True)
                log("blender", "fallback-2d", video=video_dir, scene=s["id"], error=str(e)[:300])
                return s["id"], ("2d", f"blender failed: {e}")
        with ThreadPoolExecutor(max_workers=int(os.environ.get("BLENDER_JOBS", "2"))) as pool:
            src = dict(pool.map(one, zip(segs, script["scenes"])))
    pre = {}   # staging precheck per scene (the frame folder's precheck_log.json; a cached render keeps its own)
    for k, v in src.items():
        if v[0] == "blender" and os.path.exists(os.path.join(v[1], "precheck_log.json")):
            lg = json.load(open(os.path.join(v[1], "precheck_log.json")))
            pre[str(k)] = dict(passed=lg.get("passed"), fixed=lg.get("fixed"), rounds=len(lg.get("rounds") or []),
                               problems=(lg.get("rounds") or [{}])[0].get("problems") or [],
                               fixes=[r_.get("fix") for r_ in lg.get("rounds") or [] if r_.get("fix")])
        elif v[0] == "2d" and "staging precheck" in str(v[1]):
            pre[str(k)] = dict(passed=False, fixed=False, problems=[str(v[1])[:300]])
    if pre:
        json.dump(dict(scenes=pre, checked=len(pre), fixed_before_render=sum(1 for x in pre.values() if x.get("fixed")),
                       passed_first_time=sum(1 for x in pre.values() if x.get("passed") and not x.get("fixed")),
                       failed=sorted((int(k) for k, x in pre.items() if not x.get("passed")))),
                  open(os.path.join(video_dir, ".work", "precheck.json"), "w"), indent=1)
    how = lambda v: "blender" if v[0] == "blender" else ("2d" if renderer != "blender" else f"2d-fallback: {v[1]}")
    json.dump({"renderer": renderer, **({"samples": BLENDER_SAMPLES} if renderer == "blender" else {}),
               "scenes": {str(k): how(v) for k, v in src.items()},
               # the frame folder each scene used (content-hashed): the scene vision check reuses answers by it
               "folders": {str(k): os.path.basename(v[1]) for k, v in src.items() if v[0] == "blender"}},
              open(os.path.join(video_dir, ".work", "render_report.json"), "w"), indent=1)
    return src


def get_frame(mod, src, sid, lt, dur):
    info = src.get(sid)
    if info and info[0] == "blender":
        k = min(info[2], int(round(lt * FPS)) + 1)
        img = Image.open(os.path.join(info[1], f"f_{k:04d}.png")).convert("RGB")
        return fit_frame(img)
    return frame(mod, sid, lt, dur)


REVIEW_W = 1000   # px width of the review images Claude reads (preview.png, frames.png); *_full.png keep full size


def small_font(px):
    from PIL import ImageFont
    return ImageFont.truetype(FONT, px)


def preview(video_dir, script, mod, renderer="2d"):
    """review/preview.png (<= REVIEW_W wide, 2 frames per scene, labelled) + review/preview_full.png."""
    configure(script)
    os.makedirs(os.path.join(video_dir, "review"), exist_ok=True)
    os.makedirs(os.path.join(video_dir, ".work"), exist_ok=True)
    tiles, labels = [], []
    pw, ph = (270, 480) if PORTRAIT else (480, 270)
    for sc in script["scenes"]:
        bdir, why = None, ""
        if renderer == "blender":
            try:
                bdir = blender_frames(video_dir, sc, 8.0, frames=[25, 97], host=host_of(script))
            except Exception as e:
                why = f" 2D FALLBACK: {e}"[:60]
        for t, fno in ((1.0, 25), (4.0, 97)):
            im = fit_frame(Image.open(os.path.join(bdir, f"f_{fno:04d}.png")).convert("RGB")) if bdir \
                else frame(mod, sc["id"], t, 8.0)
            im = im.resize((pw, ph), Image.LANCZOS)
            tiles.append(im); labels.append(f"S{sc['id']} t={t}{' 3D' if bdir else why}")
    cols = 6 if PORTRAIT else 4; rows = math.ceil(len(tiles) / cols)
    for tw, th, name, fpx in ((pw, ph, "preview_full.png", 20), (REVIEW_W // cols, REVIEW_W // cols * ph // pw, "preview.png", 12)):
        sheet = Image.new("RGB", (tw * cols, th * rows), "white"); d = ImageDraw.Draw(sheet)
        for k, (im, lab) in enumerate(zip(tiles, labels)):
            x, y = (k % cols) * tw, (k // cols) * th
            sheet.paste(im.resize((tw, th), Image.LANCZOS) if tw != pw else im, (x, y))
            d.rectangle([x, y, x + d.textlength(lab, font=small_font(fpx)) + 8, y + fpx + 6], fill=(255, 255, 255))
            d.text((x + 4, y + 2), lab, font=small_font(fpx), fill=(230, 0, 80))
        sheet.save(os.path.join(video_dir, "review", name))
    print("preview:", os.path.join(video_dir, "review", "preview.png"))


# ---------------- quiz pause (kids channels: channels.yaml "quiz": {"hold": 2.0, "countdown": true}) ----------------
def channel_cfg(script):
    try:
        import yaml
        return yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"].get(script.get("channel", ""), {}) or {}
    except Exception:
        return {}


def quiz_scenes(script):
    """Ids of the quiz scenes: "quiz": true, or (older scripts) a scene with a hold whose narration asks a question."""
    if not channel_cfg(script).get("quiz"):
        return set()
    ids = {sc["id"] for sc in script["scenes"] if sc.get("quiz")}
    return ids or {sc["id"] for sc in script["scenes"] if sc.get("hold", 0) > 0 and "?" in sc.get("narration", "")}


def apply_quiz_hold(script):
    """Quiz scenes get a thinking pause of 2-3 s after the last word (TAIL + hold), set by the channel."""
    q = channel_cfg(script).get("quiz") or {}
    lead, tail, _, max_hold = pacing(script)
    if max_hold is not None:   # STORY_ADVENTURE: no pause over 1 s, so no thinking countdown; every hold is capped
        for sc in script["scenes"]:
            if sc.get("hold"):
                sc["hold"] = round(min(max_hold, float(sc["hold"])), 2)
        return
    lo, hi = 2.0 - TAIL, 3.0 - TAIL
    for sc in script["scenes"]:
        if sc["id"] in quiz_scenes(script):
            sc["hold"] = round(min(hi, max(lo, float(sc.get("hold") or q.get("hold", 2.0)))), 2)


def countdown_box():
    """Full-size countdown disc box: top right (9:16: top right of the safe zone, under the hook's area is fine since
    the hook leaves after 2.6 s)."""
    r = 78 * K + 8 * K
    cx, cy = (SAFE[2] - r - 10, SAFE[1] + r + 10) if PORTRAIT else (OUT_W - 150 * K, 130 * K)
    return [cx - r, cy - r, cx + r, cy + r]


def countdown_boxes(script, segs):
    on = quiz_scenes(script) if (channel_cfg(script).get("quiz") or {}).get("countdown") and pacing(script)[3] is None else set()
    return [countdown_box() for s in segs if s["id"] in on]


def draw_countdown(img, left, span, accent):
    """Thinking countdown (top right): a white disc, the number of seconds left (3, 2, 1) and a ring that drains
    smoothly. Pops in gently; no flashing."""
    d = ImageDraw.Draw(img)
    pop = min(1.0, (span - left) / 0.25); pop = pop * pop * (3 - 2 * pop)
    (bx0, by0, bx1, by1) = countdown_box(); r = 78 * K * (0.6 + 0.4 * pop)
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
    d.ellipse([cx - r - 8 * K, cy - r - 8 * K, cx + r + 8 * K, cy + r + 8 * K], fill=(255, 255, 255), outline=INK,
              width=int(round(4 * K)))
    frac = max(0.0, min(1.0, left / span))
    d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * frac, fill=accent, width=int(round(14 * K)))
    num = str(max(1, min(3, math.ceil(left))))
    f = font(int(96 * K * (0.6 + 0.4 * pop) / SS))
    d.text((cx, cy + 4 * K), num, font=f, fill=INK, anchor="mm")


def voice_and_captions(video_dir, script):
    """Everything but the picture: voice clips (cached), voice + music mix, caption word timings, cues, captions.srt.
    -> (segs, total seconds, mix wav, cues)"""
    work = os.path.join(video_dir, ".work"); os.makedirs(work, exist_ok=True)
    apply_quiz_hold(script)
    clips = tts(script, work)
    lead_, tail_, end_tail_, _ = pacing(script)
    segs, t0 = [], 0.0
    for k, sc in enumerate(script["scenes"]):
        a = read_wav(clips[sc["id"]]); last = k == len(script["scenes"]) - 1
        dur = lead_ + len(a) / SR + (end_tail_ if last else tail_) + sc.get("hold", 0.0)
        lead_k = lead_
        if k == 0 and not last and (script.get("template") or "").upper() == "STORY_ADVENTURE" and dur < SCENE1_MIN:
            # scene 1 lasts ~2.5 s so its action reads, without breaking the other two rules: the first words wait a
            # little (the mystery is still said by S1_SAID_BY s) and the gap to scene 2 stays under 1 s as MEASURED
            # (word endings read as quiet, so the designed gap keeps S1_GAP_MAX)
            more_lead = max(0.0, min(SCENE1_MIN - dur, S1_SAID_BY - lead_ - len(a) / SR, 0.5))
            lead_k += more_lead; dur += more_lead
            dur += max(0.0, min(SCENE1_MIN - dur, S1_GAP_MAX - tail_ - lead_))
        segs.append(dict(id=sc["id"], start=t0, dur=dur, vstart=t0 + lead_k, vend=t0 + lead_k + len(a) / SR, _a=a))
        t0 += dur
    total = t0; n = int(round(total * SR))
    voice = np.zeros(n, np.float32)
    for s in segs:
        k = int(s["vstart"] * SR); voice[k:k + len(s["_a"])] += s["_a"]
    voice *= 0.89 / max(1e-6, np.abs(voice).max())
    wav_voice, wav_mix = os.path.join(work, "voice.wav"), os.path.join(work, "mix.wav")
    write_wav(wav_voice, voice); write_wav(wav_mix, mix_audio(voice, n, total, script, segs))
    for s in segs: s.pop("_a")
    json.dump(segs, open(os.path.join(work, "timeline.json"), "w"), indent=1)

    try:  # Whisper times only scenes without the voice engine's word timings, and checks the voice in the review
        whisper = transcribe(wav_voice, work, segs, script.get("whisper_prompt", script.get("title", "")))
    except Exception as e:
        whisper = None
        print(f"[captions] Whisper failed ({type(e).__name__}: {e}); timing without it", flush=True)
        log("build", "whisper-failed", video=video_dir, error=f"{type(e).__name__}: {e}"[:300])
    words, timing = time_captions(script, clips, segs, rms_frames(voice), whisper)
    json.dump(words, open(os.path.join(work, "words.json"), "w"))  # caption words (script text, timed): scenes.py may use it
    json.dump(timing, open(os.path.join(work, "caption_timing.json"), "w"), indent=1)
    log("build", "captions", video=video_dir, timing={k: v["method"] for k, v in timing.items()})
    print("[captions] " + ", ".join(f"scene {k}: {v['method']}" for k, v in timing.items()), flush=True)
    cues = make_cues(words, segs, total)
    write_srt(os.path.join(video_dir, "captions.srt"), cues)
    return segs, total, wav_mix, cues


def build(video_dir, script, mod, renderer="2d"):
    configure(script)
    LESSON_ITEM["v"] = str(script.get("lesson_item") or "").strip().lower() or None
    segs, total, wav_mix, cues = voice_and_captions(video_dir, script)
    src = render_sources(video_dir, script, segs, renderer)
    out = os.path.join(video_dir, "final.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}",
                           "-r", str(FPS), "-i", "-", "-i", wav_mix, "-map", "0:v", "-map", "1:a",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart",
                           "-t", f"{total:.3f}", out], stdin=subprocess.PIPE)
    fade_rgb = tuple(script.get("fade_color", (255, 255, 255)))
    accent = tuple(script.get("caption_accent", (235, 80, 120)))
    quiz = quiz_scenes(script) if (channel_cfg(script).get("quiz") or {}).get("countdown") and pacing(script)[3] is None else set()
    hook = (script.get("hook_title") or "").strip()
    place_text(script, segs, cues, framing_timeline(video_dir, segs, src))
    write_overlays(video_dir, script, segs, cues)
    by_id = {sc["id"]: sc for sc in script["scenes"]}
    # the Short ends on the payoff: no fade-out; after the last word the picture holds (frozen) for ~1 s so it loops
    hold_from = segs[-1]["vend"] + 0.05 if pacing(script)[3] is not None else None
    si = 0
    for fi in range(int(math.ceil(total * FPS))):
        t = fi / FPS
        while si + 1 < len(segs) and t >= segs[si + 1]["start"]: si += 1
        s = segs[si]; lt = t - s["start"]
        if hold_from is not None and si == len(segs) - 1 and t > hold_from:
            lt = hold_from - s["start"]
        img = get_frame(mod, src, s["id"], lt, s["dur"])
        sc_ = by_id[s["id"]]
        bat = BUBBLE_AT.get(s["id"], (float(sc_.get("bubble_x", 0.72)), None)) if PORTRAIT and BUBBLE_AT else (float(sc_.get("bubble_x", 0.72)), None)
        if sc_.get("bubble") and bat is not None and not (hook and t < HOOK_SECONDS):
            draw_bubble(img, str(sc_["bubble"]), t - s["start"], s["dur"], bat[0], bat[1])
        if hook and t < HOOK_SECONDS:
            draw_hook(img, hook, t, accent)
        for st, en, c in cues:
            if st <= t < en: draw_caption(img, c, t, accent); break
        if s["id"] in quiz and t >= s["vend"]:   # the thinking pause after the question
            end = s["start"] + s["dur"] - 0.2      # the soft dip into the answer scene
            if t < end:
                draw_countdown(img, end - t, end - s["vend"], accent)
        edge = min(lt, s["dur"] - lt)
        last_end = si == len(segs) - 1 and lt > s["dur"] / 2      # never dip at the very end (it must loop)
        if edge < 0.2 and not (si == 0 and lt < 0.2) and not last_end and t >= NO_DIP_BEFORE:  # soft dip between scenes
            # (straight cuts in the first NO_DIP_BEFORE s: a dip there blurs the hook title)
            img = Image.blend(img, Image.new("RGB", (OUT_W, OUT_H), fade_rgb), 0.55 * (1 - edge / 0.2))
        if hold_from is None and si == len(segs) - 1 and total - t < 0.9:  # long-form: fade out at the very end
            img = Image.blend(img, Image.new("RGB", (OUT_W, OUT_H), fade_rgb), min(1, (0.9 - (total - t)) / 0.9))
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        log("build", "ffmpeg-failed", video=video_dir); sys.exit("ffmpeg failed")
    from engine import loudness   # every channel: -14 LUFS integrated, true peak <= -1 dBTP
    lo = loudness.normalize(out)
    print(f"[audio] loudness {lo.get('lufs')} LUFS, true peak {lo.get('true_peak')} dBTP", flush=True)
    log("build", "rendered", video=video_dir, seconds=round(total, 2), scenes=len(segs), cues=len(cues),
        sources={str(k): v[0] for k, v in src.items()})
    print(json.dumps({"final": out, "seconds": round(total, 2), "scenes": len(segs), "cues": len(cues)}))
    if (script.get("short") or {}).get("scenes"):
        build_teaser(video_dir, script, mod, src, segs)


# ---------------- vertical teaser Short (horror): the same scenes, 1080x1920 ----------------
SHORT_W, SHORT_H = 1080, 1920


def _portrait(img, cx=0.5):
    """1920x1080 frame -> 1080x1920: a 9:16 crop around cx (0..1 of the width), scaled up."""
    w, h = img.size; cw = int(h * 9 / 16)
    x0 = int(min(max(0, cx * w - cw / 2), w - cw))
    return img.crop((x0, 0, x0 + cw, h)).resize((SHORT_W, SHORT_H), Image.LANCZOS)


def draw_caption_portrait(img, words, accent):
    """Big centred caption in the lower third of a 1080x1920 frame."""
    from PIL import ImageFont
    d = ImageDraw.Draw(img); f = ImageFont.truetype(FONT, 64)
    text = " ".join(words)
    lines, cur = [], ""
    for w in text.split():
        if d.textlength((cur + " " + w).strip(), font=f) > SHORT_W * 0.82 and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    y = SHORT_H * 0.70
    for ln in lines:
        tw = d.textlength(ln, font=f); x = (SHORT_W - tw) / 2
        d.rounded_rectangle([x - 26, y - 12, x + tw + 26, y + 80], radius=24, fill=(0, 0, 0))
        d.text((x, y), ln, font=f, fill=accent if ln is lines[-1] else (255, 255, 255))
        y += 100


def build_teaser(video_dir, script, mod, src, main_segs):
    """script.json "short": {"title", "scenes": [{"from": <main scene id>, "narration", "x": 0.5, "sfx": [...]}]}
    -> shorts/teaser.mp4 (1080x1920, 24 fps, H.264/AAC). Each teaser scene shows the frames of its main scene (Blender
    or 2D, ping-ponged when the teaser line is longer), cropped to 9:16 around x. Same voice, drone, SFX, -1 dB cap."""
    sh = script["short"]
    work = os.path.join(video_dir, ".work", "teaser"); os.makedirs(work, exist_ok=True)
    scenes = [dict(sc, id=f"t{k}") for k, sc in enumerate(sh["scenes"], 1)]
    pseudo = dict(script, scenes=scenes)
    clips = tts(pseudo, work)
    segs, t0 = [], 0.0
    for k, sc in enumerate(scenes):
        a = read_wav(clips[sc["id"]]); last = k == len(scenes) - 1
        dur = LEAD + len(a) / SR + (END_TAIL if last else TAIL) + sc.get("hold", 0.0)
        segs.append(dict(id=sc["id"], start=t0, dur=dur, vstart=t0 + LEAD, _a=a, clip=clips[sc["id"]]))
        t0 += dur
    total = t0; n = int(round(total * SR))
    voice = np.zeros(n, np.float32)
    for s in segs:
        k = int(s["vstart"] * SR); voice[k:k + len(s["_a"])] += s["_a"]
    voice *= 0.89 / max(1e-6, np.abs(voice).max())
    mix = os.path.join(work, "mix.wav"); write_wav(mix, mix_audio(voice, n, total, pseudo, segs))
    cues = []                                     # 3-word caption chunks from the voice engine's word timings
    for s, sc in zip(segs, scenes):
        wj = s["clip"][:-4] + ".words.json"
        ws = json.load(open(wj))["words"] if os.path.exists(wj) else []
        if not ws:
            toks = tts_text(sc["narration"]).split(); dur_v = len(s["_a"]) / SR
            ws = [[dur_v * i / len(toks), dur_v * (i + 1) / len(toks), w] for i, w in enumerate(toks)]
        for i in range(0, len(ws), 3):
            g = ws[i:i + 3]
            cues.append((s["vstart"] + g[0][0], s["vstart"] + g[-1][1] + 0.15, [w[2] for w in g]))
    main = {m["id"]: m for m in main_segs}
    os.makedirs(os.path.join(video_dir, "shorts"), exist_ok=True)
    out = os.path.join(video_dir, "shorts", "teaser.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SHORT_W}x{SHORT_H}",
                           "-r", str(FPS), "-i", "-", "-i", mix, "-map", "0:v", "-map", "1:a",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart",
                           "-t", f"{total:.3f}", out], stdin=subprocess.PIPE)
    fade_rgb = tuple(script.get("fade_color", (0, 0, 0)))
    accent = tuple(script.get("caption_accent", (150, 190, 255)))
    si = 0
    for fi in range(int(math.ceil(total * FPS))):
        t = fi / FPS
        while si + 1 < len(segs) and t >= segs[si + 1]["start"]: si += 1
        s, sc = segs[si], scenes[si]
        lt = t - s["start"]
        ms = main.get(sc.get("from")) or main_segs[min(si, len(main_segs) - 1)]
        md = ms["dur"]
        mt = lt % (2 * md); mt = mt if mt < md else 2 * md - mt     # ping-pong if the teaser line is longer
        img = _portrait(get_frame(mod, src, ms["id"], mt, md), float(sc.get("x", 0.5)))
        for st, en, c in cues:
            if st <= t < en: draw_caption_portrait(img, c, accent); break
        edge = min(lt, s["dur"] - lt)
        if edge < 0.2 and si > 0:
            img = Image.blend(img, Image.new("RGB", img.size, fade_rgb), 0.55 * (1 - edge / 0.2))
        if si == len(segs) - 1 and total - t < 0.9:
            img = Image.blend(img, Image.new("RGB", img.size, fade_rgb), min(1, (0.9 - (total - t)) / 0.9))
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        log("build", "teaser-ffmpeg-failed", video=video_dir); sys.exit("ffmpeg failed (teaser)")
    from engine import loudness
    loudness.normalize(out)
    for s in segs: s.pop("_a")
    json.dump(dict(seconds=round(total, 2), scenes=[dict(id=s["id"], start=round(s["start"], 3), dur=round(s["dur"], 3))
                                                    for s in segs]), open(os.path.join(work, "timeline.json"), "w"), indent=1)
    log("build", "teaser", video=video_dir, seconds=round(total, 2), scenes=len(segs))
    print(json.dumps({"teaser": out, "seconds": round(total, 2), "scenes": len(segs)}))


def staging(video_dir, script):
    """--staging: stage every scene in Blender and run the staging precheck (with its automatic fixes), render nothing.
    Prints {"staging": {"checked", "fixed", "failed": {id: [problems]}}} (make.py sends failed scenes to REWRITE)."""
    configure(script)
    LESSON_ITEM["v"] = str(script.get("lesson_item") or "").strip().lower() or None
    segs, total, wav_mix, cues = voice_and_captions(video_dir, script)
    from concurrent.futures import ThreadPoolExecutor
    hook = (script.get("hook_title") or "").strip()

    def one(pair):
        s, sc = pair
        try:
            d = blender_frames(video_dir, sc, s["dur"], host=host_of(script),
                               hook_s=max(0.0, (HOOK_SECONDS - s["start"]) if hook else 0.0), precheck_only=True)
            lg = json.load(open(os.path.join(d, "precheck_log.json"))) if os.path.exists(os.path.join(d, "precheck_log.json")) else {}
            return s["id"], None, bool(lg.get("fixed"))
        except Exception as e:
            msg = str(e)
            probs = msg.split("staging precheck failed: ", 1)[1].split("; ") if "staging precheck failed: " in msg else [msg[:200]]
            print(f"[precheck] scene {s['id']}: cannot be staged: {'; '.join(probs)[:200]}", flush=True)
            return s["id"], probs, False
    with ThreadPoolExecutor(max_workers=int(os.environ.get("BLENDER_JOBS", "2"))) as pool:
        res = list(pool.map(one, [(s, sc) for s, sc in zip(segs, script["scenes"]) if sc.get("stage")]))
    out = dict(checked=len(res), fixed=sum(1 for _, p, f in res if f), failed={str(i): p for i, p, _ in res if p})
    json.dump(out, open(os.path.join(video_dir, ".work", "staging.json"), "w"), indent=1)
    print(json.dumps({"staging": out}), flush=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("video_dir"); ap.add_argument("--preview", action="store_true")
    ap.add_argument("--staging", action="store_true", help="stage + precheck every scene in Blender, render nothing")
    ap.add_argument("--renderer", choices=["2d", "blender"], default=None,
                    help="default: script.json 'renderer', else 2d")
    a = ap.parse_args(); vd = os.path.abspath(a.video_dir)
    import time
    t0, step = time.time(), "preview" if a.preview else "build"
    render_info = {}  # renderer (+ EEVEE samples for Blender) on the start and done lines, to compare render speed
    try:
        script, mod = load(vd)
        renderer = a.renderer or script.get("renderer", "2d")
        render_info = dict(renderer=renderer, **({"samples": BLENDER_SAMPLES} if renderer == "blender" else {}))
        log(step, "start", video=vd, **render_info, title=script.get("title"), scenes=len(script.get("scenes", [])))
        if a.staging:
            staging(vd, script)
        elif a.preview:
            preview(vd, script, mod, renderer)
        else:
            build(vd, script, mod, renderer)
            from engine import review
            review.run(vd)
        log(step, "done", video=vd, seconds_taken=round(time.time() - t0, 1), **render_info)
    except BaseException as e:
        if not (isinstance(e, SystemExit) and not e.code):
            log(step, "FAILED", video=vd, error=f"{type(e).__name__}: {e}"[:400])
        raise
