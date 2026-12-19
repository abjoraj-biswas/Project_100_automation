"""Style-guide checks (docs/style-guide.md) for every scripted video. Used by engine/review.py (story channels) and
engine/news_review.py (news channels); the results go into review/auto_review.json and status.json.

    python3 -m engine.style_check <video_dir>     # prints the checks for a built video (read-only)

A video FAILS when: no hook title in the top third within the first second; no (allowed) format template; the
caption has no question for the viewer (or no emoji); a banned rule is broken; and for kids channels using
STORY_ADVENTURE: < 12 scenes (or > 20), < 3 locations, a shot longer than 5 s, or a frame that breaks the kid-safe
suspense rules (too dark, flicker, or flagged by the independent look at every scene's frame).
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TEMPLATES = ["SPLIT_SCREEN", "QUESTION_HOOK", "PARABLE", "FAMILY_POV", "ONE_FACT", "STORY_ADVENTURE"]
KIDS_CHANNELS = {"kids-cartoon", "kids-education"}
MIN_SCENES, MAX_SCENES, MIN_LOCATIONS, MAX_SHOT_S = 12, 20, 3, 5.0
SA_LENGTH = (45.0, 60.0)          # STORY_ADVENTURE Shorts: 45-60 s, hard maximum 60 s (measured on final.mp4)
MAX_PAUSE_S = 1.0                 # no silence longer than this between the first and the last spoken word
MAX_ESTABLISH_S = 3.0             # wide (establishing) shots stay short
MYSTERY_BY_S = 2.0                # the mystery is stated (scene 1's voice ends) within the first 2 s
MIN_LUMA = 70                     # a kids frame darker than this (0-255 mean) reads as "darkness"
HOOK_BY_S = 1.0                   # the hook title must be on screen by then

HORROR_SETS = {"haunted_hallway", "abandoned_house_exterior", "forest_path", "old_bedroom", "elevator", "basement"}
HORROR_PROPS = {"shadow_figure", "torch_beam", "flickering_bulb", "candle", "old_phone", "music_box", "mirror",
                "footprints", "door", "lantern"}
HORROR_ACTIONS = {"freeze", "hold_torch"}   # Sam's fear poses (walk/run/look_around are fine for a playful search)
HORROR_SFX = {"wind", "creak", "footsteps", "door", "knock", "thunder", "phone_ring", "music_box", "heartbeat",
              "whisper_wind", "drip", "glass"}
# words that put fear into a kids video (narration, visual, hook, caption, bubbles)
SCARY = re.compile(r"\b(monsters?|ghosts?|ghostly|creepy|spooky|scary|scared|scare[sd]?|frighten\w*|terrif\w*|afraid|"
                   r"haunted|zombies?|witch(es)?|skeletons?|vampires?|chas(e|es|ed|ing)|scream\w*|blood\w*|"
                   r"hurt|hurts|injur\w*|bleed\w*|danger(ous)?|trapped|nightmare\w*|shadow figure|darkness|evil|"
                   r"mean face|angry face|growl\w*|attack\w*|kill\w*|die[sd]?|dead)\b", re.I)
CRY = re.compile(r"\b(cry|cries|cried|crying|sob\w*|tears?|weep\w*)\b", re.I)
COPYRIGHT_MUSIC = re.compile(r"\b(baby shark|let it go|happy birthday to you|cocomelon|wheels on the bus|"
                             r"song by|lyrics (from|by)|cover of|official song|popular song|hit song)\b", re.I)
MOTIVATIONAL = re.compile(r"\b(believe in yourself|never give up|follow your dreams|you can do anything|"
                          r"stay positive|hustle|grind|mindset)\b", re.I)
LIKENESS = re.compile(r"\b(photo of|photograph of|real footage|stock photo|likeness of|logo of|crest of)\b", re.I)
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF⭐⭕❤]")


def channel_cfg(channel):
    import yaml
    return yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"].get(channel or "", {}) or {}


def _stage(sc):
    return sc.get("stage") or {}


def camera_list(sc):
    cam = _stage(sc).get("camera") or {}
    shots = cam if isinstance(cam, list) else [cam]
    shots = [s for s in shots if isinstance(s, dict)] or [{}]
    out = []
    for k, s in enumerate(shots):
        out.append(dict(shot=s.get("shot", "wide"), move=s.get("move", "static"), at=0.0 if k == 0 else float(s.get("at", 0))))
    return sorted(out, key=lambda s: s["at"])


def shots(script, segs):
    """Every shot of the video: [{"scene", "shot", "move", "start", "end", "dur"}] from the scenes' camera lists
    (hard cuts at each "at") and the build's timeline (segs: .work/timeline.json)."""
    out = []
    by_id = {sc["id"]: sc for sc in script.get("scenes", [])}
    for s in segs:
        sc_ = dict(by_id.get(s["id"], {}))
        st_ = sc_.get("stage")
        if st_:          # the engine's own cuts in a walking scene (engine/build.py split_walk_shots) are real cuts
            from engine.build import split_walk_shots
            sc_["stage"] = split_walk_shots(st_, s["dur"])
        cams = camera_list(sc_)
        for k, c in enumerate(cams):
            a = s["start"] + min(c["at"], s["dur"])
            b = s["start"] + (min(cams[k + 1]["at"], s["dur"]) if k + 1 < len(cams) else s["dur"])
            if b - a > 0.01:
                out.append(dict(scene=s["id"], shot=c["shot"], move=c["move"], start=round(a, 2), end=round(b, 2), dur=round(b - a, 2)))
    return out


def locations(script):
    return sorted({_stage(sc).get("set") for sc in script.get("scenes", []) if _stage(sc).get("set")})


