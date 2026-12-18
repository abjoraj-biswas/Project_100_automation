"""Script rules for kids stories that need no rendering (checked right after CREATE, before the build, and again by the
review). docs/style-guide.md "Show, don't tell" and the other manual-review rules:

  show_check      every character / thing / shape the narration names is on that scene's stage and in its "shows"
                  block; nothing on stage is unscripted; shows items exist in the asset list (engine/catalog.py);
                  kids-education: no other shape stands in for the lesson shape; the last scene shows the payoff
  action_check    every scene has a visible host action; at least half the scenes use a thing
  text_check      no template/section labels spoken ("What happens next?"); one third-person narrator
  metadata_check  title <= 50 characters; tags relevant, never a copy of the title, no unrelated genre tags

    python3 -m engine.story_rules <video_dir>      # prints every rule's result for src/script.json (read-only)
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import catalog as CAT  # noqa: E402

MAX_TITLE = 50
TEMPLATE_PHRASES = re.compile(
    r"\b(what happens next|what will happen next|what happened next|search round|round (one|two|three|[123])|"
    r"surprise (scene|beat|moment)|the reveal|reveal time|lesson time|the lesson is|lesson:|mystery:|hook:|"
    r"hook title|story ?adventure|question hook|split screen|one fact|family pov|parable|cold open|cliff-?hanger|"
    r"call to action|scene (one|two|three|\d+)|beat (one|two|\d+)|location (one|two|three|\d))\b", re.I)
FIRST_PERSON = re.compile(r"\b(I|I'm|I'll|I've|I'd|me|my|mine|myself|we|we're|we'll|we've|us|our|ours|let's|lets)\b")
UNRELATED_TAGS = {"bedtime": "bedtime|sleep|night|goodnight|bed", "lullaby": "lullaby|sleep|song", "sleep": "sleep|bedtime",
                  "nursery rhyme": "rhyme|song|sing", "song": "song|sing", "songs": "song|sing", "music": "song|sing|music",
                  "asmr": "asmr", "halloween": "halloween", "christmas": "christmas", "prank": "prank", "minecraft": "minecraft",
                  "roblox": "roblox", "unboxing": "unbox", "toy review": "review", "gaming": "game", "challenge": "challenge"}
GENERIC_TAG_WORDS = {"kids", "kid", "children", "child", "toddler", "toddlers", "preschool", "kindergarten", "cartoon",
                     "cartoons", "animation", "animated", "3d", "story", "stories", "storytime", "shorts", "short", "for",
                     "learning", "learn", "educational", "education", "early", "mystery", "mysteries", "adventure", "fun",
                     "funny", "cute", "family", "friendly", "baby", "babies", "lesson", "lessons", "and", "the", "a", "of",
                     "with", "to", "in", "abc", "phonics", "clue", "clues", "quest", "little", "kindness", "video", "videos",
                     "ages", "age", "years", "old", "preschoolers", "kinder", "nursery", "cbeebies", "show", "tv"}


def _shows(sc):
    return sc.get("shows") or {}


def _list(v):
    return v if isinstance(v, list) else ([v] if v else [])


def _host_actions(sc):
    st = sc.get("stage") or {}
    a = (st.get("host") or st.get("bibi") or {}).get("action", "idle")
    return [x.get("action") if isinstance(x, dict) else x for x in (a if isinstance(a, list) else [a])]


def _wide(sc):
    cam = (sc.get("stage") or {}).get("camera") or {}
    return any(c.get("shot", "wide") in ("wide", "full") for c in (cam if isinstance(cam, list) else [cam]) if isinstance(c, dict))


def _match(req, things):
    """'key' or 'key:qual' -> the staged thing it names (or None)."""
    key, _, q = str(req).partition(":")
    if key == "picture":
        key, q = f"picture:{q}", ""
    for t in things:
        if t["key"] == key and (not q or q in t["quals"] or t["label"].endswith(":" + q) or q == "round" and "circle" in t["quals"]):
            return t
    return None


def _known_item(req):
    key = str(req).partition(":")[0]
    return key in CAT.ITEMS or key == "picture" or key in CAT.addon_props() or key in ("book", "sparkles", "umbrella", "rain")


def scene_requirements(script, sc, cast=None):
    """What a scene must show: [{"what": readable, "kind": host|character|item, "label": framing label, "look"}]."""
    cast = cast or CAT.script_cast(script)
    looks = CAT.looks(script)
    things = CAT.staged(sc.get("stage"))
    out = [dict(what=[n for n, k in cast.items() if k == "host"][0] if "host" in cast.values() else "host",
                kind="host", label="host", look=looks.get("host", ""))]
    for name in _list(_shows(sc).get("characters")):
        key = cast.get(name)
        if key and key != "host":
            out.append(dict(what=name, kind="character", label=key, look=looks.get(key, name)))
    for req in _list(_shows(sc).get("items")):
        t = _match(req, things)
        key, _, q = str(req).partition(":")
        look = looks.get(key, key.replace("_", " "))
        if key == "picture":
            look = f"a picture of a {q} (on a note or in a book)"
        elif q:
            look = f"{look}; it must clearly be {('a ' + q) if q in CAT.SHAPES else q}"
        props_ = [pr if isinstance(pr, dict) else {"name": pr} for pr in (sc.get("stage") or {}).get("props") or []]
        spec_ = props_[t["index"]] if t and isinstance(t.get("index"), int) and t["index"] < len(props_) else {}
        if key == "count_card" and spec_.get("n"):
            look = (f"a white counting card with the big blue number {spec_['n']} and exactly {spec_['n']} small "
                    f"{spec_.get('thing', 'apple')} pictures under it (pictures on the card, not characters)")
        elif key != "story_item" and spec_.get("item") and str(spec_.get("item")) not in look:
            look = f"{look}, drawn here as a {spec_['item']}"      # an add-on in another form (week_calendar item paper)
        out.append(dict(what=str(req), kind="item", label=t["label"] if t else key, look=look,
                        after=t.get("after") if t else None))
    # + whatever the narration itself names (so a missing "shows" entry is still looked for)
    names = {v: k for k, v in cast.items()}
    have_c = {r["label"] for r in out if r["kind"] != "item"} | {r["what"] for r in out}
    have_i = {r["what"].partition(":")[0] for r in out if r["kind"] == "item"}
    nar = _unquoted(sc.get("narration", "")) if "_unquoted" in globals() else sc.get("narration", "")
    staged_keys = {t["key"] for t in things}
    for h in CAT.scan(nar, cast):
        if h["kind"] == "item" and h["keys"] & have_i:
            continue                     # "cookies" is already shown by the tray / jar listed in shows
        key = sorted(h["keys"] & staged_keys or h["keys"])[0]
        if h["kind"] == "char" and key != "host" and key not in have_c and names.get(key) not in have_c:
            out.append(dict(what=names.get(key, h["word"]), kind="character", label=key, look=looks.get(key, h["word"])))
            have_c.add(key)
        elif h["kind"] == "item" and key not in have_i:
            t = _match(key, things)
            out.append(dict(what=key, kind="item", label=t["label"] if t else key, look=looks.get(key, key.replace("_", " ")),
                            after=t.get("after") if t else None))
            have_i.add(key)
    return out


def show_check(script):
    """-> (issues, per-scene report). Only for kids story scripts (scenes with a stage)."""
    cast = CAT.script_cast(script)
    issues, rep = [], []
    scenes = script.get("scenes") or []
    lesson = (script.get("lesson_item") or "").strip().lower()
    for sc in scenes:
        sid = sc.get("id"); st = sc.get("stage") or {}
        sh = _shows(sc)
        things = CAT.staged(st)
        r = dict(id=sid, narration=sc.get("narration", ""), action=sh.get("action"), uses=sh.get("uses"),
                 characters=_list(sh.get("characters")), items=_list(sh.get("items")), problems=[])
        rep.append(r)
        if not st:
            continue                      # 2D-only scene: the vision check still looks at it
        if not sh:
            r["problems"].append(f"scene {sid}: no \"shows\" block (list the characters, things and action it shows)")
        char_keys = {"host": "host"}     # the host is always on the stage
        for name in r["characters"]:
            key = cast.get(name)
            if not key:
                r["problems"].append(f"scene {sid}: shows character '{name}' is not in the cast (channel friends or "
                                     f"script \"cast\": {{\"{name}\": \"<prop>\"}})")
                continue
            char_keys[key] = name
            if key != "host" and not any(t["key"] == key for t in things):
                r["problems"].append(f"scene {sid}: {name} is in shows but not on the stage (add the prop "
                                     f"\"{key.split(':')[0]}\"{', who ' + key.split(':')[1] if ':' in key else ''})")
        for t in things:
            if t["kind"] == "character" and t["key"] not in char_keys:
                r["problems"].append(f"scene {sid}: unscripted character {t['label']} is on the stage but not in shows "
                                     f"(name it in the narration and shows, or remove it)")
        named = set().union(*[h["keys"] for h in CAT.scan(sc.get("narration", ""), cast) if h["kind"].startswith("char")] or [set()])
        for t in things:     # every character on screen is named in that scene (no silent extras)
            if t["kind"] == "character" and t["key"] in char_keys and t["key"] not in named:
                nm = char_keys[t["key"]]
                r["problems"].append(f"scene {sid}: {nm} is on the stage but the narration never names {nm} (name "
                                     f"them, e.g. 'Mama Bunny smiles', or remove the prop)")
        shown = []
        for req in r["items"]:
            if not _known_item(req):
                r["problems"].append(f"scene {sid}: '{req}' is not in the asset list (engine/API.md catalogue): "
                                     f"use a story_item or another listed thing")
                continue
            t = _match(req, things)
            if not t:
                r["problems"].append(f"scene {sid}: shows '{req}' but nothing on the stage is that "
                                     f"(story_item \"item\"/\"shape\"/\"picture\", toybox \"contents\"...)")
            else:
                shown.append(t)
        card_idx = {t["index"] for t in shown}      # a counting card's things / a teaching apple come with their card
        shown_keys = {t["key"] for t in shown} | set(char_keys) | {t["key"] for t in things if t.get("with_card")
                                                                     and t["index"] in card_idx}
        shown_quals = set().union(*[t["quals"] for t in shown]) if shown else set()
        feats = CAT.SET_FEATURES.get(st.get("set", ""), {})
        spot = (st.get("host") or st.get("bibi") or {}).get("spot", "center")
        seen_words = set()
        for h in CAT.scan(sc.get("narration", ""), cast):
            w = h["word"]
            if w.lower() in seen_words:
                continue
            seen_words.add(w.lower())
            if h["kind"] == "char":
                key = next(iter(h["keys"]))
                if key not in char_keys:
                    r["problems"].append(f"scene {sid}: the narration names {w} but {w} is not shown (add them to "
                                         f"shows.characters and the stage)")
            elif h["kind"] in ("char_noun", "item"):
                if shown_keys & h["keys"]:
                    continue
                f = feats.get(w.lower(), "missing") if w.lower() in feats else "missing"
                if f != "missing" and (_wide(sc) or f is None or f == spot):
                    continue
                r["problems"].append(f"scene {sid}: the narration says '{w}' but no {w} is shown (put it on the stage "
                                     f"and in shows.items, or change the words)")
            elif h["kind"] == "shape":
                if not (h["keys"] & shown_quals):
                    r["problems"].append(f"scene {sid}: the narration says '{w}' but nothing {w}-shaped is shown "
                                         f"(e.g. shows.items \"window:{next(iter(h['keys']))}\")")
        if lesson in CAT.SHAPES:
            for t in things:
                bad = (t["quals"] & set(CAT.SHAPES)) - {lesson, "rectangle" if lesson == "square" else ""}
                if t["key"] in ("sparkles", "floating_stars") and lesson != "star":
                    bad = bad | {"star"}
                if bad:
                    r["problems"].append(f"scene {sid}: {t['label']} shows a {'/'.join(sorted(bad))} in a {lesson} lesson "
                                         f"(no other shape may stand in for the {lesson})")
        issues += r["problems"]
    payoff = str(script.get("payoff") or "").strip()
    if scenes and any(sc.get("stage") for sc in scenes):
        last = scenes[-1]
        if not payoff:
            issues.append("no \"payoff\": name the reveal thing (e.g. \"cake\") that the last scene shows (the Short "
                          "ends on it and loops)")
        elif not any(str(x).partition(":")[0] == payoff.partition(":")[0] for x in _list(_shows(last).get("items"))) \
                or not _match(payoff, CAT.staged(last.get("stage"))):
            issues.append(f"ending: the last scene must show the payoff '{payoff}' (on its stage and in shows.items) so "
                          f"the Short ends on the reveal")
    return issues, rep


def action_check(script):
    """Every scene: a visible host action (shows.action, one of ACTIVE_ACTIONS, on the stage); at least half the
    scenes: the host uses a thing (shows.uses = an item in shows.items, near the host, with an interacting action)."""
    issues, n_use = [], 0
    scenes = [sc for sc in script.get("scenes") or [] if sc.get("stage")]
    for sc in scenes:
        sid = sc.get("id"); sh = _shows(sc); acts = _host_actions(sc)
        a = sh.get("action")
        if not a:
            issues.append(f"scene {sid}: no shows.action (the visible action: walk, reach, open_lid, point, jump, pick_up...)")
        elif a not in CAT.ACTIVE_ACTIONS:
            issues.append(f"scene {sid}: action '{a}' is just standing/waving (use a visible action: "
                          f"{', '.join(sorted(CAT.ACTIVE_ACTIONS & {'walk', 'reach', 'pick_up', 'hold_up', 'open_lid', 'peek', 'point', 'jump', 'give', 'read', 'tiptoe', 'dance'}))})")
        elif a not in acts:
            issues.append(f"scene {sid}: shows.action '{a}' is not the host's stage action ({', '.join(acts)})")
        if not any(x in CAT.ACTIVE_ACTIONS for x in acts):
            issues.append(f"scene {sid}: the host only does {', '.join(acts)} (needs a visible action)")
        # actions that only read with the right thing beside the host
        props = [pr for pr in (sc.get("stage") or {}).get("props") or [] if isinstance(pr, dict)]
        if "peek" in acts:
            tgt = next((pr for pr in props if pr.get("name") not in ("grownup",) and abs(float(pr.get("dx", 0) or 0)) > 0.05), None)
            if tgt is None or tgt.get("place") == "wall" or tgt.get("item") in ("window", "tiles"):
                issues.append(f"scene {sid}: 'peek' leans down to look INTO a thing beside the host (jar, box, toybox, "
                              f"book, basket on the floor/table): a wall thing or none does not read; use point/reach for a window")
        if {"walk", "hop", "tiptoe"} & set(acts) and any(pr.get("name") == "grownup" and pr.get("move") not in ("hold_paw",)
                                                          and re.search(r"\b(mama|grandpa)\b[^.!?]*\b(and|with)\b[^.!?]*\b(hop|walk|tiptoe|go|went|follow)", sc.get("narration") or "", re.I)
                                                          for pr in props):
            issues.append(f"scene {sid}: the narration has the grown-up going along, but the grown-up stands still: "
                          f"give the grownup \"move\": \"hold_paw\" (she walks along hand in hand)")
        if any(pr.get("name") == "grownup" and pr.get("move") == "hold_paw" for pr in props) and \
                set(acts) - {"idle", "nod", "walk", "hop", "tiptoe", "run", "think", "look_far", "look_around", "listen"}:
            issues.append(f"scene {sid}: the grown-up holds the host's paw, but '{', '.join(acts)}' needs the host's paws "
                          f"(she lets go in 3D): use hold_paw only with walk/hop/tiptoe/idle, else her move \"idle\" or \"wave\"")
        things = CAT.staged(sc.get("stage"))
        # a friend's action in the narration ("Button dances", "Dot waves") needs that friend moving on screen
        fv = re.search(r"\b([A-Z][a-z]+)\s+(dances|dance|waves|hops|jumps|claps|spins|flaps|wiggles)\b", _unquoted(sc.get("narration")))
        if fv and fv.group(1).lower() not in ("bibi", "hoot", "mama", "grandpa", "sam"):
            friends = [pr for pr, t in zip(props, CAT.staged({"props": props})) if t["kind"] == "character" and pr.get("name") != "grownup"]
            still = lambda pr: pr.get("move", "idle") in ("idle", None, "") and all(k[1] in ("idle", "look") for k in pr.get("keys") or [[0, "idle"]])
            if friends and all(still(pr) for pr in friends):
                issues.append(f"scene {sid}: the narration says '{fv.group(0)}' but the friend stands still: give it a move "
                              f"(toy_robot keys [[0, \"dance\"]], duck move \"flap\"/\"hop\"...) or change the words")
        u = _list(sh.get("uses"))
        if u and any(_match(x, things) and _match(x, things)["near"] for x in u) and any(x in CAT.INTERACT_ACTIONS for x in acts):
            n_use += 1
    need = (len(scenes) + 1) // 2
    if scenes and n_use < need:
        issues.append(f"only {n_use} of {len(scenes)} scenes show the host using a thing (need {need}: shows.uses = a "
                      f"thing next to the host or in its paw, with reach/pick_up/hold_up/open_lid/peek/give/point/read)")
    return issues, dict(scenes_using_a_thing=n_use, need=need)


def _unquoted(text):
    return re.sub(r"[\"“][^\"”]*[\"”]", " ", text or "")


def text_check(script):
    issues = []
    for sc in script.get("scenes") or []:
        for field in ("narration", "bubble"):
            m = TEMPLATE_PHRASES.search(str(sc.get(field) or ""))
            if m:
                issues.append(f"scene {sc.get('id')}: template phrase '{m.group(0)}' in the {field} (say what happens "
                              f"instead; format/section labels are never spoken or shown)")
        m = FIRST_PERSON.search(_unquoted(sc.get("narration", "")))
        if m:
            issues.append(f"scene {sc.get('id')}: narrator says '{m.group(0)}' (one third-person narrator: \"Hoot and "
                          f"Grandpa Owl look\"; a character's own words go in \"quotes\" or the bubble)")
    sc1 = (script.get("scenes") or [None])[0]
    if sc1 and (script.get("template") or "").upper() == "STORY_ADVENTURE" and len(script.get("scenes")) > 1:
        rate = 0.36 if str(script.get("character") or "").lower().startswith("hoot") else 0.44
        words = len(re.findall(r"[A-Za-z0-9']+", sc1.get("narration", "")))
        need = 5 if rate < 0.4 else 4
        if words < need:       # the engine pads scene 1 by at most ~0.5 s (no pause over 1 s): 2.5 s needs the words
            issues.append(f"scene 1: '{sc1.get('narration', '')}' is {words} words: scene 1 must last >= 2.5 s so its "
                          f"action reads; use a {need}-5 word mystery line (still <= 5 words)")
    for f in ("hook_title", "caption"):
        m = TEMPLATE_PHRASES.search(str(script.get(f) or ""))
        if m:
            issues.append(f"template phrase '{m.group(0)}' in the {f}")
    return issues


def _norm(s):
    return re.sub(r"[^a-z0-9 ]+", "", (s or "").lower()).strip()


def metadata_check(script, video_dir=None):
    issues = []
    title = (script.get("title") or "").strip()
    if video_dir and os.path.exists(os.path.join(video_dir, "title.txt")):
        title = open(os.path.join(video_dir, "title.txt")).read().strip().splitlines()[0] if open(os.path.join(video_dir, "title.txt")).read().strip() else title
    if len(title) > MAX_TITLE:
        issues.append(f"title is {len(title)} characters (max {MAX_TITLE}): \"{title}\"")
    tags = []
    for p in ([os.path.join(video_dir, "tags.txt")] if video_dir else []):
        if os.path.exists(p):
            tags = [t.strip() for t in open(p).read().replace(",", "\n").splitlines() if t.strip()]
    tags = tags or list(script.get("tags") or [])
    content = " ".join([title, script.get("topic", ""), script.get("hook_title", ""), script.get("caption", ""),
                        script.get("series", ""), script.get("mystery_type", ""), script.get("lesson_item", ""),
                        json.dumps(script.get("ledger") or {})] +
                       [f"{sc.get('narration', '')} {sc.get('visual', '')} {(sc.get('stage') or {}).get('set', '')}"
                        for sc in script.get("scenes") or []]).lower().replace("_", " ")
    cwords = set(re.findall(r"[a-z0-9]+", content))
    cwords |= {w[:-1] for w in cwords if w.endswith("s")} | {w + "s" for w in cwords}
    nt = _norm(title)
    for tag in tags:
        t = _norm(tag)
        if not t:
            continue
        if t == nt or (len(t) > 12 and (t in nt or nt in t)):
            issues.append(f"tag \"{tag}\" just repeats the title")
            continue
        for g, need in UNRELATED_TAGS.items():
            if re.search(r"\b" + g + r"\b", t) and not re.search(need, content):
                issues.append(f"tag \"{tag}\" is unrelated to this video (it is not a {g} video)")
                break
        else:
            words = [w for w in t.split() if w not in GENERIC_TAG_WORDS and not w.isdigit()]
            if words and not any(w in cwords for w in words):
                issues.append(f"tag \"{tag}\" has nothing to do with this video's story")
    if video_dir and not tags:
        issues.append("no tags (tags.txt: 12-15 relevant tags)")
    return issues


# what the narration says the HOST does -> the host action(s) that show it (any one of them)
HOST_VERBS = [
    (r"\bopens?\b|\bopening\b|lifts? (up )?the lid|lifts? the lid|takes? the lid off", {"open_lid"}),
    (r"\bpicks? up\b|\bpicking up\b", {"pick_up"}),
    (r"\breads?\b(?! (the )?(clue|sign)s? aloud)|\breading\b", {"read"}),
    (r"\bpeeks?\b|\bpeeking\b|looks? (inside|into)\b", {"peek"}),
    (r"\bjumps?\b|\bjumping\b", {"jump"}),
    (r"\btiptoes?\b|\btip-?toe", {"tiptoe"}),
    (r"\bgives?\b|\bhands? (it|the|her|his)\b", {"give", "bring"}),
    (r"\bdances?\b|\bdancing\b", {"dance"}),
    (r"\bhops?\b|\bhopping\b", {"hop", "jump"}),
    (r"\bwalks?\b|\bwalking\b", {"walk", "hop", "tiptoe", "bring"}),
    (r"\bholds? up\b|\bshows?\b", {"hold_up", "point", "give"}),
]


def verb_check(script):
    """'Bibi opens the box' needs open_lid on that scene's stage (the review's independent check reads it the same
    way): every verb the narration gives the host (by name, or 'she/he' after it) is one of the host's actions."""
    issues = []
    cast = CAT.script_cast(script)
    names = [n for n, k in cast.items() if k == "host"] or [script.get("character") or "Bibi"]
    first = {n.split()[-1] for n in names} | {n.split()[0] for n in names}
    subj = "|".join(re.escape(n) for n in sorted(first | {"she", "he"}, key=len, reverse=True))
    for sc in script.get("scenes") or []:
        if not sc.get("stage"):
            continue
        acts = set(_host_actions(sc))
        nar = _unquoted(sc.get("narration", ""))
        # the clause right after the host's name (up to the next . ! ? , or "and <Name>")
        for m in re.finditer(rf"\b(?:{subj})\b((?:\s+(?:and|then|quickly|slowly|gently|softly|carefully|happily))*\s+[^.!?,;]{{0,40}})",
                             nar, re.I):
            clause = m.group(1)
            if re.search(r"\b(help|let|lets|watch|see|can you|will you)\s*$", nar[:m.start()], re.I):
                continue          # "Can you help Hoot read?" asks the child: not something the host does on screen
            for pat, need in HOST_VERBS:
                v = re.match(rf"\s*(?:(?:and|then|quickly|slowly|gently|softly|carefully|happily)\s+)*(?:{pat})", clause, re.I)
                if v and not (need & acts):
                    issues.append(f"scene {sc.get('id')}: the narration says the host '{v.group(0).strip()}' but the host "
                                  f"action is {', '.join(sorted(acts))}: use {' / '.join(sorted(need))} (or change the words)")
                    break
    return issues


