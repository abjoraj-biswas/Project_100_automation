"""What the 3D engine can actually stage, read from the engine's own code (no Blender needed), and a script check
against it. The script writer gets the list (engine/API.md "What the engine can stage", AUTO:capabilities) and every
kids scene is checked against it when the script is written, before any render: a scene that asks for something the
engine cannot stage goes back to REWRITE (make.py SHOW CHECK runs engine/story_rules.py, which calls check()).

    python3 -m engine.capabilities                 # prints the list (markdown)
    python3 -m engine.capabilities <video_dir>     # checks that video's script against it
"""
import ast, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BR = os.path.join(ROOT, "engine", "blender_render.py")
ADDONS = os.path.join(ROOT, "engine", "addons", "3d")

PLACES = ("table", "floor", "wall", "hand", "paws")            # story_item "place"
# story_item things that have a lid / open (open_lid, "contents"); add-ons listed by name
OPENABLE = {"box", "gift_box", "cookie_jar", "toybox", "book"}
# narration that puts a thing somewhere it can lie / be found (a paw-held prop cannot be there)
LIES_RE = re.compile(r"\b(on|under|behind|beside|by|in|into|near) (the|a|his|her|their) (floor|ground|grass|table|box|basket|"
                     r"bed|rug|path|counter|shelf|sand|mud)\b|\b(lies|lying|lay|left|dropped|hidden|hides|trail|follow|"
                     r"spots?|finds?|found)\b", re.I)


def _br_tree():
    return ast.parse(open(BR, encoding="utf-8").read())


def _const(name):
    """A module-level constant of blender_render.py (list / set / dict literal)."""
    for n in _br_tree().body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets):
            try:
                return ast.literal_eval(n.value)
            except ValueError:
                return None
    return None


def _addons():
    """{name: {"kind": prop|action, "doc": str, "moves": [...], "float": bool}} from engine/addons/3d/*.py."""
    out = {}
    for f in sorted(glob.glob(os.path.join(ADDONS, "[a-z]*.py"))):
        name = os.path.basename(f)[:-3]
        try:
            tree = ast.parse(open(f, encoding="utf-8").read())
        except SyntaxError:
            continue
        doc = ast.get_docstring(tree) or ""
        kind = "prop"
        for n in tree.body:
            if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "KIND" for t in n.targets):
                try:
                    kind = ast.literal_eval(n.value)
                except ValueError:
                    pass
        src = open(f, encoding="utf-8").read()
        moves = set(re.findall(r'move\s*==\s*"(\w+)"', src))
        for grp in re.findall(r'move\s+in\s+\(([^)]*)\)', src):
            moves |= set(re.findall(r'"(\w+)"', grp))
        m = re.search(r"\bmove:\s*(.+?)(?=\n\s*\n|\n\S|\Z)", doc, re.S)
        if m:
            for x in m.group(1).split("|"):
                tok = re.split(r"[\s(:]", x.strip())[0]
                if re.fullmatch(r"[a-z_]+", tok or ""):
                    moves.add(tok)
        moves = sorted(moves)
        out[name] = dict(kind=kind, doc=" ".join(doc.split())[:160], moves=moves,
                         float=bool(re.search(r'\bFloats\b|"z":|\bhovers?\b|in the air', doc)))
    return out


def _builtin_props():
    """{name: first docstring line} of blender_render.py prop_<name> functions."""
    out = {}
    for n in _br_tree().body:
        if isinstance(n, ast.FunctionDef) and n.name.startswith("prop_"):
            out[n.name[5:]] = " ".join((ast.get_docstring(n) or "").split())[:120]
    return out


def _story_items():
    from engine import catalog
    src = open(os.path.join(ADDONS, "story_item.py"), encoding="utf-8").read()
    items = sorted(set(re.findall(r'item == "(\w+)"', src)) | set(re.findall(r'item in \(([^)]*)\)', src) and
                   re.findall(r'"(\w+)"', " ".join(re.findall(r'item in \(([^)]*)\)', src)))))
    return [i for i in items if i in catalog.ITEMS or i in ("cookies",)] or ["cookie_jar", "note", "book", "key", "cake",
                                                                                 "gift_box", "box", "window", "tiles", "tray"]


