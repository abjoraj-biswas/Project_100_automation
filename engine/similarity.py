"""How similar is a new kids script to the channel's last 10 videos? A 0-100 score, from the script alone (no Claude, no
rendering). engine/history.py `check` runs it at the script stage; status.json reports it as "similarity".

    python3 -m engine.similarity <video_dir>          # this script against the last 10 videos before it
    python3 -m engine.similarity --matrix <channel>   # the last 10 videos against each other (for tuning)

Points (two videos that agree on everything = 100):
    topic      30   shared topic words; the same lesson category (counting, letters...) counts at least 60 %
    ending     20   same ending type (ENDINGS)
    mystery    15   same mystery_type
    locations  15   shared sets / all sets of both
    characters 10   shared side characters / all side characters of both
    hook        5   same hook-title pattern (its opening word)
    host        5   same host (one host per channel, so these points are nearly always there)
A score over MAX_SCORE against any of the last LAST videos fails the script. On top of it: a cake / birthday ending is
allowed at most once in CAKE_EVERY videos.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import variety  # noqa: E402

LAST = 10             # videos of the channel a new script is compared with
MAX_SCORE = 54        # a higher score is a repeat (the known repeats score 58 and 69, every other video <= 50)
CAKE_EVERY = 10       # at most 1 cake / birthday ending in this many videos
WEIGHTS = dict(topic=30, ending=20, mystery=15, locations=15, characters=10, hook=5, host=5)
ENDINGS = {
    "found_item": "the lost thing is found and shown",
    "solved_puzzle": "the puzzle, lock or riddle is solved on screen",
    "helping_a_friend": "the host helps a friend and the friend is happy",
    "game": "everybody plays a little game together",
    "song_moment": "a happy dance / clap-along moment with music notes",
    "picnic": "a picnic on the blanket together",
    "surprise_visitor": "a friend who was not seen before turns up",
    "cake_birthday": "a cake or a birthday (at most 1 video in 10)",
}
CATEGORIES = {       # lesson category, from the topic's words (kids-education)
    "counting": r"\bcount|\bnumbers?\b|\b(how many|one to|1 to)\b|\bnumber \d",
    "letters": r"\bletters?\b|\balphabet\b",
    "shapes": r"\bshapes?\b|\bsquares?\b|\bcircles?\b|\btriangles?\b|\brectangles?\b",
    "colours": r"\bcolou?rs?\b|\brainbow\b",
    "opposites": r"\bopposites?\b|\bbig and (the )?small|\bbig box\b|\bup and down\b|\bfast and slow\b|\bday and night\b",
    "manners": r"\bmanners?\b|\bplease\b|\bthank you\b|\bsorry\b|\btaking turns\b|\bsharing\b|\blitter\b|\btidy",
    "feelings": r"\bfeel(ing|ings)?\b|\bshy\b|\bcalm\b|\bproud\b|\bexcited\b",
    "animals": r"\banimals?\b|\bfrog life\b|\boctopus\b|\bbees?\b|\bturtles?\b|\bducks? (walk|feet)",
    "weather": r"\bweather\b|\brain\b|\bclouds?\b|\bwind\b|\bsunny\b",
    "healthy_habits": r"\bhealthy\b|\bwash|\bteeth\b|\bbrush|\bfruit\b|\bexercise\b|\bsleep\b",
}
STOP = set("a an the and or of to in on for with is are it its his her their how what who where which why from by at as "
           "one two into out up that this be do does not but then than bibi bibis hoot hoots professor video lesson kids "
           "story mystery lost missing little".split())


def _words(s):
    w = re.findall(r"[a-z0-9]+", (s or "").lower().replace("'", ""))
    return {x[:-1] if len(x) > 3 and x.endswith("s") else x for x in w if x not in STOP}


def category(text):
    for k, rx in CATEGORIES.items():
        if re.search(rx, text or "", re.I):
            return k
    return None


def _props(sc):
    return [{"name": p} if isinstance(p, str) else p for p in (sc.get("stage") or {}).get("props") or []]


def _has_cake(sc):
    return any(p.get("item") == "cake" or p.get("contents") == "cake" for p in _props(sc))


def ending_of(script):
    """The ending type the last 3 scenes really show. A cake / birthday is always reported as one, whatever the script
    declares; otherwise the declared "ending_type", else a guess (older scripts have none)."""
    last = (script.get("scenes") or [])[-3:]
    if not last:
        return None
    text = " ".join(sc.get("narration", "") for sc in last).lower()
    if str(script.get("payoff") or "").startswith("cake") or any(_has_cake(sc) for sc in last) or \
            re.search(r"\b(cake|birthday)\b", text):
        return "cake_birthday"
    if script.get("ending_type") in ENDINGS:
        return script["ending_type"]
    names = {p.get("name") for sc in last for p in _props(sc)}
    if names & {"picnic_blanket", "share_picnic"}:
        return "picnic"
    if "music_notes" in names or re.search(r"\b(song|sings?|dances?|dancing)\b", text):
        return "song_moment"
    if re.search(r"\b(game|play|plays|hide-and-seek)\b", text):
        return "game"
    if re.search(r"\b(unlock\w*|opens?|solved|puzzle)\b", text):
        return "solved_puzzle"
    if re.search(r"\b(helps?|helped|helper|hugs?|gives?|thank)\b", text):
        return "helping_a_friend"
    return "found_item"


def ending_issues(script, want=None):
    """The declared ending_type is a known one, is what the last scenes show, and is the planned one."""
    out, et = [], script.get("ending_type")
    last = (script.get("scenes") or [])[-3:]
    before = (script.get("scenes") or [])[:-3]
    if et not in ENDINGS:
        return [f"ending: script.json \"ending_type\" must be one of {', '.join(ENDINGS)} (got {et!r})"]
    names = {p.get("name") for sc in last for p in _props(sc)}
    if et != "cake_birthday" and ending_of(script) == "cake_birthday":
        out.append(f"ending: ending_type is {et} but the last 3 scenes show or name a cake / birthday: end on {ENDINGS[et]}")
    if et == "picnic" and "picnic_blanket" not in names:
        out.append("ending: a picnic ending needs the prop picnic_blanket in one of the last 3 scenes")
    if et == "song_moment" and not ("music_notes" in names and
                                    re.search(r"\"(dance|clap)\"", json.dumps([sc.get("stage") for sc in last]))):
        out.append("ending: a song_moment ending needs the prop music_notes and a host action dance or clap in the last 3 scenes")
    if et == "surprise_visitor":
        from engine import catalog as CAT
        who = lambda scs: {t["key"] for sc in scs for t in CAT.staged(sc.get("stage")) if t["kind"] == "character"}
        if not who(last) - who(before):
            out.append("ending: a surprise_visitor ending needs a friend in the last 3 scenes who is in no earlier scene")
    if want and et != want:
        out.append(f"ending: the topic plan asks for a {want} ending ({ENDINGS[want]}), the script has {et}")
    return out


def facts(script):
    """What the score compares; engine/history.py stores it on every ledger line as "facts"."""
    from engine import catalog as CAT
    scenes = script.get("scenes") or []
    side = {t["key"] for sc in scenes for t in CAT.staged(sc.get("stage")) if t["kind"] == "character"}
    topic = script.get("topic") or ""
    host = str(script.get("character") or script.get("host") or "").lower()
    return dict(host=next((h for h in ("bibi", "hoot") if h in host), host or None), mystery_type=script.get("mystery_type"),
                locations=sorted({(sc.get("stage") or {}).get("set") for sc in scenes} - {None}),
                characters=sorted(side), ending_type=ending_of(script),
                hook_pattern=variety.hook_pattern(script.get("hook_title")),
                category=script.get("lesson_category") or category(topic) or category(script.get("title")))


def _jac(a, b):
    a, b = set(a or []), set(b or [])
    return len(a & b) / len(a | b) if a and b else 0.0


def score(a, b):
    """-> (0-100, {part: points}) for two ledger entries (with "topic" and "facts")."""
    fa, fb = a.get("facts") or {}, b.get("facts") or {}
    same = lambda k: float(bool(fa.get(k)) and fa.get(k) == fb.get(k))
    ta, tb = _words(a.get("topic")), _words(b.get("topic"))
    topic = 2 * len(ta & tb) / (len(ta) + len(tb)) if ta and tb else 0.0
    if same("category"):
        topic = max(topic, 0.6)
    part = dict(topic=topic, ending=same("ending_type"), mystery=same("mystery_type"),
                locations=_jac(fa.get("locations"), fb.get("locations")),
                characters=_jac(fa.get("characters"), fb.get("characters")), hook=same("hook_pattern"), host=same("host"))
    pts = {k: round(WEIGHTS[k] * v, 1) for k, v in part.items()}
    return round(sum(pts.values())), pts


def compare(me, olds):
    """`me` against the last LAST of `olds` (oldest first, all with facts). -> (issues, status.json block)"""
    recent = [e for e in olds if e.get("facts")][-LAST:]
    rows = sorted(((*score(me, e), e) for e in recent), key=lambda r: -r[0])
    issues = []
    for sc, pts, e in rows:
        if sc > MAX_SCORE:
            why = ", ".join(f"{k} {v:g}/{WEIGHTS[k]}" for k, v in sorted(pts.items(), key=lambda x: -x[1]) if v)
            issues.append(f"similarity {sc}/100 vs {e.get('video_dir')} ('{e.get('title')}'), max {MAX_SCORE}: {why}. "
                          f"Change the parts with the most points")
    ending = (me.get("facts") or {}).get("ending_type")
    cakes = [e for e in recent[-(CAKE_EVERY - 1):] if e["facts"].get("ending_type") == "cake_birthday"]
    if ending == "cake_birthday" and cakes:
        issues.append(f"cake / birthday ending: {cakes[-1].get('video_dir')} already ended that way (at most 1 in "
                      f"{CAKE_EVERY} videos): end another way ({', '.join(k for k in ENDINGS if k != 'cake_birthday')})")
    top = rows[0] if rows else None
    return issues, dict(score=top[0] if top else 0, max_allowed=MAX_SCORE, compared_with=len(recent),
                        closest=top[2].get("video_dir") if top else None, closest_title=top[2].get("title") if top else None,
                        points=top[1] if top else {}, ending_type=ending,
                        all=[dict(video=e.get("video_dir"), score=s) for s, _, e in rows])


def main():
    from engine import history
    if sys.argv[1] == "--matrix":
        es = [e for e in history.entries(sys.argv[2]) if e.get("facts")]
        for i, e in list(enumerate(es))[-LAST:]:
            _, r = compare(e, es[:i])
            print(f"{r['score']:>3} {e['video_dir'][7:]:<38} {str(e['facts']['ending_type']):<17} closest "
                  f"{str(r['closest'])[7:]} {r['points']}")
        return
    vd = os.path.abspath(sys.argv[1])
    iss, r = compare(history.load_entry(vd), history.earlier(vd))
    print(json.dumps(dict(issues=iss, **r), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
