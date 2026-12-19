"""The topic plan of the kids channels (content/topic_plan.json): 30+ distinct planned videos per channel. make.py takes
the next unused entry for each new video and marks it used.

    python3 make.py --plan <channel>                 # the next 10 planned videos
    python3 -m engine.topic_plan validate            # every entry is stageable and varied against the ones before it

Entry: {"id", "category" (kids-education: the lesson kind), "topic", "mystery_type", "locations" [3 sets], "characters",
"key_item" (a catalogue thing), "ending_type" (engine/similarity.py ENDINGS), "story" (one line), "status", "tries",
"videos"}. status: unused | used | skipped (its script was refused MAX_TRIES times at the script stage).
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
PATH = os.path.join(ROOT, "content", "topic_plan.json")
MAX_TRIES = 2         # a planned video whose script was refused (never rendered) is planned again this often
OUTSIDE = {"beach", "park", "farm", "rainy_street", "bakery", "library"}    # a grown-up goes along (style guide)


def load():
    return json.load(open(PATH)) if os.path.exists(PATH) else {}


def save(plan):
    tmp = PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(plan, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, PATH)


def unused(channel):
    return [e for e in load().get(channel, []) if e.get("status", "unused") == "unused"]


def as_entry(p):
    """A plan entry in the shape the similarity score and the variety rules compare."""
    from engine import catalog as CAT
    cast = {name: k for k, (name, _, _) in CAT.CHARACTERS.items() if name}
    return dict(video_dir=p["id"], title=p["topic"], topic=p["topic"],
                facts=dict(host=p.get("host"), mystery_type=p["mystery_type"], locations=sorted(p["locations"]),
                           characters=sorted(cast.get(c, c) for c in p["characters"]), ending_type=p["ending_type"],
                           hook_pattern=None, category=p.get("category")))


def conflicts(p, olds):
    """Why plan entry p would fail the variety / similarity rules after the videos `olds` (oldest first), or []."""
    from engine import similarity, variety
    me = as_entry(p)
    recent = [e for e in olds if e.get("facts")]
    if recent:
        me["facts"]["host"] = recent[-1]["facts"].get("host")
    out, _ = similarity.compare(me, recent)
    locs = set(p["locations"])
    for e in recent[-variety.LAST_LOC:]:
        o = set(e["facts"].get("locations") or [])
        if o and (o <= locs or locs <= o):
            out.append(f"locations repeat {e['video_dir']}")
    for e in recent[-variety.LAST_ROTATE:]:
        if not locs - set(e["facts"].get("locations") or []):
            out.append(f"no new location compared with {e['video_dir']}")
    for e in recent[-variety.LAST_MYSTERY:]:
        if e["facts"].get("mystery_type") == p["mystery_type"]:
            out.append(f"mystery_type {p['mystery_type']} was used by {e['video_dir']}")
    return out


def upcoming(channel, n=10):
    """The next n planned videos in the order make.py will take them: the first unused entry that does not clash with
    the videos before it (when every one clashes, the first unused)."""
    from engine import history
    olds, left, out = history.entries(channel), unused(channel), []
    while left and len(out) < n:
        p = next((x for x in left if not conflicts(x, olds)), left[0])
        left.remove(p); out.append(p); olds = olds + [as_entry(p)]
    return out


def mark(channel, pid, status, video_dir=None):
    plan = load()
    for e in plan.get(channel, []):
        if e["id"] == pid:
            e["status"] = status
            if status == "used":
                e["tries"] = e.get("tries", 0) + 1
                e.setdefault("videos", []).append(video_dir)
    save(plan)


def release(channel, pid):
    """The entry's script was refused before any render: plan it again, or skip it after MAX_TRIES."""
    e = next((x for x in load().get(channel, []) if x["id"] == pid), {})
    st = "skipped" if e.get("tries", 0) >= MAX_TRIES else "unused"
    mark(channel, pid, st)
    return st


def of_video(video_dir):
    """The plan entry this video was made from (src/plan.json, written by make.py), or None."""
    try:
        return json.load(open(os.path.join(video_dir, "src", "plan.json"))).get("plan")
    except (OSError, ValueError, AttributeError):
        return None


def script_issues(script, p):
    """The script follows its plan entry: mystery type, locations, characters and key item."""
    if not p:
        return []
    from engine import catalog as CAT
    out = []
    if script.get("mystery_type") != p["mystery_type"]:
        out.append(f"plan: mystery_type must be {p['mystery_type']} (the script has {script.get('mystery_type')!r})")
    sets = {(sc.get("stage") or {}).get("set") for sc in script.get("scenes") or []}
    miss = [x for x in p["locations"] if x not in sets]
    if miss:
        out.append(f"plan: no scene is in {', '.join(miss)} (planned locations: {', '.join(p['locations'])})")
    things = {t["key"] for sc in script.get("scenes") or [] for t in CAT.staged(sc.get("stage"))}
    cast = {name: k for k, (name, _, _) in CAT.CHARACTERS.items() if name}
    miss = [c for c in p["characters"] if cast.get(c) not in things]
    if miss:
        out.append(f"plan: {', '.join(miss)} never appear(s) (planned characters: {', '.join(p['characters'])})")
    if p["key_item"] not in things:
        import copy
        from engine import counting
        s2 = copy.deepcopy(script); counting.expand(s2)        # "count" scenes: the card the engine will place
        if p["key_item"] not in {t["key"] for sc in s2.get("scenes") or [] for t in CAT.staged(sc.get("stage"))}:
            out.append(f"plan: the key item {p['key_item']} is never on the stage")
    return out


