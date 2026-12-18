"""Counting built by code, not guessed. A counting scene only says what it counts:

    "count": {"n": 7, "thing": "duck"}

and the engine places the counting card itself: the big number n, exactly n things in even rows under it, on a white
card, sized for the vertical frame and set beside the host on the side with room (expand()). Before anything renders,
check() makes the spoken numbers, the things named and the card agree:
  - the highest number a counting scene says is n, a "N <things>" phrase uses n and the scene's thing;
  - a scene that counts aloud ("six, seven", "five ducks") without a "count" (and without that many on stage) fails;
  - a counting card placed by hand (count_card prop) fails in favour of "count".

    python3 -m engine.counting <video_dir>     # prints the issues
"""
import json, os, re, sys

THINGS = {   # thing -> (singular, plural) words the narration may use for it
    "apple": ("apple", "apples"), "balloon": ("balloon", "balloons"), "flower": ("flower", "flowers"),
    "ball": ("ball", "balls"), "heart": ("heart", "hearts"), "star": ("star", "stars"), "duck": ("duck", "ducks"),
    "cookie": ("cookie", "cookies"), "block": ("block", "blocks"), "fish": ("fish", "fish"),
}
ALIASES = {"duckling": "duck", "ducklings": "duck", "ducky": "duck", "duckies": "duck", "biscuit": "cookie",
           "biscuits": "cookie", "cube": "block", "cubes": "block", "toy block": "block", "toy blocks": "block",
           "fishes": "fish", "little fish": "fish"}
NUMS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                    "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
N_MAX = 20
AUTO = "count"            # count_card props placed by expand() carry "auto": "count"
SIZE = 1.0                # card scale: the digit is ~0.32 m tall at 1.0 (other lesson cards: ~0.34 m)
HOST_HALF = 0.26          # m: half the host's width (the card stands clear of it)