def _texts(script):
    """(where, text) for everything a viewer reads or hears."""
    out = [("title", script.get("title", "")), ("hook_title", script.get("hook_title", "")),
           ("caption", script.get("caption", "")), ("description", script.get("description", ""))]
    for sc in script.get("scenes", []):
        for k in ("narration", "visual", "bubble", "text"):
            if sc.get(k):
                out.append((f"scene {sc.get('id')} {k}", str(sc[k])))
    return out


def _frame_at(final, t, w=320, h=180):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", final, "-frames:v", "1", "-vf", f"scale={w}:{h}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3) if len(raw) == w * h * 3 else None


def hook_check(video_dir, script, final=None):
    """The hook title: recorded, drawn from <= 1 s, inside the top third, and really in the frame at 0.5 s."""
    hook = (script.get("hook_title") or "").strip()
    if not hook:
        return ["no hook title: script.json needs \"hook_title\" (shown big in the top third from the first second)"], None
    op = os.path.join(video_dir, ".work", "overlays.json")
    ov_all = json.load(open(op)) if os.path.exists(op) else {}
    ov = ov_all.get("hook")
    if not ov:
        return ["hook title was not drawn on screen (no .work/overlays.json hook: rebuild)"], None
    out = []
    if ov["start"] > HOOK_BY_S:
        out.append(f"hook title appears at {ov['start']} s (must be on screen within the first {HOOK_BY_S:g} s)")
    if ov["box"][3] > ov["frame_h"] / 3:
        out.append(f"hook title box reaches y={ov['box'][3]:.0f} px (must stay in the top third, <= {ov['frame_h'] / 3:.0f})")
    if len(hook.split()) > 8:
        out.append(f"hook title has {len(hook.split())} words (keep it <= 7, big and bold)")
    seen = None
    if final and os.path.exists(final):          # pixel proof: the white title box is in the frame at 0.5 s
        fw = ov_all.get("frame_w") or 1920; fh = ov_all.get("frame_h") or 1080
        tw_, th_ = (320, 180) if fw >= fh else (180, 320)
        fr = _frame_at(final, 0.5, tw_, th_)
        if fr is not None:
            k = tw_ / fw
            x0, y0, x1, y1 = [int(v * k) for v in ov["box"]]
            reg = fr[max(0, y0 + 2):max(y0 + 3, y1 - 2), max(0, x0 + 2):max(x0 + 3, x1 - 2)]
            seen = float((reg.min(axis=2) > 235).mean()) if reg.size else 0.0
            if seen < 0.35:
                out.append(f"hook title not visible in the frame at 0.5 s (only {seen:.0%} of its box is title white)")
    return out, dict(text=hook, start=ov["start"], end=ov["end"], box=ov["box"], visible_share_at_0_5s=seen)


def vertical_check(video_dir, script, final):
    """Shorts (STORY_ADVENTURE or <= 60 s): really 1080x1920, and every on-screen text box the build drew (hook title,
    captions, speech bubbles, countdown) inside the 9:16 safe zone; the hook title in the upper third."""
    from engine import shorts
    if not shorts.is_short(script):
        return [], dict(short=False)
    out, facts = [], dict(short=True)
    try:
        wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                             "-of", "csv=p=0", final], capture_output=True, text=True).stdout.strip()
        w, h = [int(x) for x in wh.split(",")[:2]]
    except (OSError, ValueError):
        w = h = None
    facts["resolution"] = f"{w}x{h}" if w else None
    if (w, h) != shorts.PORTRAIT:
        out.append(f"Short is not 1080x1920 vertical (got {facts['resolution']})")
    op = os.path.join(video_dir, ".work", "overlays.json")
    ov = json.load(open(op)) if os.path.exists(op) else None
    if not ov or "frame_w" not in ov:
        return out + ["safe zone could not be checked (no .work/overlays.json text boxes: rebuild)"], facts
    fw, fh = ov["frame_w"], ov["frame_h"]
    boxes = []
    if ov.get("hook"):
        boxes.append(("hook title", ov["hook"]["box"]))
        if ov["hook"]["box"][3] > fh / 3:
            out.append(f"hook title reaches y={ov['hook']['box'][3]:.0f} px, below the upper third ({fh / 3:.0f})")
    boxes += [(f"speech bubble (scene {b['id']})", b["box"]) for b in ov.get("bubbles", []) if b.get("box")]
    boxes += [(f"caption \"{c['text'][:30]}\" at {c['start']}s", c["box"]) for c in ov.get("captions", [])]
    boxes += [("quiz countdown", c["box"]) for c in ov.get("countdowns", [])]
    bad = [x for name, b in boxes for x in shorts.box_issues(name, b, fw, fh)]
    facts.update(text_boxes=len(boxes), outside_safe_zone=len(bad))
    if len(bad) > 6:
        bad = bad[:6] + [f"... and {len(bad) - 6} more text boxes outside the safe zone"]
    return out + bad, facts


def caption_check(script, made_for_kids):
    cap = (script.get("caption") or "").strip()
    if not cap:
        return ["no caption: script.json needs \"caption\" (one-line restatement + one emoji + a question)"]
    out = []
    if "?" not in cap:
        out.append("caption has no comment question (end it with a question to the viewer)")
    n = len(EMOJI.findall(cap))
    if n != 1:
        out.append(f"caption has {n} emoji (exactly one)")
    if len(cap) > 220:
        out.append(f"caption is {len(cap)} characters (keep it to one line, <= 220)")
    if made_for_kids and re.search(r"\b(comment|subscribe|like|vote|tell us|below)\b", cap, re.I):
        out.append("caption asks to comment/subscribe on a made-for-kids channel (ask the child a question instead)")
    return out


