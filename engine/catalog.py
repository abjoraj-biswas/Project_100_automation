"""The asset catalogue: every character and thing a kids story may SHOW, the words that name them, and what each looks
like. "Show, don't tell": a scene's narration may only name characters and things that are on its stage (and listed in
the scene's "shows" block); the review, the pre-build check and the vision check all read this file.

    python3 -m engine.catalog            # prints the catalogue (what engine/gen_api.py puts into engine/API.md)
"""
import glob, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# side characters (stage prop -> look); grown-ups are "grownup:<who>"
CHARACTERS = {
    "grownup:mama_bunny": ("Mama Bunny", "a tall white bunny, taller than Bibi, in a lavender dress with a white apron",
                           ["mama", "mama bunny", "mum", "mom", "mommy", "mummy"]),
    "grownup:grandpa_owl": ("Grandpa Owl", "a big brown owl, taller than Hoot, in a green cardigan",
                            ["grandpa", "grandpa owl", "granddad", "grandad"]),
    "duck": ("Dot", "a small yellow duckling", ["duck", "duckling"]),
    "puppy": ("Biscuit", "a small tan puppy with floppy ears", ["puppy", "dog", "doggy"]),
    "hedgehog": ("Hazel", "a round little hedgehog with a cream face and brown spines", ["hedgehog"]),
    "toy_robot": ("Button", "a mint-green wind-up toy robot with big eyes and a pink antenna ball", ["robot", "toy robot"]),
    "bee": ("Buzzy", "a round, friendly yellow-and-black bumblebee", ["bee", "bumblebee"]),
    "owlet": ("Olive", "a small lilac-brown owlet with a cream tummy and big eyes", ["owlet"]),
    "frog": ("Ribby", "a round, friendly green frog", ["frog"]),
    "turtle": ("Momo", "a little green turtle with a shell", ["turtle"]),
    "sheep": ("", "a little woolly lamb with a bow", ["sheep", "lamb"]),
    "octopus": ("Opal", "a little orange octopus", ["octopus"]),
    "star_friend": ("Nim", "a golden five-pointed star with a face", ["star friend"]),
    "moon_friend": ("Little Moon", "a small round moon with a face", ["moon"]),
    "cloud_friend": ("Wisp", "a soft white cloud with a face", ["cloud friend"]),
    "firefly_friend": ("Pim", "a round glowing firefly with a face", ["firefly"]),
    "doctor": ("Doctor Bruno", "a brown bear in a white coat with a stethoscope", ["doctor", "bear"]),
    "little_boat": ("Bobbin", "a red wooden toy boat with a face", ["boat"]),
}
# shapes things may carry: a narration word "square" needs something square on stage
SHAPES = ["square", "circle", "triangle", "star", "heart", "rectangle"]
SHAPE_WORDS = {"square": "square", "squares": "square", "circle": "circle", "circles": "circle",
               "triangle": "triangle", "triangles": "triangle", "star": "star", "stars": "star", "heart": "heart",
               "hearts": "heart", "rectangle": "rectangle", "rectangles": "rectangle"}