def prompt_note(p):
    """The CREATE prompt's text for a planned video."""
    from engine.similarity import ENDINGS
    return (f"TOPIC PLAN entry {p['id']} (content/topic_plan.json). Follow it; the script check compares script.json with it:\n"
            f"  - story idea: {p['story']}\n"
            f"  - \"mystery_type\": \"{p['mystery_type']}\"\n"
            f"  - locations (sets): {', '.join(p['locations'])} (all of them)\n"
            f"  - characters besides the host: {', '.join(p['characters'])}\n"
            f"  - key item (catalogue): {p['key_item']}\n"
            f"  - \"ending_type\": \"{p['ending_type']}\" = {ENDINGS[p['ending_type']]}"
            + ("" if p["ending_type"] == "cake_birthday" else ". No cake and no birthday anywhere near the end")
            + (f"\n  - \"lesson_category\": \"{p['category']}\"" if p.get("category") else ""))


def describe(p):
    return (f"{p['id']}  {p['topic']}\n       {(p['category'] + ' | ') if p.get('category') else ''}{p['mystery_type']} | "
            f"{', '.join(p['locations'])} | with {', '.join(p['characters'])} | key item: {p['key_item']} | "
            f"ending: {p['ending_type']}\n       {p['story']}")


def show(channel, n=10):
    all_ = load().get(channel)
    if not all_:
        return print(f"no topic plan for {channel} (content/topic_plan.json has: {', '.join(load())})")
    cnt = {s: sum(1 for e in all_ if e.get("status", "unused") == s) for s in ("unused", "used", "skipped")}
    nxt = upcoming(channel, n)
    print(f"{channel}: {len(all_)} planned, {cnt['used']} used, {cnt['skipped']} skipped, {cnt['unused']} left. "
          f"Next {len(nxt)}:\n")
    for i, p in enumerate(nxt, 1):
        print(f"{i:>2}. {describe(p)}")


def validate():
    """-> [problems]: enough entries, known things, the rotation and variety rules in plan order."""
    import yaml
    from engine import catalog as CAT, history, similarity, variety
    chans = yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"]
    names = {v[0] for v in CAT.CHARACTERS.values() if v[0]}
    out = []
    for ch in sorted(variety.CHANNELS):
        es = load().get(ch, [])
        if len(es) < 30:
            out.append(f"{ch}: only {len(es)} entries")
        if len({e["id"] for e in es}) != len(es) or len({e["topic"].lower() for e in es}) != len(es):
            out.append(f"{ch}: an id or topic is there twice")
        cats = [e.get("category") for e in es]
        if ch == "kids-education":
            out += [f"{ch}: no {c} topic" for c in similarity.CATEGORIES if c not in cats]
        used = {v for e in es for v in e.get("videos") or []}
        olds = [e for e in history.entries(ch) if e.get("video_dir") not in used]
        for e in es:
            bad = [x for x in e["locations"] if x not in chans[ch]["home_sets"]]
            if bad or len(set(e["locations"])) < 3:
                out.append(f"{e['id']}: locations {e['locations']} (3 of the home sets)")
            if set(e["characters"]) - names:
                out.append(f"{e['id']}: unknown characters {set(e['characters']) - names}")
            if set(e["locations"]) & OUTSIDE and not {"Mama Bunny", "Grandpa Owl"} & set(e["characters"]):
                out.append(f"{e['id']}: an outing without a grown-up")
            if e["key_item"] not in CAT.ITEMS and e["key_item"] not in CAT.CHARACTERS:
                out.append(f"{e['id']}: key item {e['key_item']} is not in the catalogue")
            if e["ending_type"] not in similarity.ENDINGS or e["mystery_type"] not in variety.MYSTERY_TYPES:
                out.append(f"{e['id']}: unknown ending_type / mystery_type")
            if e["ending_type"] != "cake_birthday" and re.search(r"\b(cake|birthday)\b", e["story"] + e["topic"], re.I):
                out.append(f"{e['id']}: names a cake / birthday but does not end on one")
            out += [f"{e['id']}: {x}" for x in conflicts(e, olds)]
            olds.append(as_entry(e))
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["validate"]:
        p = validate()
        print("\n".join(p) or "topic plan ok: " + ", ".join(f"{k} {len(v)}" for k, v in load().items()))
        sys.exit(1 if p else 0)
    show(sys.argv[1], 10)