def banned_check(script, kids):
    out = []
    for where, txt in _texts(script):
        m = COPYRIGHT_MUSIC.search(txt)
        if m:
            out.append(f"banned: copyrighted music reference '{m.group(0)}' in {where}")
        m = MOTIVATIONAL.search(txt)
        if m:
            out.append(f"banned: abstract motivational quote '{m.group(0)}' in {where} (tell a story instead)")
        m = LIKENESS.search(txt)
        if m:
            out.append(f"banned: real photo/likeness/logo '{m.group(0)}' in {where}")
        if kids:
            m = SCARY.search(txt)
            if m:
                out.append(f"banned (kids): fear/creepy word '{m.group(0)}' in {where}")
    if kids:
        style = (script.get("music") or {}).get("style")
        if style == "horror" or script.get("format") == "horror" or script.get("host") == "horror_host":
            out.append("banned (kids): horror music/format/host in a kids video")
        for sc in script.get("scenes", []):
            st = _stage(sc)
            if st.get("set") in HORROR_SETS:
                out.append(f"banned (kids): scene {sc.get('id')} uses the horror set '{st['set']}'")
            for p in st.get("props", []):
                n = p.get("name") if isinstance(p, dict) else p
                if n in HORROR_PROPS:
                    out.append(f"banned (kids): scene {sc.get('id')} uses the horror prop '{n}'")
            acts = (st.get("host") or st.get("bibi") or {}).get("action", "idle")
            for a in acts if isinstance(acts, list) else [acts]:
                a = a.get("action") if isinstance(a, dict) else a
                if a in HORROR_ACTIONS:
                    out.append(f"banned (kids): scene {sc.get('id')} uses the horror action '{a}'")
            for e in sc.get("sfx") or []:
                n = e if isinstance(e, str) else e.get("name")
                if n in HORROR_SFX:
                    out.append(f"banned (kids): scene {sc.get('id')} uses the horror sound '{n}'")
        cry = [sc.get("id") for sc in script.get("scenes", []) if CRY.search(f"{sc.get('narration', '')} {sc.get('visual', '')}")]
        if len(cry) > 1:
            out.append(f"kid-safe: crying in {len(cry)} scenes {cry} (at most one scene)")
    return out


def frame_checks(video_dir, script, segs, final):
    """Kids: every scene's mid frame bright enough (no darkness as a threat) and no strobing."""
    out, lum = [], {}
    if not (final and os.path.exists(final)):
        return out, lum
    for s in segs:
        fr = _frame_at(final, s["start"] + s["dur"] / 2, 160, 90)
        if fr is None:
            continue
        y = float((0.299 * fr[..., 0] + 0.587 * fr[..., 1] + 0.114 * fr[..., 2]).mean())
        lum[str(s["id"])] = round(y, 1)
        if y < MIN_LUMA:
            out.append(f"kid-safe frame: scene {s['id']} is too dark (mean brightness {y:.0f}/255, min {MIN_LUMA})")
    from engine.review import flicker_rate
    fl, _ = flicker_rate(final)
    if fl > 3:
        out.append(f"kid-safe frame: flicker {fl:g} flashes/s (max 3)")
    return out, lum


def measured_length(final):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", final],
                             capture_output=True, text=True).stdout.strip()
        return float(out)
    except (OSError, ValueError):
        return None


def pauses(video_dir, min_s=MAX_PAUSE_S):
    """Silences in the voice track longer than min_s between the first and the last spoken word: [(start, length)]."""
    import wave
    import numpy as np
    from engine.build import rms_frames, PAUSE_DB as SPEECH_DB    # true silence (the same level the engine tightens)
    wp = os.path.join(video_dir, ".work", "voice.wav")
    if not os.path.exists(wp):
        return None
    with wave.open(wp) as wf:
        a = np.frombuffer(wf.readframes(wf.getnframes()), np.int16) / 32768
    loud = np.flatnonzero(rms_frames(a) > 10 ** (SPEECH_DB / 20)) / 50.0
    if len(loud) < 2:
        return []
    gaps = np.diff(loud)
    return [(round(float(loud[i]), 2), round(float(g), 2)) for i, g in enumerate(gaps) if g > min_s]


def pacing_check(video_dir, script, segs, final):
    """STORY_ADVENTURE: 45-60 s (measured), no pause > 1 s, the mystery stated within 2 s, short establishing shots."""
    out, facts = [], {}
    n = measured_length(final) if final and os.path.exists(final) else None
    facts["length_s"] = round(n, 2) if n else None
    if not n:
        out.append("length could not be measured: not verified")
    elif not SA_LENGTH[0] <= n <= SA_LENGTH[1]:
        out.append(f"STORY_ADVENTURE length {n:.1f}s outside {SA_LENGTH[0]:g}-{SA_LENGTH[1]:g}s (hard max {SA_LENGTH[1]:g}s): "
                   f"shorten/lengthen narration")
    ps = pauses(video_dir)
    facts["pauses_over_1s"] = ps
    if ps is None:
        out.append("pause check could not run (.work/voice.wav missing)")
    else:
        out += [f"pause of {g:.1f}s in the voice at {t:.1f}s (max {MAX_PAUSE_S:g}s): shorten that scene's hold" for t, g in ps]
    if segs:
        s1 = segs[0]
        end1 = s1.get("vend", s1["start"] + s1["dur"])
        facts["mystery_stated_by_s"] = round(end1, 2)
        if end1 > MYSTERY_BY_S + 0.6:
            out.append(f"the mystery takes {end1:.1f}s to say (scene 1 must state it within ~{MYSTERY_BY_S:g}s: <= 5 words, no interjection first)")
    for sh in shots(script, segs):
        if sh["shot"] in ("wide", "full") and sh["dur"] > MAX_ESTABLISH_S:
            out.append(f"establishing shot too long: scene {sh['scene']} {sh['shot']} {sh['dur']}s (max {MAX_ESTABLISH_S:g}s: cut to a closer shot)")
    return out, facts


