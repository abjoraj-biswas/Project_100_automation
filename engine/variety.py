"""Variety rules for the STORY_ADVENTURE channels (kids-cartoon, kids-education): no two videos in a row feel the same.

History per channel: output/history/<channel>.json  {"channel", "videos": [{video_dir, date, title, template,
locations, mystery_type, hook_title, hook_pattern, caption, caption_ending, caption_pattern}, ...]} (oldest first).

Rules (checked at CREATE by `python3 -m engine.history check` and again by the review, engine/style_check.py):
  1. locations: the video's set of locations must not contain (or be contained in) the locations of any of the last
     3 videos, and at least one location must be new compared with each of the last 2 videos (rotation);
  2. mystery_type (one of MYSTERY_TYPES) differs from each of the last 2 videos;
  3. hook-title pattern (its opening word, e.g. "where ...?", "whose ...?") is not one of the last 5 videos';
  4. caption ending (the closing question) and its pattern (first 3 words, e.g. "where would you") are not one of
     the last 5 videos'.

    python3 -m engine.variety show <channel>            # the history + what the next video may use
    python3 -m engine.variety record <video_dir>        # add/update a video (make.py does this after each video)
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
HISTORY_DIR = os.path.join(ROOT, "output", "history")
CHANNELS = {"kids-cartoon", "kids-education"}
MYSTERY_TYPES = ["lost_item", "mystery_visitor", "secret_surprise", "race_against_time", "puzzle_to_unlock", "helping_a_friend"]
LAST_LOC, LAST_ROTATE, LAST_MYSTERY, LAST_TEXT = 3, 2, 2, 5
EXPAND = {"where's": "where", "who's": "who", "what's": "what", "how's": "how", "it's": "it", "let's": "let"}


def path(channel):
    return os.path.join(HISTORY_DIR, f"{channel}.json")


def load(channel):
    p = path(channel)
    return json.load(open(p)) if os.path.exists(p) else {"channel": channel, "videos": []}


def _words(s):
    return re.sub(r"[^a-z0-9' ]+", " ", (s or "").lower().replace("’", "'")).split()


def hook_pattern(hook):
    """The hook title's shape: its opening word (contractions expanded) + '?' for a question."""
    w = _words(hook)
    if not w:
        return ""
    first = EXPAND.get(w[0], w[0])
    return f"{first} ...{'?' if (hook or '').strip().endswith('?') else ''}"


def caption_ending(caption):
    """The caption's closing question (the text after the emoji / the last sentence that ends with '?')."""
    cap = (caption or "").strip()
    qs = re.findall(r"[^.!?\U0001F300-\U0001FAFF☀-➿]*\?", cap)
    return qs[-1].strip() if qs else ""


def caption_pattern(caption):
    return " ".join(_words(caption_ending(caption))[:3])


def entry(script, video_dir):
    st = [sc.get("stage") or {} for sc in script.get("scenes", [])]
    return dict(video_dir=os.path.relpath(os.path.abspath(video_dir), ROOT), title=script.get("title"),
                template=script.get("template"), date=os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(video_dir)))),
                locations=sorted({s.get("set") for s in st if s.get("set")}), mystery_type=script.get("mystery_type"),
                hook_title=script.get("hook_title"), hook_pattern=hook_pattern(script.get("hook_title")),
                caption=script.get("caption"), caption_ending=caption_ending(script.get("caption")),
                caption_pattern=caption_pattern(script.get("caption")))


def earlier(channel, video_dir):
    """The channel's videos before this one (this video excluded), oldest first."""
    me = os.path.relpath(os.path.abspath(video_dir), ROOT)
    return [v for v in load(channel)["videos"] if v.get("video_dir") != me]


