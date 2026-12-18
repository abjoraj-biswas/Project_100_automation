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
    )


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
        holds = {"hold_up", "give", "snack_wave", "eat", "carry", "pour", "brush_teeth", "umbrella", "hop", "listen"}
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
        if "open_lid" in ha:
            things = {p.get("item") if p.get("name") == "story_item" else p.get("name") for p in prs}
            if not things & set(c["openable"]):
                issues.append(f"scene {sid}: open_lid needs a thing that opens ({', '.join(c['openable'])}) on the stage")
    return issues


if __name__ == "__main__":
    if len(sys.argv) > 1:
        s = json.load(open(os.path.join(sys.argv[1], "src", "script.json")))
        print(json.dumps(check(s), indent=1, ensure_ascii=False))
    else:
        print(doc())