# things (requirement key -> look, words that name it). story_item items + the most used props.
ITEMS = {
    "cookie_jar": ("a blue cookie jar with a cookie on its front and a lilac lid", ["cookie jar", "jar"]),
    "cookies": ("cookies (in an open jar, on a tray, or crumbs)", ["cookie", "cookies", "crumbs", "crumb"]),
    "note": ("a paper note with a drawing on it", ["note", "letter", "message"]),
    "book": ("a big open picture book", ["book", "storybook", "picture book", "page"]),
    "key": ("a big golden key", ["key"]),
    "cake": ("a birthday cake", ["cake", "birthday cake"]),
    "gift_box": ("a wrapped present with a ribbon and bow", ["present", "gift", "parcel"]),
    "box": ("a box with a lid", ["box"]),
    "toybox": ("a purple toy box with an orange lid", ["toy box", "toybox", "toy chest"]),
    "window": ("a window with blue sky", ["window"]),
    "tiles": ("a panel of tiles", ["tile", "tiles"]),
    "tray": ("a tray with cookies", ["tray"]),
    "balloons": ("a red and a blue balloon", ["balloon", "balloons"]),
    "umbrella": ("an umbrella", ["umbrella"]),
    "rain": ("falling rain", ["rain", "raining", "raindrops"]),
    "carrot": ("a carrot", ["carrot"]),
    "sparkles": ("little sparkles", ["sparkles", "glitter"]),
    "backpack": ("a small yellow backpack", ["backpack", "bag", "schoolbag"]),
    "block_tower": ("a tower of toy blocks", ["block tower", "tower"]),
    "shape_card": ("a big flat teaching shape", []),
    "count_card": ("a counting card with a big number", ["number"]),
    "abc_item": ("a big letter or teaching item", ["letter"]),
    "rain_puddle": ("a round blue puddle", ["puddle"]),
    "mango_snack": ("a mango on a plate", ["mango"]),
    "watering_can": ("a watering can", ["watering can"]),
    "thirsty_flower": ("a flower in a pot", ["flower", "flowers"]),
    "party_things": ("party things", []),
    "picnic_blanket": ("a picnic blanket", ["picnic", "blanket"]),
    "loose_toy": ("a toy", ["toy", "toys", "ball"]),
    "kid_door": ("a bright little round-topped front door with a round window", ["door", "front door"]),
    "apple": ("apples (on a counting card)", ["apple", "apples"]),
    "fish": ("little fish (on a counting card)", ["fish", "fishes"]),
    "block": ("toy blocks (on a counting card)", ["block", "blocks"]),
    "outfit": ("warm clothes for the host: scarf, hat, boots, mittens", []),
    "lantern_parade": ("glowing paper lanterns", ["lantern", "lanterns"]),
    "tooth_helper": ("a tooth-brushing picture: toothpaste, round and round, a shiny tooth", []),
}
COUNT_KEYS = {"duck": "duck", "cookie": "cookies", "balloon": "balloons", "flower": "thirsty_flower", "ball": "loose_toy",
              "apple": "apple", "star": "star", "heart": "heart", "block": "block", "fish": "fish"}
ATMOSPHERE = {"sparkles", "rain", "floating_stars", "music_notes", "zzz", "dusk_sky", "night_dim", "lantern_parade",
              "splash", "bubbles", "foam", "suds", "drop_icon"}   # never counted as a framed subject

# words naming parts of a set: shown when the scene has a wide/full shot or the host stands at that spot
SET_FEATURES = {
    "kitchen": {"counter": "counter", "worktop": "counter", "fridge": "fridge", "table": "table", "cupboard": None,
                "cupboards": None, "cabinet": None, "stool": None},
    "library": {"shelf": "shelves", "shelves": "shelves", "bookcase": "shelves", "bookcases": "shelves", "books": "shelves",
                "armchair": "chair", "chair": "chair", "table": "table", "globe": "table", "rug": None},
    "classroom": {"board": "board", "blackboard": "board", "chalkboard": "board", "desk": "desk", "desks": "desk",
                  "blocks": "blocks", "globe": None, "shelf": None, "school": None, "classroom": None},
    "bakery": {"counter": "counter", "bread": "shelves", "loaves": "shelves", "cupcakes": "counter", "cupcake": "counter",
               "oven": "oven", "shelves": "shelves", "shelf": "shelves", "bakery": None},
    "farm": {"barn": "barn", "hay": "hay", "haystack": "hay", "trough": "trough", "fence": "fence", "field": None,
             "crops": None, "farm": None},
    "park": {"slide": "slide", "swing": "swing", "swings": "swing", "bench": "bench", "sandbox": "sandbox",
             "sandpit": "sandbox", "path": "path", "tree": None, "trees": None, "park": None},
    "garden": {"fence": "fence", "puddle": "puddle", "flowers": None, "bush": None, "garden": None},
    "rainy_street": {"lamp": "lamp", "street lamp": "lamp", "lamppost": "lamp", "door": "door", "house": None,
                     "houses": None, "puddle": "puddle", "puddles": "puddle", "street": None, "road": None},
    "bedroom": {"bed": "in_bed", "pillow": "in_bed", "window": "window", "lamp": "bedside", "rug": None, "bedroom": None},
    "bathroom": {"sink": "sink", "basin": "sink", "tap": "sink", "mirror": "sink", "towel": "towel", "soap": "sink"},
    "beach": {"sea": "shore", "waves": "shore", "sand": None, "palm": "palm", "rocks": "rocks", "shell": None,
              "shells": None, "beach": None},
    "pond": {"pond": "pond", "water": "pond", "lily": "pond", "reeds": "pond", "barn": "barn"},
}
HOST_NAMES = {"bibi": "Bibi", "hoot": "Hoot", "pip": "Pip", "luna": "Luna", "tilly": "Tilly", "horror_host": "Sam"}