def check(script, video_dir):
    """-> list of issues (empty = varied enough). Only for STORY_ADVENTURE on the kids channels."""
    ch = script.get("channel", "")
    if ch not in CHANNELS or (script.get("template") or "").upper() != "STORY_ADVENTURE":
        return []
    me, old = entry(script, video_dir), earlier(ch, video_dir)
    out = []
    mt = me["mystery_type"]
    if mt not in MYSTERY_TYPES:
        out.append(f"variety: script.json \"mystery_type\" must be one of {', '.join(MYSTERY_TYPES)} (got {mt!r})")
    locs = set(me["locations"])
    for v in old[-LAST_LOC:]:
        o = set(v.get("locations") or [])
        if o and locs and (o <= locs or locs <= o):
            out.append(f"variety: locations {sorted(locs)} repeat the set of {v['video_dir']} {sorted(o)} "
                       f"(the last {LAST_LOC} videos' location sets may not be reused)")
    for v in old[-LAST_ROTATE:]:
        if locs and not (locs - set(v.get("locations") or [])):
            out.append(f"variety: no new location compared with {v['video_dir']} (use at least one set it did not use)")
    for v in old[-LAST_MYSTERY:]:
        if mt and mt == v.get("mystery_type"):
            out.append(f"variety: mystery_type {mt} was used by {v['video_dir']} (vary it: {', '.join(MYSTERY_TYPES)})")
    for v in old[-LAST_TEXT:]:
        if me["hook_pattern"] and me["hook_pattern"] == v.get("hook_pattern"):
            out.append(f"variety: hook title pattern '{me['hook_pattern']}' (\"{me['hook_title']}\") repeats "
                       f"\"{v.get('hook_title')}\" from {v['video_dir']} (start it with a different word)")
        if me["caption_ending"] and _words(me["caption_ending"]) == _words(v.get("caption_ending")):
            out.append(f"variety: caption ending \"{me['caption_ending']}\" repeats {v['video_dir']}")
        elif me["caption_pattern"] and me["caption_pattern"] == v.get("caption_pattern"):
            out.append(f"variety: caption ending pattern '{me['caption_pattern']} ...' repeats \"{v.get('caption_ending')}\" "
                       f"from {v['video_dir']} (ask a differently shaped question)")
    return list(dict.fromkeys(out))


def record(video_dir, mystery_type=None):
    """Add or update this video in output/history/<channel>.json. -> the entry (None for other channels)."""
    vd = os.path.abspath(video_dir)
    s = json.load(open(os.path.join(vd, "src", "script.json")))
    if s.get("channel") not in CHANNELS:
        return None
    if mystery_type:
        s["mystery_type"] = mystery_type
    e = entry(s, vd)
    h = load(s["channel"])
    vids = [v for v in h["videos"] if v.get("video_dir") != e["video_dir"]]
    pos = next((i for i, v in enumerate(h["videos"]) if v.get("video_dir") == e["video_dir"]), len(vids))
    vids.insert(pos, e)
    h["videos"] = vids
    os.makedirs(HISTORY_DIR, exist_ok=True)
    json.dump(h, open(path(s["channel"]), "w"), indent=1, ensure_ascii=False)
    return e


def prompt_note(channel, home_sets):
    """CREATE prompt text: the last 5 videos and what the next one may use."""
    old = load(channel)["videos"]
    if channel not in CHANNELS:
        return ""
    lines = [f"Variety (output/history/{channel}.json; the review fails a repeat): put \"mystery_type\" in script.json "
             f"(one of {', '.join(MYSTERY_TYPES)})."]
    if not old:
        return lines[0] + " No earlier videos yet."
    used_at = {}
    for i, v in enumerate(old):
        for l in v.get("locations") or []:
            used_at[l] = i
    fresh = sorted(home_sets, key=lambda l: used_at.get(l, -1))
    blocked_mt = {v.get("mystery_type") for v in old[-LAST_MYSTERY:]}
    lines.append("Last videos (newest last): " + " | ".join(
        f"[{', '.join(v.get('locations') or [])}; {v.get('mystery_type')}; hook \"{v.get('hook_title')}\"; ends "
        f"\"{v.get('caption_ending')}\"]" for v in old[-LAST_TEXT:]))
    lines.append(f"Locations: never the same set as the last {LAST_LOC} videos and at least one set new vs the last "
                 f"{LAST_ROTATE}; least recently used first: {', '.join(fresh)}.")
    lines.append(f"Mystery type: not {', '.join(sorted(x for x in blocked_mt if x)) or '-'}; free: "
                 f"{', '.join(m for m in MYSTERY_TYPES if m not in blocked_mt)}.")
    lines.append("Hook title must not start like: " + ", ".join(sorted({v.get('hook_pattern') for v in old[-LAST_TEXT:] if v.get('hook_pattern')}))
                 + ". Caption question must not start like: " +
                 ", ".join(sorted({v.get('caption_pattern') + ' ...' for v in old[-LAST_TEXT:] if v.get('caption_pattern')})) + ".")
    return "\n".join(lines)


if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "record":
        print(json.dumps(record(arg, sys.argv[3] if len(sys.argv) > 3 else None), indent=1, ensure_ascii=False))
    elif cmd == "show":
        import yaml
        c = yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"][arg]
        print(json.dumps(load(arg), indent=1, ensure_ascii=False)); print(prompt_note(arg, c.get("home_sets", [])))