def capabilities():
    from engine import catalog
    ad = _addons()
    actions = sorted(set(_const("ACTIONS") or []) | {k for k, v in ad.items() if v["kind"] == "action"})
    props = _builtin_props()
    props.update({k: v["doc"] for k, v in ad.items() if v["kind"] != "action"})
    in_paw = sorted(_const("IN_PAW") or [])
    return dict(
        actions=actions,
        props=sorted(props),
        in_paw=in_paw,                                                   # always in the host's paw: never on the floor
        floating=sorted(k for k, v in ad.items() if v["kind"] != "action" and v["float"]),
        openable=sorted(OPENABLE),
        story_items=_story_items(),
        places=list(PLACES),
        moves={k: v["moves"] for k, v in ad.items() if v["kind"] != "action" and v["moves"]},
        characters={k: v[0] or v[1] for k, v in catalog.CHARACTERS.items()},
        effects=sorted(catalog.ATMOSPHERE),
        hand_actions=sorted(_const("HAND_ACTS") or []),
        count_things=sorted(_count_things()),
        events={k: v[3] for k, v in WORDS.items()},
    )


def _count_things():
    from engine import counting
    return counting.THINGS.keys()


def doc():
    c = capabilities()
    mv = "; ".join(f"`{k}`: {', '.join(v)}" for k, v in c["moves"].items())
    return "\n".join([
        "Every kids scene is checked against this list when the script is written (before any render); a scene that "
        "asks for something not here goes back to REWRITE.",
        f"- **Host actions** ({len(c['actions'])}): " + ", ".join(c["actions"]),
        f"- **Things the host can only HOLD** (always in the paw; never on the floor, a table or a trail, `dx`/`dy` do "
        f"not move them): " + ", ".join(c["in_paw"]),
        "- **Things that can lie on the floor / stand on a table / hang on the wall / be held**: `story_item` items "
        f"({', '.join(c['story_items'])}) with `place` {' | '.join(c['places'])}; `loose_toy` (ball, teddy, block...) "
        "on the floor or in the paws",
        "- **Things that open** (open_lid, `contents` inside): " + ", ".join(c["openable"]),
        "- **Things that float** (cards, letters, numbers, friends in the air; keep them <= 0.95 m high, beside the "
        "host, never in front of a face): " + ", ".join(c["floating"]),
        "- **Characters** (prop -> who): " + ", ".join(f"`{k}` {v}" for k, v in c["characters"].items()),
        "- **Character moves** (`move`): " + mv,
        "- **Effects** (atmosphere props): " + ", ".join(c["effects"]),
        f"- **Hand actions** (the staging precheck needs the acting paw in frame, uncovered, within reach and holding "
        f"its pose >= 0.5 s): " + ", ".join(c["hand_actions"]),
        "- **Kid actions with their own look and sound**: knock (needs `kid_door` beside the host; three taps with a "
        "soft knock sound, the door shakes), giggle (paws to the mouth, bounce, giggle sound), laugh (head back, paws "
        "on the tummy, bigger bounce, giggle sound), smile (closed mouth to an open grin, cheeks round up), wave, nod, "
        "clap, hug (steps into a friend beside the host), give (the thing in the paw, a story_item `place: hand`, "
        "moves over to the friend beside the host), bring (walks it over to the friend, then hands it over). The "
        "hand-over is placed by the engine: no `give_to` needed.",
        "- **Counting** (built by code): a counting scene writes only `\"count\": {\"n\": 7, \"thing\": \"duck\"}` "
        f"(n 1-20; things: {', '.join(c['count_things'])}); the engine places the card with the big number and "
        "exactly n things in even rows beside the host. Never place a count_card by hand. The narration's numbers "
        "and things must match it (\"seven ducks\"; counting aloud ends on n).",
        "- **Words the narration may use only when the stage shows them** (checked before any render; a line that "
        "names something with no way to show it goes back to REWRITE): " +
        "; ".join(f"{k}: {v}" for k, v in c["events"].items()),
        "- **Logic**: a thing that is \"brought\" / \"carried\" is in the host's paw (story_item `place: hand`) "
        "with `bring` / `carry`, never already standing there; a friend that \"arrives\" / \"appears\" / "
        "\"pops up\" enters in that scene (a move ending in _in, fly_in, drift_in, rise, hop_over) or was not in the "
        "scene before.",
    ])