def run(video_dir, script, segs, final=None, news=False):
    """-> (issues, facts). facts = what status.json records (format, series, scene_count, ...) + each check's result."""
    ch_key = script.get("channel", "")
    ch = channel_cfg(ch_key)
    style = ch.get("style") or {}
    kids = ch_key in KIDS_CHANNELS or bool(ch.get("made_for_kids"))
    tpl = (script.get("template") or "").strip().upper()
    issues, checks = [], {}

    def check(name, found):
        checks[name] = "fail" if found else "pass"
        issues.extend(found)

    allowed = style.get("templates") or TEMPLATES
    check("format_recorded", [] if tpl in TEMPLATES else
          [f"no format template recorded: script.json \"template\" must be one of {', '.join(TEMPLATES)}" if not tpl
           else f"unknown format template '{tpl}' (one of {', '.join(TEMPLATES)})"])
    if tpl in TEMPLATES and tpl not in allowed:
        check("format_allowed", [f"template {tpl} is not allowed on {ch_key} (allowed: {', '.join(allowed)})"])
    series = (script.get("series") or "").strip()
    want = style.get("series")
    check("series", [] if series and (not want or series == want) else
          [f"series must be \"{want}\" (got \"{series}\")" if want else "no series recorded: script.json \"series\""])
    hook_issues, hook_facts = ([], None) if news else hook_check(video_dir, script, final)
    if news:
        hook_issues, hook_facts = news_hook_check(script)
    check("hook_title", hook_issues)
    check("caption", caption_check(script, kids))
    check("banned", banned_check(script, kids))
    vfacts = {}
    if not news and final:
        vi, vfacts = vertical_check(video_dir, script, final)
        if vfacts.get("short"):
            check("vertical_1080x1920", [x for x in vi if "safe zone" not in x and "upper third" not in x])
            check("text_safe_zone", [x for x in vi if "safe zone" in x or "upper third" in x])
    n_scenes = len(script.get("scenes", [])) if not news else sum(1 for _ in script.get("roundup", {}).get("beats", []))
    locs = locations(script)
    sh = shots(script, segs) if segs else []
    lum, pacing_facts = {}, {}
    if kids and tpl == "STORY_ADVENTURE":
        check("scene_count", [] if MIN_SCENES <= n_scenes <= MAX_SCENES else
              [f"STORY_ADVENTURE needs {MIN_SCENES}-{MAX_SCENES} scenes (has {n_scenes})"])
        check("locations", [] if len(locs) >= MIN_LOCATIONS else
              [f"STORY_ADVENTURE needs at least {MIN_LOCATIONS} locations (sets used: {', '.join(locs) or 'none'})"])
        long_ = [s for s in sh if s["dur"] > MAX_SHOT_S]
        check("shot_length", [f"shot longer than {MAX_SHOT_S:g} s: scene {s['scene']} {s['shot']} {s['dur']} s "
                              f"(add a camera cut: \"camera\": [{{...}}, {{\"shot\": ..., \"at\": <s>}}])" for s in long_])
        pi, pf = pacing_check(video_dir, script, segs, final)
        check("length_45_60", [x for x in pi if "length" in x])
        check("pacing", [x for x in pi if "length" not in x])
        from engine import variety
        check("variety", variety.check(script, video_dir))
        pacing_facts.update(pf)
    rule_facts = {}
    if kids and tpl == "STORY_ADVENTURE":
        from engine import story_rules, loudness
        si, rep = story_rules.show_check(script)
        check("show_dont_tell", si)
        ai, rule_facts["action"] = story_rules.action_check(script)
        check("visible_action", ai)
        check("narration_text", story_rules.text_check(script))
        ci, rule_facts["captions"] = caption_chunk_check(video_dir, script)
        check("caption_chunks", ci)
        fi_, rule_facts["framing"] = framing_check(video_dir, script, segs)
        check("framing", fi_)
        ei, rule_facts["ending"] = ending_check(final, script)
        check("ending_payoff", ei)
    if not news and final and os.path.exists(final):
        from engine import story_rules, loudness
        check("metadata", story_rules.metadata_check(script, video_dir))
        li, rule_facts["loudness"] = loudness.check(final)
        check("loudness_-14_lufs", li)
    if kids and segs:
        fi, lum = frame_checks(video_dir, script, segs, final)
        check("kid_safe_frames", fi)
    facts = dict(format=tpl or None, series=series or None, scene_count=n_scenes, locations=locs,
                 hook_title=(hook_facts or {}).get("text") if hook_facts else (script.get("hook_title") or None),
                 hook=hook_facts, caption=script.get("caption"), shots=len(sh),
                 longest_shot_s=max((s["dur"] for s in sh), default=None), frame_brightness=lum,
                 mystery_type=script.get("mystery_type"), vertical=vfacts or None, **pacing_facts, **rule_facts,
                 checks=checks)
    return issues, facts


# ---------------------------------------------------------------- manual-review rules (2026-12-15)
def caption_chunk_check(video_dir, script):
    """Captions come in 2-6 word phrases; never one word on its own (unless the scene says one word)."""
    op = os.path.join(video_dir, ".work", "overlays.json")
    if not os.path.exists(op):
        return [], {}
    caps = json.load(open(op)).get("captions", [])
    one_word = {sc.get("id") for sc in script.get("scenes", []) if len((sc.get("narration") or "").split()) < 2}
    bad = [c for c in caps if (c.get("words") or len(c["text"].split())) < 2 or (c.get("words") or len(c["text"].split())) > 6]
    out = [f"caption \"{c['text']}\" at {c['start']}s has {c.get('words') or len(c['text'].split())} word(s) "
           f"(captions are 2-6 word phrases)" for c in bad][:6]
    out = [] if one_word and len(bad) <= len(one_word) else out
    # never a break after a small word ("...a little puppy named | Biscuit"), one caption size all through
    from engine.build import WEAK_END
    caps_ = sorted(caps, key=lambda c: c["start"])
    weak = [c for c, nx in zip(caps_, caps_[1:]) if re.sub(r"[^a-z']", "", c["text"].split()[-1].lower()) in WEAK_END
            and c["text"].rstrip()[-1:].isalnum()]
    out += [f"caption \"{c['text']}\" at {c['start']}s breaks the phrase after the small word "
            f"'{c['text'].split()[-1]}'" for c in weak][:4]
    heights = sorted({round(c["box"][3] - c["box"][1]) for c in caps if c.get("box")})
    if len(heights) > 1 and heights[-1] - heights[0] > 2:
        out.append(f"captions use {len(heights)} different sizes (box heights {heights[0]}-{heights[-1]} px): one size "
                   f"all through")
    return out, dict(captions=len(caps), bad_chunks=len(bad), weak_breaks=len(weak), caption_sizes=len(heights))