# host actions: what counts as a visible action / a character doing something with a thing
ACTIVE_ACTIONS = {"walk", "run", "tiptoe", "jump", "hop", "reach", "pick_up", "hold_up", "open_lid", "peek", "give",
                  "point", "read", "carry", "pour", "clap", "dance", "look_far", "look_around", "explain", "open_door",
                  "eat", "brush_teeth", "wet_hands", "rub_hands", "press_soap", "pat_dry", "show_paws", "flap", "hug",
                  "snack_wave", "knock", "bring", "giggle", "laugh"}
PASSIVE_ACTIONS = {"idle", "wave", "hello_wave", "nod", "think", "listen", "cheer", "arms_up", "gasp", "yawn",
                   "sleepy_sway", "freeze", "hide", "umbrella", "smile"}
INTERACT_ACTIONS = {"reach", "pick_up", "hold_up", "open_lid", "peek", "give", "point", "read", "carry", "pour", "eat",
                    "show_paws", "snack_wave", "brush_teeth", "open_door", "knock", "bring"}


def channel_cast(channel):
    """{name: key} from channels.yaml (host + recurring friends + the grown-up)."""
    import yaml
    ch = yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"].get(channel or "", {}) or {}
    cast = {}
    host = (ch.get("host") or {})
    if host.get("module"):
        cast[HOST_NAMES.get(host["module"], host.get("name", "").split()[0])] = "host"
    for m in re.finditer(r"([A-Z][\w ]*?)\s*(?:the [\w ]+?)?\s*\((\w+)(?:,\s*who\s+(\w+))?\)", ch.get("friends", "") or ""):
        name, prop, who = m.group(1).strip(), m.group(2), m.group(3)
        name = re.sub(r"^(?:grown-up on outings:\s*)", "", name).strip()
        cast[name] = f"{prop}:{who}" if who else prop
    return cast


def script_cast(script):
    cast = channel_cast(script.get("channel"))
    for name, key in (script.get("cast") or {}).items():
        cast[name] = key
    host_key = script.get("character") or script.get("host") or "bibi"
    cast.setdefault(HOST_NAMES.get(host_key, host_key.title()), "host")
    return cast


def _spec(p):
    return {"name": p} if isinstance(p, str) else dict(p or {})