def check(script):
    """-> [issues]: scenes that ask for something the engine cannot stage."""
    c = capabilities()
    acts, props, in_paw = set(c["actions"]), set(c["props"]), set(c["in_paw"])
    issues = []
    for sc in script.get("scenes", []):
        sid = sc.get("id"); st = sc.get("stage") or {}
        nar = sc.get("narration") or ""
        host = st.get("host") or st.get("bibi") or {}
        ha = host.get("action", "idle")
        ha = [ha] if isinstance(ha, str) else [a.get("action") if isinstance(a, dict) else a for a in (ha or [])]
        for a in ha:
            if a and a not in acts:
                issues.append(f"scene {sid}: the engine has no host action '{a}' (actions: engine/API.md "
                              f"\"What the engine can stage\")")
        prs = [p if isinstance(p, dict) else {"name": p} for p in st.get("props") or []]
        holds = {"hold_up", "give", "snack_wave", "eat", "carry", "pour", "brush_teeth", "umbrella", "hop", "listen", "pat_dry"}
        paw_busy = any(p.get("name") == "grownup" and p.get("move") == "hold_paw" for p in prs)
        for p in prs:
            nm = p.get("name")
            if nm not in props:
                issues.append(f"scene {sid}: the engine has no prop '{nm}'")
                continue
            if nm in in_paw:
                word = nm.replace("_", " ")
                placed = any(k in p for k in ("dx", "dy", "place", "pos"))
                said_there = bool(re.search(rf"\b{word}s?\b", nar, re.I)) and bool(LIES_RE.search(nar))
                if placed or said_there or paw_busy or not (set(ha) & holds):
                    why = ("it is given a place (dx/dy)" if placed else "the narration has it lying / found somewhere"
                           if said_there else "a grown-up holds the host's paw" if paw_busy
                           else f"the host's action ({', '.join(ha)}) does not hold it")
                    issues.append(f"scene {sid}: '{nm}' is always held in the host's paw ({why}): the engine cannot put "
                                  f"it on the floor, a table or a trail. Use a thing that can lie somewhere (a story_item "
                                  f"or loose_toy, place floor/table), or have the host hold it up (hold_up / give)")
            if nm == "story_item":
                it, pl = p.get("item"), p.get("place")
                if it and it not in c["story_items"]:
                    issues.append(f"scene {sid}: story_item has no item '{it}' (items: {', '.join(c['story_items'])})")
                if pl and pl not in PLACES:
                    issues.append(f"scene {sid}: story_item place '{pl}' does not exist (places: {', '.join(PLACES)})")
            mv = p.get("move")
            if mv and nm in c["moves"] and mv not in c["moves"][nm]:
                issues.append(f"scene {sid}: '{nm}' has no move '{mv}' (moves: {', '.join(c['moves'][nm])})")
        chars = [p for p in prs if p.get("name") in c["characters"] or p.get("name", "").startswith("grownup")
                 or p.get("name") == "grownup"]
        if set(ha) & {"give", "bring"}:
            if not any(p.get("name") == "story_item" and p.get("place") == "hand" for p in prs):
                issues.append(f"scene {sid}: give / bring hand over the thing in the host's paw: put it on the stage as "
                              f"a story_item with \"place\": \"hand\"")
            if not any(isinstance(p.get("dx"), (int, float)) and p.get("move") != "hold_paw" for p in chars):
                issues.append(f"scene {sid}: give / bring need the friend who receives it beside the host (dx)")
        if "knock" in ha and not any(p.get("name") in ("kid_door", "door") for p in prs):
            issues.append(f"scene {sid}: knock needs a door beside the host: the prop kid_door (dx 0.35-0.5)")
        if "pat_dry" in ha and not any(p.get("name") == "towel_in_hands" for p in prs):
            issues.append(f"scene {sid}: pat_dry needs the towel: add the prop towel_in_hands (no dx / dy)")
        if "open_lid" in ha:
            things = {p.get("item") if p.get("name") == "story_item" else p.get("name") for p in prs}
            if not things & set(c["openable"]):
                issues.append(f"scene {sid}: open_lid needs a thing that opens ({', '.join(c['openable'])}) on the stage")
    return issues


# what the narration says happens -> (regex, host actions that show it, friend / grown-up moves that show it,
# readable "how to show it"). Empty sets = the engine cannot show it at all.
_HAPPY_H = {"smile", "giggle", "laugh", "jump", "cheer", "arms_up", "dance", "clap", "hug", "hop", "hello_wave", "wave",
            "bring"}