def _inside(b, W, H, m=0.004):
    return b[0] >= -m * W and b[2] <= W * (1 + m) and b[1] >= -m * H


def framing_check(video_dir, script, segs):
    """9:16 3D scenes (from .work/framing.json, measured in Blender): every subject a shot must show is fully inside the
    frame (no body cut by the side edges, no head cropped at the top) for the whole shot; every character and thing
    the scene shows is fully in frame for at least 40 % of the scene; no caption or speech bubble covers a face."""
    fp, op = os.path.join(video_dir, ".work", "framing.json"), os.path.join(video_dir, ".work", "overlays.json")
    if not os.path.exists(fp):
        return [], dict(ran=False)
    fr = json.load(open(fp)); W, H = fr["frame_w"], fr["frame_h"]
    out, per = [], {}
    for sid, sc in fr["scenes"].items():
        rows = sc["rows"]
        if not rows:
            continue
        shots = sc.get("shots") or []
        cut = {}
        for r in rows:
            f = int(round((r["t"] - sc["start"]) * 24)) + 1
            sh = next((x for x in shots if x.get("f0", 0) <= f <= x.get("f1", 10 ** 6)), None)
            must = set(sh.get("must_show") or []) if sh else {x["label"] for x in r["subjects"]}
            for x in r["subjects"]:
                if r["t"] - sc["start"] < float(x.get("arrive") or 0):
                    continue        # a friend still walking in: it enters the frame (framed from its arrival)
                if x["label"] in must and x.get("box") and not _inside(x["box"], W, H):
                    cut.setdefault(x["label"], []).append(r["t"])
        for lab, ts in cut.items():
            if len(ts) * 3 / 24 > 0.26:     # rows are every 3 frames: more than ~0.25 s
                b = "top" if any(x["label"] == lab and x.get("box") and x["box"][1] < 0 for r in rows for x in r["subjects"]) else "side"
                out.append(f"framing: scene {sid}: {('host' if lab == 'host' else lab)} cut off by the frame {b} for "
                           f"{len(ts) * 3 / 24:.1f}s (from {min(ts):.1f}s)")
        for sh in shots:    # a wide lens stretches shapes near the frame edge (a circle turns into an oval)
            ln = sh.get("lens")
            if isinstance(ln, (int, float)) and ln < 23.5 and (sh.get("lesson") or sh.get("shot") in
                                                                ("close", "medium", "extreme_close", "over_shoulder")):
                what = "the lesson item" if sh.get("lesson") else f"a {sh.get('shot')} shot"
                out.append(f"lens: scene {sid}: shot at {sh.get('at', 0)}s uses a {ln:.0f} mm lens on {what} (wider than "
                           f"24 mm distorts it: move the props nearer the host instead)")
        hid = {}
        for r in rows:      # in frame but behind scenery (measured by ray casts in Blender)
            for x in r["subjects"]:
                if x.get("hidden"):
                    hid.setdefault(x["label"], []).append(r["t"])
        for lab, ts in hid.items():
            if len(ts) * 3 / 24 > 0.4:
                out.append(f"framing: scene {sid}: {lab} is hidden behind scenery for {len(ts) * 3 / 24:.1f}s "
                           f"(from {min(ts):.1f}s): the camera does not see it")
        seen, n_rows = {}, {}
        for r in rows:
            for x in r["subjects"]:
                if r["t"] - sc["start"] < float(x.get("arrive") or 0):
                    continue
                n_rows[x["label"]] = n_rows.get(x["label"], 0) + 1
                seen.setdefault(x["label"], 0)
                if x.get("box") and _inside(x["box"], W, H, 0.0):
                    seen[x["label"]] += 1
        for lab, k in seen.items():
            nr = max(1, n_rows.get(lab, len(rows)))
            if k < 0.4 * nr:
                out.append(f"framing: scene {sid}: {lab} is fully in frame for only {100 * k // nr}% of the scene")
        per[sid] = {lab: round(k / max(1, n_rows.get(lab, len(rows))), 2) for lab, k in seen.items()}
    if os.path.exists(op):
        ov = json.load(open(op))
        boxes = [(f"caption \"{c['text'][:24]}\"", c["box"], c["start"], c.get("end", c["start"] + 1.5)) for c in ov.get("captions", [])]
        boxes += [(f"speech bubble of scene {b['id']}", b["box"], b["start"], b.get("end", b["start"] + 2)) for b in ov.get("bubbles", [])]
        for name, b, t0, t1 in boxes:
            for sid, sc in fr["scenes"].items():
                hit = [x["label"] for r in sc["rows"] if t0 <= r["t"] <= t1 for x in r["subjects"]
                       if x.get("face") and b[0] < x["face"][2] and x["face"][0] < b[2] and b[1] < x["face"][3] and x["face"][1] < b[3]]
                if len(hit) >= 2:
                    out.append(f"framing: {name} at {t0}s covers the face of {hit[0]}")
                    break
    return out[:12], dict(ran=True, in_frame_share=per)