def all_checks(script, video_dir=None):
    """-> (issues, facts) for a kids STORY_ADVENTURE script (used before the build and by the review)."""
    import copy
    from engine import counting
    script = copy.deepcopy(script)
    counting.expand(script)              # "count": {"n", "thing"} -> the counting card the engine will place
    si, rep = show_check(script)
    ai, af = action_check(script)
    ai = ai + verb_check(script)
    ti = text_check(script)
    mi = metadata_check(script, video_dir)
    from engine import capabilities, narration_check
    ci = capabilities.check(script)                                     # the engine can stage every scene
    ni = narration_check.check(script, CAT.script_cast(script))         # natural narration + letter/sound lessons
    ki = counting.check(script)                                         # spoken counts = card = things on stage
    ei = capabilities.event_check(script)                               # every action / feeling / event is stageable
    return si + ai + ti + mi + ci + ni + ki + ei, dict(show=rep, action=af, show_issues=si, action_issues=ai,
                                                       text_issues=ti, metadata_issues=mi, capability_issues=ci,
                                                       narration_issues=ni, count_issues=ki, event_issues=ei)


if __name__ == "__main__":
    vd = os.path.abspath(sys.argv[1])
    s = json.load(open(os.path.join(vd, "src", "script.json")))
    iss, f = all_checks(s, vd)
    print(json.dumps(dict(issues=iss, n=len(iss)), indent=1, ensure_ascii=False))