WORDS = {
    "knock": (r"\bknock(s|ed|ing)?\b", {"knock"}, set(), "host action knock + kid_door"),
    "giggle": (r"\bgiggl(e|es|ed|ing)\b", {"giggle", "laugh"}, {"giggle", "happy"}, "giggle / laugh"),
    "laugh": (r"\blaugh(s|ed|ing)?\b", {"laugh", "giggle"}, {"giggle", "happy"}, "laugh / giggle"),
    "smile": (r"\b(smil(e|es|ed|ing)|grin(s|ned|ning)?|beam(s|ed|ing))\b", {"smile", "giggle", "laugh", "hug", "clap", "wave",
              "bring"}, {"happy", "giggle", "smile", "hug"}, "smile (or giggle / laugh / hug / clap; a grown-up's move smile)"),
    "wave": (r"\bwav(e|es|ed|ing)\b", {"wave", "hello_wave", "snack_wave"}, {"wave"}, "wave / a friend's move wave"),
    "nod": (r"\bnod(s|ded|ding)?\b", {"nod"}, set(), "nod"),
    "clap": (r"\bclap(s|ped|ping)?\b", {"clap"}, set(), "clap"),
    "hug": (r"\b(hug(s|ged|ging)?|cuddl(e|es|ed|ing))\b", {"hug"}, {"hug"}, "hug (a friend beside the host; a grown-up hugs back)"),
    "give": (r"\b(giv(e|es|ing)|gave|hands (it|her|him|them|the|a|his)\b|passes)\b", {"give", "bring"}, set(),
             "give / bring with a story_item place hand"),
    "bring": (r"\b(bring(s|ing)?|brought|carr(y|ies|ied|ying)|fetch(es|ed|ing)?)\b", {"bring", "carry"}, set(),
              "bring / carry with a story_item place hand"),
    "jump": (r"\b(jump(s|ed|ing)?|bounc(e|es|ed|ing)|leap(s|ed|t)?)\b", {"jump", "hop"}, {"hop", "bounce", "hop_over"}, "jump / hop"),
    "dance": (r"\bdanc(e|es|ed|ing)\b", {"dance"}, {"dance"}, "dance"),
    "spin": (r"\b(spin(s|ning)?|spun|twirl(s|ed|ing)?)\b", {"dance"}, set(), "dance"),
    "fly": (r"\b(fl(y|ies|ew|ying))\b", set(), {"fly_in", "hover", "loop", "flap", "float"}, "a friend's move fly_in / hover / flap"),
    "swim": (r"\b(swim(s|ming)?|swam)\b", set(), set(), "nothing: no one can swim on this stage"),
    "climb": (r"\bclimb(s|ed|ing)?\b", set(), set(), "nothing: no climbing on this stage"),
    "sing": (r"\b(sing(s|ing)?|sang)\b", set(), {"hum"}, "a friend's move hum (or say it plays music: music_notes)"),
    "cry": (r"\b(cr(y|ies|ied|ying)|sob(s|bed|bing)?|weep(s|ing)?)\b", set(), set(), "nothing (and not kid-safe)"),
    "sleep": (r"\b(sleep(s|ing)?|slept|asleep|nap(s|ping)?|snooz(e|es|ing))\b", {"yawn", "sleepy_sway"},
              {"sleepy", "drowsy", "tuck", "rest"}, "yawn / sleepy_sway"),
    "yawn": (r"\byawn(s|ed|ing)?\b", {"yawn"}, {"drowsy", "sleepy"}, "yawn"),
    "sneeze": (r"\bsneez(e|es|ed|ing)\b", set(), set(), "nothing: no sneezing on this stage"),
    "fall": (r"\b(falls?|fell|falling|trip(s|ped)?|tumbl(e|es|ed))\b", set(), {"fall"}, "nothing (star_friend move fall only)"),
    "wag": (r"\bwag(s|ged|ging)?\b", set(), {"wag"}, "the puppy's move wag"),
    "happy": (r"\b(happy|glad|delighted|joyful|excited|thrilled|proud|cheerful|overjoyed)\b", _HAPPY_H,
              {"happy", "giggle", "dance", "bounce", "wag", "hop", "wave", "smile"}, "smile / giggle / jump / cheer / clap / dance"),
    "surprised": (r"\b(surprised|amazed|astonished|gasp(s|ed)?)\b", {"gasp", "jump", "arms_up", "cheer", "smile"},
                  set(), "gasp / jump / arms_up / smile"),
    "sad": (r"\b(sad|sadly|upset|unhappy|grumpy|angry|cross|mad|lonely|worried|nervous|frown(s|ed|ing)?|sulk(s|ed|ing)?)\b",
            set(), set(), "nothing: the faces cannot look sad or worried (say what the host does: looks around, thinks)"),
    "knock_sound": (r"\b(a knock|knock[,!.]? knock|tap[,!.]? tap)\b", {"knock"}, set(),
                    "knock with kid_door (or the sfx knock_soft with a kid_door on stage)"),
    "door_opens": (r"\bdoor (slowly |swings |pops |creaks )?opens?\b|\bopens? the door\b", {"open_door"}, set(),
                   "kid_door with open_at (or the host action open_door)"),
    "bell": (r"\b(door)?bell (rings|dings|chimes)\b", set(), set(), "the sfx ding / chime"),
}
ENTER_MOVES = {"trot_in", "waddle_in", "fly_in", "drift_in", "rise", "hop_over"}
CHILD_ASK = re.compile(r"\b(can you|could you|will you|would you|do you|shall we|let's|lets|help|watch|see|try to|you can)\b"
                       r"[^.!?]*$", re.I)