def staged(stage):
    """Everything a stage shows -> [{"key", "quals": set, "kind": character|item|atmosphere, "index", "near": bool,
    "after": s (seen only after opening), "label"}]."""
    out = []
    for i, p in enumerate((stage or {}).get("props") or []):
        p = _spec(p); n = p.get("name", "")
        near = p.get("place") in ("hand", "paws") or abs(float(p.get("dx", 0.0) or 0.0)) <= 0.7
        if n == "grownup":
            key = f"grownup:{p.get('who', 'mama_bunny')}"
            out.append(dict(key=key, quals=set(), kind="character", index=i, near=near, label=key))
        elif n in CHARACTERS:
            out.append(dict(key=n, quals={"star"} if n == "star_friend" else set(), kind="character", index=i,
                            near=near, label=n))
        elif n == "story_item":
            it = p.get("item", "note")
            shape = p.get("shape") or {"key": "star", "window": "square", "tiles": "square", "tray": "square",
                                       "box": "square", "cake": "round"}.get(it)
            q = {shape} if shape in SHAPES else ({"circle"} if shape == "round" else set())
            if it == "cake" and p.get("topper") in SHAPES:
                q.add(p["topper"])
            if it == "box" and p.get("emblem") in SHAPES:
                q.add(p["emblem"])
            out.append(dict(key=it, quals=q, kind="item", index=i, near=near, label=f"story_item:{it}"))
            if it in ("cookie_jar", "tray"):
                out.append(dict(key="cookies", quals=set(), kind="item", index=i, near=near, label=f"story_item:{it}", sub=True))
            pic = p.get("picture", "paw" if it == "note" else ("frog" if it == "book" else None))
            if it in ("note", "book") and pic and pic != "none":
                out.append(dict(key=f"picture:{pic}", quals={pic} if pic in SHAPES else set(), kind="item", index=i,
                                near=near, label=f"story_item:{it}", sub=True))
            c = p.get("contents")
            if c and c != "none":
                ck = {"gift": "gift_box", "toys": "loose_toy", "crumbs": "cookies"}.get(c, c)
                out.append(dict(key=ck, quals={"star"} if c == "key" else set(), kind="item", index=i, near=near,
                                label=f"story_item:{it}", sub=True, after=_open_time(p)))
        elif n == "toybox":
            em = p.get("emblem", "star")
            out.append(dict(key="toybox", quals={em} if em in SHAPES else set(), kind="item", index=i, near=near, label="toybox"))
            out.append(dict(key="box", quals=set(), kind="item", index=i, near=near, label="toybox", sub=True))
            c = p.get("contents")
            if c and c != "none":
                ck = {"gift": "gift_box", "toys": "loose_toy"}.get(c, c)
                out.append(dict(key=ck, quals={"star"} if c == "key" else set(), kind="item", index=i, near=near,
                                label="toybox", sub=True, after=_open_time(p)))
        elif n == "party_things":
            it = p.get("item", "cake")
            out.append(dict(key=it, quals={"star"} if it == "cake" else set(), kind="item", index=i, near=near,
                            label=f"party_things:{it}"))
        elif n == "shape_card":
            it = p.get("item", "circle")
            out.append(dict(key="shape_card", quals={it} if it in SHAPES else set(), kind="item", index=i, near=near,
                            label=f"shape_card:{it}"))
        elif n == "count_card" and p.get("mode") != "line":
            th = p.get("thing", "apple")
            out.append(dict(key="count_card", quals={th} | ({"star"} if th == "star" else set()), kind="item", index=i,
                            near=near, label=f"count_card:{th}", n=p.get("n")))
            # the counted things are shown by the card itself ("seven ducks" needs no duck friend on stage)
            out.append(dict(key=COUNT_KEYS.get(th, th), quals=set(), kind="item", index=i, near=near,
                            label=f"count_card:{th}", sub=True, with_card=True))
        elif n == "abc_item":
            it = p.get("item", "letter")
            out.append(dict(key="abc_item", quals=set(), kind="item", index=i, near=near, label=f"abc_item:{it}"))
            if it != "letter":   # "A is for apple": the teaching apple / ball / balloon / book shows that word
                out.append(dict(key={"balloon": "balloons", "ball": "loose_toy"}.get(it, it), quals=set(), kind="item",
                                index=i, near=near, label=f"abc_item:{it}", sub=True, with_card=True))
        elif n == "kid_door":
            out.append(dict(key="kid_door", quals=set(), kind="item", index=i, near=near, label="kid_door"))
        elif n in ATMOSPHERE:
            out.append(dict(key=n, quals={"star"} if n in ("floating_stars",) else set(), kind="atmosphere", index=i,
                            near=False, label=n))
        else:
            out.append(dict(key=n, quals=set(), kind="item", index=i, near=near, label=n))
    return out


def _open_time(p):
    for t, v in sorted(p.get("keys") or [], key=lambda k: k[0]):
        if float(v) >= 0.5:
            return float(t)
    return None


def framed_subjects(stage, shows=None):
    """build.py -> blender_render.py: which props must be fully in frame ([{"index", "label", "kind", "focus"}])."""
    uses = (shows or {}).get("uses")
    uses = uses if isinstance(uses, list) else ([uses] if uses else [])
    use_keys = {str(u).split(":")[0] for u in uses}
    out, seen = [], set()
    for s in staged(stage):
        if s["kind"] == "atmosphere" or s.get("sub") or s["index"] in seen:
            continue
        seen.add(s["index"])
        out.append(dict(index=s["index"], label=s["label"], kind=s["kind"], focus=s["key"] in use_keys))
    return out