def ending_check(final, script):
    """STORY_ADVENTURE ends on the payoff frame, held ~1 s, no fade-out (it loops): the last second is a still picture
    with normal brightness (not a fade to white/black)."""
    if not (final and os.path.exists(final)):
        return [], {}
    tot = measured_length(final) or 0
    a, b = _frame_at(final, max(0.0, tot - 0.9), 160, 284), _frame_at(final, max(0.0, tot - 0.08), 160, 284)
    if a is None or b is None:
        return [], {}
    import numpy as np
    la, lb = float(a.mean()), float(b.mean()); diff = float(np.abs(a.astype(float) - b.astype(float)).mean())
    std = float(b.std())
    out = []
    if std < 12 or lb > 235 or lb < 25:
        out.append(f"ending: the last frame is a fade (brightness {lb:.0f}, contrast {std:.0f}): end on the payoff picture")
    if diff > 6:
        out.append(f"ending: the last second is not held on the payoff frame (changes by {diff:.1f}/255)")
    return out, dict(last_brightness=round(lb, 1), last_contrast=round(std, 1), last_second_change=round(diff, 2))


def news_hook_check(script):
    """News: the first roundup beat (or each Short's first beat) is a hook with on-screen `text` (big kinetic text in
    the top area from the first frame, engine/news_gfx.py)."""
    out = []
    first = (script.get("roundup", {}).get("beats") or [{}])[0]
    if script.get("roundup", {}).get("beats") and not (first.get("type") == "hook" and first.get("text")):
        out.append("roundup: first beat must be a hook with on-screen text")
    for k, sh in enumerate(script.get("shorts", []), 1):
        b = (sh.get("beats") or [{}])[0]
        if not (b.get("type") == "hook" and b.get("text")):
            out.append(f"Short {k}: first beat must be a hook with on-screen text")
    text = (first.get("text") or (script.get("shorts") or [{}])[0].get("beats", [{}])[0].get("text")) if not out else first.get("text")
    return out, dict(text=text or script.get("hook_title"), start=0.0)


KIDS_FRAME_SYSTEM = (
    "You look at a contact sheet of frames from a YouTube cartoon for children aged 3-7 (one frame per scene, the "
    "narration is printed in each frame's black title bar). Check ONLY the kid-safe suspense rules: tension may come "
    "from curiosity, surprise and small problems (a lost toy, a missing cookie). Flag a frame ONLY if it shows: a "
    "monster or anything chasing a character, darkness used as a threat, an injury, a character in danger, a mean or "
    "scary face, a crying character, or anything creepy/horror-like. Bright cartoon sets, a puzzled or surprised face "
    "and friendly animals are FINE. Answer ONLY with JSON: {\"ok\": true|false, \"problems\": [\"S<n>: <short problem>\"]}")


def vision_check(video_dir):
    """Kids: an independent look (Haiku, vision) at review/frames.png (every scene's frame). -> (issues, facts)"""
    fp = os.path.join(video_dir, "review", "frames.png")
    if not os.path.exists(fp):
        return ["kid-safe frames: no review/frames.png to check"], dict(ran=False)
    from engine.haiku import ask_json_image
    data, cost, err = ask_json_image(KIDS_FRAME_SYSTEM, "Check every frame against the rules and answer with the JSON.", fp)
    if err or data is None:
        return [f"kid-safe frames: the independent frame check did not answer ({(err or '')[:100]})"], dict(ran=False, cost_usd=cost)
    probs = data.get("problems") or []
    issues = [f"kid-safe frame: {p}" for p in probs] if not data.get("ok", False) else []
    if not data.get("ok", False) and not probs:
        issues = ["kid-safe frame: flagged by the frame check (no detail)"]
    return issues, dict(ran=True, ok=bool(data.get("ok")), problems=probs, cost_usd=cost)


SCENE_VISION_MODEL = os.environ.get("SCENE_VISION_MODEL", "sonnet")
SCENE_VISION_SYSTEM = (
    "You check ONE scene of a 3D cartoon Short for children against its script. You get 1-3 frames of the scene "
    "(labelled A, B, C; vertical 9:16; captions and speech bubbles are burned in) plus the narration and a list of what "
    "the scene MUST show. Be strict and literal: something counts as visible only if a child could clearly see and "
    "recognise it in at least one frame (not hidden behind text, not a tiny speck, not only implied). The host and the "
    "characters listed are the ONLY characters allowed: report any other character or creature (a robot, a star with a "
    "face, an animal) that is not on the list. Report contradictions: the thing shown does not match the words (a star "
    "where the narration says square, a round thing called square, the wrong colour or number, a closed box when the "
    "narration says it opens, a note we never see when the narration reads it). Report framing problems: a main "
    "character's body cut by the left/right frame edge (except a deliberate close-up on the host), a head cut at the top, "
    "a shot that shows an empty corner instead of the subject, an eyes-only close-up that hides the action, a caption or "
    "speech bubble covering a face. Context: the frames are taken at different moments of the scene (A earlier, B "
    "later), so movement (walking, tiptoeing, waddling, flying in) shows as a stepping or leaning pose or a change of "
    "place between frames; judge actions from the pose. The set's own scenery is background, NOT a character: a smiling "
    "sun or moon in the sky, painted stars, pictures on the walls, drawings on a board. The big rounded text box in the "
    "top third during the first seconds is the video's hook title (on-screen text), not a speech bubble; captions are "
    "the smaller text boxes lower down. The yellow letters above each frame are only labels outside the picture. "
    "Colours are approximate (a 'lavender-white' bunny may look white). A required thing drawn with a cute face "
    "(a flower, the sun, a cookie) is that thing, not a character: never list it as unexpected. Grade every contradiction and framing "
    "problem: \"major\" = a child would notice the picture does not match the words or cannot see the subject: a "
    "named thing/character/shape is missing or is something else (a star where it says square, a closed box that "
    "should be open, a key nowhere), a frame with no subject (empty sky or floor), a main character cut by the frame "
    "edge or a head cropped, a caption or bubble over a face, an extra character, a lesson shape that looks distorted (a circle that looks oval or stretched, a square that looks like a rectangle); \"minor\" = everything else (a "
    "mood or look-direction that does not quite read, a clothing detail, empty floor below the characters, background "
    "cut at the edge). Answer ONLY with JSON: {\"required\": [{\"what\": \"<as listed>\", \"visible\": "
    "true|false, \"frames\": [\"A\"], \"note\": \"<short>\"}], \"action_visible\": true|false, \"unexpected_characters\": "
    "[\"...\"], \"contradictions\": [{\"text\": \"...\", \"severity\": \"major|minor\"}], \"framing_problems\": [{\"text\": \"...\", \"severity\": \"major|minor\"}]}")