NEG = re.compile(r"\b(not|never|doesn't|don't|didn't|no one|nobody|without|stops?)\s+(\w+\s+)?$", re.I)
OBJ_VERB = re.compile(r"\b(brings?|brought|carr(?:y|ies|ied)|fetch(?:es|ed)?)\s+(?:(?:the|a|an|his|her|their|its|some|"
                      r"little|big|special)\s+){0,2}([a-z]+(?:\s[a-z]+)?)", re.I)
ARRIVE = re.compile(r"\b(appears?|arrives?|comes? in|pops? (?:up|in|out)|shows? up|waddles? in|trots? in|flies in)\b", re.I)


def _unq(t):
    return re.sub(r"[\"“][^\"”]*[\"”]", " ", t or "")


def _subjects(script):
    """[(regex, kind, key)]: who a clause is about (cast names, character nouns, pronouns)."""
    from engine import catalog as CAT
    cast = CAT.script_cast(script)
    out = []
    for name, key in cast.items():
        for v in {name, name.split()[0], name.split()[-1]}:
            if len(v) > 2:
                out.append((v, "host" if key == "host" else "friend", key.split(":")[0] if key != "host" else "host"))
    for key, (_, _, words) in CAT.CHARACTERS.items():
        for w in words:
            out.append((w, "friend", key.split(":")[0]))
            out.append((w + "s", "friend", key.split(":")[0]))
    for w in ("he", "she"):
        out.append((w, "host", "host"))
    for w in ("they", "everyone", "everybody", "both", "all", "friends", "we"):
        out.append((w, "group", None))
    out.sort(key=lambda x: -len(x[0]))
    return [(re.compile(r"\b" + re.escape(w) + r"\b", re.I), k, key) for w, k, key in out]


def _who(before, subs):
    """The subject nearest before the verb in its clause: ('host'|'friend'|'group'|None, key)."""
    clause = re.split(r"[.!?;]", before)[-1]
    clause = re.split(r",\s*(?=\w+\s)", clause)[-1] if not re.search(r"\band\s*$", clause) else clause
    best = None
    for rx, kind, key in subs:
        for m in rx.finditer(clause):
            if best is None or m.end() > best[0]:
                best = (m.end(), kind, key, m.start())
    if not best:
        return None, None
    if re.search(r"\band\s+\S+\s*$", clause[: best[3]]) or re.search(r"\band\s*$", clause[: best[3]]):
        return "group", None                   # "Bibi and Dot giggle"
    return best[1], best[2]