def per_row(n):
    """Rows for a narrow 9:16 frame, kid-countable: one row up to 5, then two even rows (6 = 3+3 ... 10 = 5+5)."""
    return n if n <= 5 else min(5, (n + 1) // 2) if n <= 10 else 5


def card_width(n, size=SIZE):
    return max(per_row(n) * 0.14 + 0.08, 0.42, 0.3 * len(str(n)) + 0.12) * size


def _num(w):
    w = w.lower()
    return int(w) if w.isdigit() else NUMS.get(w)


def thing_of(word):
    w = word.lower().strip()
    if w in ALIASES:
        return ALIASES[w]
    for k, (a, b) in THINGS.items():
        if w in (a, b):
            return k
    return None


def _props(st):
    return [p if isinstance(p, dict) else {"name": p} for p in (st or {}).get("props") or []]


def expand(script):
    """Turn every scene's "count" into its counting card (idempotent; returns True if anything changed)."""
    changed = False
    for sc in script.get("scenes") or []:
        st = sc.get("stage")
        cnt = sc.get("count")
        if not st:
            continue
        props = st.get("props") or []
        keep = [p for p in props if not (isinstance(p, dict) and p.get("auto") == AUTO)]
        if not isinstance(cnt, dict) or not cnt.get("n"):
            if len(keep) != len(props):
                st["props"] = keep; changed = True
            continue
        n = int(cnt["n"]); thing = thing_of(str(cnt.get("thing", "apple"))) or str(cnt.get("thing", "apple"))
        # the side with room: away from friends / things placed beside the host
        side_load = {1: 0, -1: 0}
        for p in _props({"props": keep}):
            dx = p.get("dx")
            if isinstance(dx, (int, float)) and abs(dx) > 0.05 and p.get("place") not in ("hand", "paws", "wall"):
                side_load[1 if dx > 0 else -1] += 1
        side = int(cnt.get("side") or (1 if side_load[1] <= side_load[-1] else -1))
        dx = round(side * (HOST_HALF + card_width(n) / 2 + 0.06), 3)
        card = {"name": "count_card", "n": n, "thing": thing, "card": True, "size": SIZE, "per_row": per_row(n),
                "dx": dx, "dy": -0.3, "z": 0.5, "at": float(cnt.get("at", 0.2)),
                "step": round(min(0.3, max(0.12, float(cnt.get("step", 1.6 / max(1, n))))), 2), "auto": AUTO}
        new = keep + [card]
        if new != props:
            st["props"] = new; changed = True
        sh = sc.setdefault("shows", {})
        items = sh.get("items") if isinstance(sh.get("items"), list) else ([sh["items"]] if sh.get("items") else [])
        want = f"count_card:{thing}"
        items = [i for i in items if not str(i).startswith("count_card")] + [want]
        if items != sh.get("items"):
            sh["items"] = items; changed = True
    return changed


NUM_RX = re.compile(r"\b(" + "|".join(sorted(NUMS, key=len, reverse=True)) + r"|\d{1,2})\b", re.I)
PAIR_RX = re.compile(r"\b(" + "|".join(sorted(NUMS, key=len, reverse=True)) + r"|\d{1,2})\s+(?:(?:little|small|big|"
                     r"yellow|red|blue|green|pink|round|tiny|happy|baby|toy|more|fluffy|shiny|yummy|juicy)\s+){0,2}"
                     r"([a-z]+)\b", re.I)


def _unquoted(t):
    return re.sub(r"[\"“][^\"”]*[\"”]", " ", t or "")


def check(script, cast_words=()):
    """-> [issues] where spoken counts, things named and the counting card disagree (before any render)."""
    from engine import catalog as CAT
    issues = []
    lesson = str(script.get("lesson_item") or "").strip().lower()
    counting_lesson = bool(re.fullmatch(r"\d{1,2}(\s*-\s*\d{1,2})?", lesson)) or any(
        isinstance(sc.get("count"), dict) for sc in script.get("scenes") or [])
    for sc in script.get("scenes") or []:
        sid = sc.get("id"); st = sc.get("stage") or {}
        nar = sc.get("narration") or ""
        props = _props(st)
        cnt = sc.get("count") if isinstance(sc.get("count"), dict) else None
        if cnt:
            n = cnt.get("n")
            if not isinstance(n, int) or not 1 <= n <= N_MAX:
                issues.append(f"scene {sid}: count n must be a whole number 1-{N_MAX} (got {n!r})")
                continue
            if not thing_of(str(cnt.get("thing", ""))):
                issues.append(f"scene {sid}: the counting card cannot show '{cnt.get('thing')}' (things: "
                              f"{', '.join(THINGS)})")
        hand = [p for p in props if p.get("name") == "count_card" and p.get("auto") != AUTO and p.get("mode") != "line"]
        if hand and counting_lesson:
            issues.append(f"scene {sid}: a counting card is placed by code: remove the count_card prop and write "
                          f"\"count\": {{\"n\": {hand[0].get('n', 1)}, \"thing\": \"{hand[0].get('thing', 'apple')}\"}}")
        nums = [_num(m.group(1)) for m in NUM_RX.finditer(nar)]
        nums = [x for x in nums if x is not None and 0 < x <= N_MAX]
        seq = any(b == a + 1 for a, b in zip(nums, nums[1:]))       # "six, seven": counting aloud
        pairs = []
        for m in PAIR_RX.finditer(nar):
            x, word = _num(m.group(1)), m.group(2).lower()
            th = thing_of(word)
            if x and th:
                pairs.append((x, th, m.group(0)))
            elif x and word in {w for _, (_, _, ws) in CAT.CHARACTERS.items() for w in ws} | {
                    w + "s" for _, (_, _, ws) in CAT.CHARACTERS.items() for w in ws}:
                pairs.append((x, word.rstrip("s"), m.group(0)))
        if cnt and isinstance(cnt.get("n"), int):
            n, th = cnt["n"], thing_of(str(cnt.get("thing", ""))) or cnt.get("thing")
            if nums and max(nums) != n and (seq or pairs):
                issues.append(f"scene {sid}: the narration counts to {max(nums)} but the card shows {n} {th}: "
                              f"say {n} or change \"count\"")
            for x, t, txt in pairs:
                if t == th and x != n:
                    issues.append(f"scene {sid}: the narration says '{txt}' but the card shows {n}")
                elif t != th and thing_of(t):
                    issues.append(f"scene {sid}: the narration counts '{txt}' but the card shows {th}s: count "
                                  f"the same thing (\"thing\": \"{t}\") or change the words")
            if not re.search(r"\b(" + "|".join(map(re.escape, THINGS.get(th, (th, th + "s")) +
                                                 tuple(a for a, v in ALIASES.items() if v == th))) + r")\b", nar, re.I):
                issues.append(f"scene {sid}: the card counts {th}s but the narration never names them: say what "
                              f"is counted (\"{n} {THINGS.get(th, (th, th + 's'))[1 if n > 1 else 0]}\")")
        else:
            staged = [t for t in CAT.staged(st) if not t.get("sub") or t.get("with_card")]

            def on_stage(word):
                """How many separate things on the stage the word names ("toys" -> 3 loose_toys, "circles" -> 3
                circle cards, "ducks" -> duck friends)."""
                keys, quals = set(), set()
                for h in CAT.scan(word, {}):
                    (quals if h["kind"] == "shape" else keys).update(h["keys"])
                if not keys and not quals:
                    th = thing_of(word); keys = {th} if th else {word.rstrip("s")}
                hit = {t["index"]: t["label"].split(":")[0] for t in staged if t["key"] in keys or (t["quals"] & quals)}
                kinds = {}
                for lab in hit.values():
                    kinds[lab] = kinds.get(lab, 0) + 1
                return len(hit) if len(kinds) <= 1 else max(kinds.values())   # "three circles": the 3 cards, not the round cake
            nouns = {m.group(2).lower() for m in PAIR_RX.finditer(nar)} | {
                w.lower() for w in re.findall(r"\b([a-z]+s)\b", nar, re.I) if CAT.scan(w, {})}
            if seq and not pairs and any(on_stage(w) == max(nums) for w in nouns):
                seq = False                          # "One, two, three toys!" with three toys on the stage
            for x, t, txt in pairs:
                if x < 2:
                    continue
                have = on_stage(txt.split()[-1])
                if have != x:
                    issues.append(f"scene {sid}: the narration says '{txt}' but the stage shows {have}: add "
                                  f"\"count\": {{\"n\": {x}, \"thing\": \"{thing_of(t) or t}\"}} (the engine places "
                                  f"exactly {x}) or change the words")
            if seq and not pairs:
                issues.append(f"scene {sid}: the narration counts aloud ({', '.join(map(str, nums))}) but nothing "
                              f"countable is shown: add \"count\": {{\"n\": {max(nums)}, \"thing\": ...}}")
    return issues


if __name__ == "__main__":
    s = json.load(open(os.path.join(sys.argv[1], "src", "script.json")))
    expand(s)
    print(json.dumps(check(s), indent=1, ensure_ascii=False))