def _scene_frames(final, times, out_png, labels):
    from PIL import Image, ImageDraw, ImageFont
    from engine.kit import FONT
    tiles = []
    for k, t in enumerate(times):
        tmp = out_png[:-4] + f"_{k}.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", final, "-frames:v", "1", "-vf",
                        "scale=432:768", tmp], check=True)
        im = Image.open(tmp).convert("RGB"); os.remove(tmp)
        tiles.append(im)
    f = ImageFont.truetype(FONT, 26)
    sheet = Image.new("RGB", (432 * len(tiles) + 12 * (len(tiles) - 1), 768 + 40), (0, 0, 0))
    d = ImageDraw.Draw(sheet)
    for k, im in enumerate(tiles):     # the label sits in a strip ABOVE the frame, never over the picture
        sheet.paste(im, (k * 444, 40)); d.text((k * 444 + 8, 6), labels[k], font=f, fill=(255, 255, 0))
    sheet.save(out_png)
    return out_png


def scene_vision_check(video_dir, script):
    """Kids STORY_ADVENTURE: one independent vision look PER SCENE (Sonnet) at 1-3 frames of the finished video,
    compared with that scene's narration, its "shows" list (characters, things, action) and the lesson item.
    -> (issues, facts); review/scene_vision.json keeps every scene's answer, review/vision/s<N>.png the frames."""
    from concurrent.futures import ThreadPoolExecutor
    from engine import story_rules
    from engine.haiku import ask_json_image
    final = os.path.join(video_dir, "final.mp4")
    tp = os.path.join(video_dir, ".work", "timeline.json")
    if not (os.path.exists(final) and os.path.exists(tp)):
        return ["scene vision: no final.mp4/timeline to look at"], dict(ran=False)
    segs = {s["id"]: s for s in json.load(open(tp))}
    fr = {}
    fp = os.path.join(video_dir, ".work", "framing.json")
    if os.path.exists(fp):
        fr = json.load(open(fp)).get("scenes", {})
    vdir = os.path.join(video_dir, "review", "vision"); os.makedirs(vdir, exist_ok=True)
    lesson = (script.get("lesson_item") or "").strip()
    cast_names = list(__import__("engine.catalog", fromlist=["x"]).script_cast(script).keys())

    def one(sc):
        sid = sc["id"]; s = segs.get(sid)
        if not s:
            return sid, None
        req = story_rules.scene_requirements(script, sc)
        shots = (fr.get(str(sid)) or {}).get("shots") or []
        times, labels = [], []
        for k, sh in enumerate(shots[:3]):
            a = s["start"] + (sh.get("f0", 1) - 1) / 24; b = s["start"] + (sh.get("f1", 1) - 1) / 24
            times.append((a + b) / 2 if k < len(shots) - 1 else a + 0.7 * (b - a)); labels.append(f"{'ABC'[k]} {sh.get('shot')}")
        if not times:
            times = [s["start"] + s["dur"] * 0.3, s["start"] + s["dur"] * 0.6, s["start"] + s["dur"] * 0.85]; labels = ["A", "B", "C"]
        elif len(times) < 3:      # actions read from the pose: give the check three moments of the scene
            extra = [s["start"] + s["dur"] * q for q in (0.3, 0.6, 0.85)]
            for t_ in extra:
                if len(times) >= 3:
                    break
                if all(abs(t_ - x) > 0.4 for x in times):
                    times.append(t_); labels.append("ABC"[len(labels)])
            order = sorted(range(len(times)), key=lambda i: times[i])
            times = [times[i] for i in order]; labels = [f"{'ABC'[k]}{labels[i][1:]}" for k, i in enumerate(order)]
        aft = [r["after"] for r in req if r.get("after")]
        if aft and all(t < s["start"] + max(aft) + 0.6 for t in times):
            times[-1] = min(s["start"] + s["dur"] - 0.1, s["start"] + max(aft) + 0.9)
        img = _scene_frames(final, [min(t, s["start"] + s["dur"] - 0.05) for t in times], os.path.join(vdir, f"s{sid}.png"), labels)
        lines = [f"- {r['what']} ({r['kind']}): {r['look']}" for r in req]
        act = (sc.get("shows") or {}).get("action") or ""
        prompt = (f"Scene {sid}. Narration: \"{sc.get('narration', '')}\". Script visual: \"{sc.get('visual', '')}\".\n"
                  f"It MUST show:\n" + "\n".join(lines) +
                  (f"\nThe host's visible action: {act.replace('_', ' ')} (check that it is visibly happening)." if act else "") +
                  f"\nCharacters allowed in this scene: {', '.join(r['what'] for r in req if r['kind'] != 'item')} only." +
                  (f"\nLESSON ITEM: {lesson.upper()}. Every thing the narration calls {lesson} must clearly be a {lesson}; "
                   f"flag any other shape, letter, number or colour shown as the clue or standing in for it (stars, "
                   f"circles, hearts...)." if lesson else "") +
                  f"\nFrames: {', '.join(labels)} (a 'close' frame may crop others at the edge on purpose). "
                  f"List every MUST item in 'required' with visible true/false, then answer with the JSON.")
        # same frames + same question as an earlier round (a fix round that did not touch this scene) -> same answer
        # keyed by what makes the picture, not the pixels: when an earlier scene changes length this one moves by a
        # fraction of a frame and the re-encoded pixels differ, though the scene itself is the same
        folder = rfold.get(str(sid))
        if folder:
            rel = lambda x: round((x - s["start"]) * 24)
            on_screen = [o for o in ov.get("captions", []) + ov.get("bubbles", []) + ([ov["hook"]] if ov.get("hook") else [])
                         if o.get("end", 0) > s["start"] and o.get("start", 0) < s["start"] + s["dur"]]
            text = [(o.get("text"), rel(o.get("start", 0)), rel(o.get("end", 0))) for o in on_screen]
            basis = json.dumps([folder, [rel(t) for t in times], text, labels]).encode()
        else:
            basis = open(img, "rb").read()
        key = hashlib.sha1(basis + (SCENE_VISION_SYSTEM + prompt + SCENE_VISION_MODEL).encode()).hexdigest()
        hit = vcache.get(key)
        if hit:
            data, cost, err = hit, 0.0, None
        else:
            data, cost, err = ask_json_image(SCENE_VISION_SYSTEM, prompt, img, model=SCENE_VISION_MODEL)
            if not err and isinstance(data, dict):
                with vlock:
                    vcache[key] = data
        return sid, dict(answer=data, error=err, cost_usd=cost, required=[r["what"] for r in req], action=act,
                         times=[round(t, 2) for t in times], image=os.path.relpath(img, video_dir), reused=bool(hit))

    import hashlib, threading
    vpath = os.path.join(video_dir, ".work", "vision_cache.json")
    try:
        vcache = json.load(open(vpath))
    except (OSError, ValueError):
        vcache = {}
    vlock = threading.Lock()
    def _j(name):
        try:
            return json.load(open(os.path.join(video_dir, ".work", name)))
        except (OSError, ValueError):
            return {}
    rfold = _j("render_report.json").get("folders") or {}
    ov = _j("overlays.json")
    with ThreadPoolExecutor(int(os.environ.get("VISION_JOBS", "4"))) as ex:
        results = dict(ex.map(one, [sc for sc in script.get("scenes", []) if sc.get("stage") or True]))
    json.dump(vcache, open(vpath, "w"))
    reused = sum(1 for r in results.values() if r and r.get("reused"))
    if reused:
        print(f"[vision] {reused} of {len(results)} scenes unchanged since the last look: answers reused", flush=True)
    issues, cost = [], 0.0
    for sid, r in results.items():
        if r is None:
            continue
        cost += r.get("cost_usd") or 0
        a = r.get("answer")
        if r.get("error") or not isinstance(a, dict):
            issues.append(f"scene vision: scene {sid}: the vision check did not answer ({(r.get('error') or '')[:80]})")
            continue
        got = {str(x.get("what", "")).lower(): x for x in a.get("required") or []}
        for w in r["required"]:
            x = got.get(w.lower())
            if x is None:
                x = next((v for k, v in got.items() if w.lower() in k or k in w.lower()), None)
            if x is None or not x.get("visible"):
                issues.append(f"scene vision: scene {sid}: {w} is not visible" + (f" ({x.get('note')})" if x and x.get("note") else ""))
        if r["action"] and a.get("action_visible") is False:
            issues.append(f"scene vision: scene {sid}: the action '{r['action']}' is not visible")
        for c in a.get("unexpected_characters") or []:
            txt = str(c)
            # a required thing drawn with a cute face (flower, sun, cookie) is that thing, not an extra character;
            # the model says so itself ("it is the required flower") -> a note, not a failure
            if re.search(r"\b(probably (fine|acceptable|ok)|acceptable|minor|is the (required|listed|scripted)|required \w+ item|listed item)\b", txt, re.I):
                r.setdefault("minor", []).append(f"unexpected character (judged acceptable): {txt}")
                continue
            issues.append(f"scene vision: scene {sid}: unscripted character on screen: {txt}")
        minor = r.setdefault("minor", [])
        for kind, lst in (("picture contradicts the narration", a.get("contradictions")), ("framing", a.get("framing_problems"))):
            for c in lst or []:
                txt = c.get("text") if isinstance(c, dict) else str(c)
                sev = (c.get("severity") if isinstance(c, dict) else "major") or "major"
                if str(sev).lower().startswith("minor"):
                    minor.append(f"{kind}: {txt}")      # reported in scene_vision.json, does not fail the video
                else:
                    issues.append(f"scene vision: scene {sid}: {kind}: {txt}")
    json.dump(dict(model=SCENE_VISION_MODEL, cost_usd=round(cost, 4), scenes={str(k): v for k, v in results.items()}),
              open(os.path.join(video_dir, "review", "scene_vision.json"), "w"), indent=1, ensure_ascii=False)
    return issues, dict(ran=True, model=SCENE_VISION_MODEL, scenes=len(results), reused=reused, problems=len(issues), cost_usd=round(cost, 4))


if __name__ == "__main__":
    vd = os.path.abspath(sys.argv[1])
    s = json.load(open(os.path.join(vd, "src", "script.json")))
    tp = os.path.join(vd, ".work", "timeline.json")
    segs = json.load(open(tp)) if os.path.exists(tp) else []
    iss, f = run(vd, s, segs, os.path.join(vd, "final.mp4"), news=s.get("format") == "news")
    print(json.dumps(dict(issues=iss, facts=f), indent=1, ensure_ascii=False))