def event_check(script):
    """-> [issues]: every action, feeling and event the narration says happens can be shown by that scene's stage
    (WORDS), and nothing is "brought" that already stands there or "arrives" that was there all along."""
    issues = []
    subs = _subjects(script)
    scenes = script.get("scenes") or []
    prev_set, prev_chars = None, set()
    for sc in scenes:
        sid = sc.get("id"); st = sc.get("stage") or {}
        if not st:
            continue
        nar = _unq(sc.get("narration", ""))
        host = st.get("host") or st.get("bibi") or {}
        ha = host.get("action", "idle")
        ha = {ha} if isinstance(ha, str) else {a.get("action") if isinstance(a, dict) else a for a in (ha or [])}
        prs = [p if isinstance(p, dict) else {"name": p} for p in st.get("props") or []]
        moves = {}
        for p in prs:
            k = p.get("name"); moves.setdefault(k, set()).add(p.get("move") or "idle")
        all_moves = set().union(*moves.values()) if moves else set()
        sfx = {(e if isinstance(e, str) else (e or {}).get("name")) for e in sc.get("sfx") or []}
        names = {p.get("name") for p in prs}
        flagged, spans = set(), []
        for word, (pat, h_ok, f_ok, how) in sorted(WORDS.items(), key=lambda kv: kv[0] != "knock_sound"):
            for m in re.finditer(pat, nar, re.I):
                if any(a <= m.start() < b for a, b in spans):
                    continue                      # "knock, knock" already checked as the knock sound
                spans.append((m.start(), m.end()))
                before = nar[: m.start()]
                if CHILD_ASK.search(before) or NEG.search(before):
                    continue                      # asks the child / says it does NOT happen
                if word == "wave" and re.search(r"\b(the|big|little|blue|sea|ocean)\s*$", before, re.I):
                    continue                      # the sea's waves
                kind, key = _who(before, subs)
                if word == "knock_sound":
                    ok = "kid_door" in names and ("knock" in ha or "knock_soft" in sfx)
                elif word == "door_opens":
                    ok = any(p.get("name") == "kid_door" and p.get("open_at") is not None for p in prs) or "open_door" in ha
                elif word == "bell":
                    ok = bool(sfx & {"ding", "chime"})
                elif word == "sing" and "music_notes" in names:
                    ok = True
                elif kind == "host":
                    ok = bool(ha & h_ok)
                elif kind == "friend":
                    fm = moves.get(key, set()) | (moves.get("grownup", set()) if key == "grownup" else set())
                    ok = bool(fm & f_ok) or (key not in moves and bool(ha & h_ok))   # "she" may still be the host
                else:                             # a group / no clear subject: anyone on stage showing it
                    ok = bool(ha & h_ok) or bool(all_moves & f_ok)
                if not ok and (word, kind, key) not in flagged:
                    flagged.add((word, kind, key))
                    who = {"host": "the host", "friend": f"the {key}", "group": "they"}.get(kind, "someone")
                    issues.append(f"scene {sid}: the narration says '{m.group(0)}' ({who}) but the stage does not show "
                                  f"it (host action {', '.join(sorted(ha))}): show it with {how}, or change the words")
        # logic slips: "brought" when it already stands there; "arrives" when it was there all along
        for m in OBJ_VERB.finditer(nar):
            if CHILD_ASK.search(nar[: m.start()]):
                continue
            from engine import catalog as CAT
            for h in CAT.scan(m.group(2), {}):
                for p in prs:
                    staged_key = p.get("item") if p.get("name") == "story_item" else p.get("name")
                    if staged_key in h["keys"] and p.get("place") not in ("hand", "paws") and \
                            not (p.get("name") == "story_item" and float(p.get("at", 0) or 0) > 0):
                        issues.append(f"scene {sid}: the narration says '{m.group(0)}' but the {staged_key} already "
                                      f"stands there: put it in the host's paw (story_item \"place\": \"hand\") with "
                                      f"bring / carry, or say it is already there")
                        break
                break
        for m in ARRIVE.finditer(nar):
            kind, key = _who(nar[: m.start()], subs)
            if kind != "friend" or key not in moves:
                continue
            enters = moves[key] & ENTER_MOVES or any(float((p.get("at") or 0)) > 0 for p in prs if p.get("name") == key)
            if not enters and st.get("set") == prev_set and key in prev_chars:
                issues.append(f"scene {sid}: the narration says the {key} '{m.group(0)}' but it was already there in "
                              f"the scene before: give it an entering move ({', '.join(sorted(ENTER_MOVES))}) or say "
                              f"it is still there")
            elif not enters:
                issues.append(f"scene {sid}: the narration says the {key} '{m.group(0)}' but it just stands there: "
                              f"give it an entering move ({', '.join(sorted(ENTER_MOVES))})")
        prev_set = st.get("set")
        prev_chars = {p.get("name") for p in prs}
    return issues


if __name__ == "__main__":
    if len(sys.argv) > 1:
        s = json.load(open(os.path.join(sys.argv[1], "src", "script.json")))
        print(json.dumps(check(s) + event_check(s), indent=1, ensure_ascii=False))
    else:
        print(doc())