def words_index(cast):
    """[(regex, {"kind": char|item|shape|set, "keys": {...}})] for scanning narration."""
    idx = []
    for name, key in cast.items():
        idx.append((name, dict(kind="char", keys={key}, word=name)))
    for key, (name, look, words) in CHARACTERS.items():
        for w in words:
            keys = {key}
            if w == "frog":
                keys |= {"picture:frog"}
            idx.append((w, dict(kind="char_noun", keys=keys, word=w)))
    for key, (look, words) in ITEMS.items():
        for w in words:
            keys = {key}
            if key == "box":
                keys |= {"toybox", "gift_box"}
            if key == "cookies":
                keys |= {"cookie_jar", "tray"}
            idx.append((w, dict(kind="item", keys=keys, word=w)))
    for w, sh in SHAPE_WORDS.items():
        idx.append((w, dict(kind="shape", keys={sh}, word=w)))
    merged = {}
    for w, d in idx:   # one entry per word (e.g. "letter" = a note or a teaching letter)
        k = w.lower()
        if k in merged:
            merged[k]["keys"] |= d["keys"]
            if d["kind"] == "char":
                merged[k]["kind"] = "char"
        else:
            merged[k] = dict(d, keys=set(d["keys"]))
    # longest first so "cookie jar" wins over "cookie", "toy box" over "box"
    return [(re.compile(r"\b" + re.escape(w) + r"\b", re.I), d) for w, d in sorted(merged.items(), key=lambda x: -len(x[0]))]


def scan(text, cast):
    """-> [hit dicts] for every catalogue word in text (longest match wins; each character span used once)."""
    used, hits = [], []
    for rx, d in words_index(cast):
        for m in rx.finditer(text or ""):
            if any(a < m.end() and m.start() < b for a, b in used):
                continue
            used.append((m.start(), m.end())); hits.append(dict(d, at=m.start()))
    return hits


def looks(script):
    """{label/key: look} for the vision check."""
    import yaml
    ch = yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"].get(script.get("channel", ""), {}) or {}
    out = {"host": f"{(ch.get('host') or {}).get('name', 'the host')}: {(ch.get('host') or {}).get('look', '')}"}
    for k, (name, look, _) in CHARACTERS.items():
        out[k] = f"{name + ': ' if name else ''}{look}"
    for k, (look, _) in ITEMS.items():
        out[k] = look
    return out


def addon_props():
    return sorted(os.path.basename(f)[:-3] for f in glob.glob(os.path.join(ROOT, "engine", "addons", "3d", "[a-z]*.py")))


def doc():
    """Markdown for engine/API.md (AUTO:catalog)."""
    lines = ["Characters (cast name -> stage prop; a name in the narration needs that prop on the stage):"]
    for k, (name, look, words) in CHARACTERS.items():
        prop = k.split(":")[0] + (f' with "who": "{k.split(":")[1]}"' if ":" in k else "")
        lines.append(f"- `{k}`: {name + ' = ' if name else ''}{look} (prop `{prop}`; nouns: {', '.join(words)})")
    lines.append("Things (`shows.items` keys; the narration words on the right need that thing on the stage):")
    for k, (look, words) in ITEMS.items():
        lines.append(f"- `{k}`: {look}" + (f" (words: {', '.join(words)})" if words else ""))
    lines.append("Shape words (square, circle, triangle, star, heart, rectangle) need a thing with that shape on "
                 "the stage: `story_item` \"shape\"/\"picture\"/\"topper\", toybox \"emblem\", shape_card \"item\" "
                 "(write it in `shows.items` as `key:shape`, e.g. `\"key:star\"`, `\"window:square\"`, `\"picture:frog\"`).")
    lines.append("Set words (counter, shelves, board, oven, barn, slide, ...) count as shown only in a scene with a wide/full "
                 "shot or with the host at that spot.")
    return "\n".join(lines)


if __name__ == "__main__":
    print(doc())
