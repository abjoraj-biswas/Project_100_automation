"""Kids narration checks (run by engine/story_rules.py all_checks, so a failing script goes back to REWRITE before
any render; docs/style-guide.md "Natural narration" and "Letters and sounds"):

1. natural narration: a character's name at most once in any 3 lines in a row (he / she / they in between) and no
   more than 2 lines in a row starting the same way;
2. letters and sounds (kids-education letter lessons): every example word starts with the lesson letter AND its
   sound (C as /k/: cat, cake, cookie, carrot; never soft-C circle, city), the spoken sound is the letter's sound
   every time ("C says kuh"), and the letter is on screen (abc_item "char") in every scene that names it.

    python3 -m engine.narration_check <video_dir>
"""
import json, os, re, sys

# the sound each letter is taught with first (written the way the narrator says it) -> phoneme
SOUND_WORDS = {
    "k": {"kuh", "kk", "k-k", "kah", "kuh-kuh"}, "s": {"sss", "ss", "sssss", "suh"}, "b": {"buh", "bb"}, "d": {"duh"},
    "f": {"fff", "ff", "fuh"}, "g": {"guh"}, "h": {"huh", "hhh"}, "j": {"juh"}, "l": {"lll", "luh"}, "m": {"mmm", "muh"},
    "n": {"nnn", "nuh"}, "p": {"puh", "pp"}, "r": {"rrr", "ruh"}, "t": {"tuh", "tt"}, "v": {"vvv", "vuh"},
    "w": {"wuh"}, "y": {"yuh"}, "z": {"zzz", "zuh"}, "ch": {"ch", "chuh"}, "sh": {"shh", "sh", "shhh"},
    "th": {"th", "thh"}, "a": {"a", "ah", "aa"}, "e": {"eh"}, "i": {"ih"}, "o": {"o", "oh", "aw"}, "u": {"uh"},
}
LETTER_SOUND = {"c": "k", "k": "k", "q": "k", "x": "ks", "g": "g", "s": "s"}      # default first sound per letter
HARD_G = {"get", "gets", "girl", "girls", "give", "gives", "gift", "gifts", "giggle", "giggles", "gecko", "geese",
          "gear", "gills", "gimme", "giddy", "gift-wrap"}
SURE_SH = {"sugar", "sure"}
NOT_EXAMPLE = {"can", "come", "could", "cannot", "came", "go", "goes", "get", "got", "see", "say", "says", "so",
               "said", "sounds", "starts", "she", "the", "this", "that", "they", "then", "there", "these", "to", "too",
               "big", "letter", "like", "with", "for", "and", "a", "an", "is", "it", "in", "on", "at", "of", "or",
               "you", "we", "hoot", "bibi", "too", "yes", "now", "look", "find"}
PRONOUN_OK = {"he", "she", "they", "him", "her", "them", "his", "their"}


def first_sound(word):
    """The sound a word starts with (rule-based phonics, good enough for picture-book words)."""
    w = word.lower().strip("'’")
    if not w:
        return ""
    if w[:2] in ("ch", "sh", "th", "ph", "wh", "kn", "wr", "gn"):
        return {"ch": "ch", "sh": "sh", "th": "th", "ph": "f", "wh": "w", "kn": "n", "wr": "r", "gn": "n"}[w[:2]]
    if w.startswith("chr"):
        return "k"
    c = w[0]
    if c == "c":
        return "s" if w[1:2] in ("e", "i", "y") else "k"
    if c == "g":
        return "j" if w[1:2] in ("e", "i", "y") and w not in HARD_G else "g"
    if c == "s":
        return "sh" if w in SURE_SH else "s"
    if c == "k":
        return "k"
    if c == "q":
        return "k"
    if c == "x":
        return "z"
    return c


def _lesson_letter(script):
    """('c', 'k') for a letter lesson ("letter C", "C", "the C sound"), else None."""
    li = str(script.get("lesson_item") or "").strip()
    m = re.fullmatch(r"(?:the\s+)?(?:letter\s+)?([A-Za-z])(?:\s+(?:sound|letter))?(?:\s*\(?/?([a-z]+)/?\)?)?", li, re.I)
    if not m:
        return None
    letter = m.group(1).lower()
    snd = (m.group(2) or "").lower() or script.get("lesson_sound") or LETTER_SOUND.get(letter, letter)
    return letter, str(snd).lower().strip("/")


def _lines(script):
    return [(sc.get("id"), sc.get("narration") or "") for sc in script.get("scenes", [])]


def natural_check(script, cast_names):
    """cast_names: {name: key} or a list of names; "Grandpa" and "Grandpa Owl" count as one character."""
    issues = []
    lines = _lines(script)
    groups = {}
    for nm, key in (cast_names.items() if isinstance(cast_names, dict) else ((n, n) for n in cast_names)):
        g = groups.setdefault(key, set()); g.add(nm)
        if " " in nm:
            g.add(nm.split()[0])
    # 1. a name at most once in any 3 lines in a row
    for key, variants in groups.items():
        name = max(variants, key=len)
        rx = re.compile(r"\b(" + "|".join(re.escape(v) for v in sorted(variants, key=len, reverse=True)) + r")\b", re.I)
        hit = [i for i, (_, t) in enumerate(lines) if rx.search(t)]
        flagged = set()
        for a, b in zip(hit, hit[1:]):
            if b - a < 3 and b not in flagged:
                flagged.add(b)
        if len(flagged) >= 2 or (flagged and len(hit) > len(lines) // 2):
            ids = ", ".join(str(lines[i][0]) for i in sorted(flagged))
            issues.append(f"narration: '{name}' is said in {len(hit)} of {len(lines)} lines (again in scenes {ids} within 3 "
                          f"lines): say a name at most once every 3 lines and use he / she / they in between (the "
                          f"picture shows who it is)")
    # 2. no more than 2 lines in a row starting the same way
    def opener(t):
        w = re.findall(r"[A-Za-z']+", t)
        return w[0].lower() if w else ""
    run = 1
    for i in range(1, len(lines)):
        if opener(lines[i][1]) and opener(lines[i][1]) == opener(lines[i - 1][1]):
            run += 1
            if run == 3:
                issues.append(f"narration: scenes {lines[i - 2][0]}-{lines[i][0]} all start with "
                              f"'{opener(lines[i][1]).title()}': no more than 2 lines in a row may start the same way")
        else:
            run = 1
    return issues


def lesson_check(script):
    ll = _lesson_letter(script)
    if not ll:
        return []
    letter, snd = ll
    L = letter.upper()
    issues = []
    sound_words = SOUND_WORDS.get(snd, set()) | ({snd} if len(snd) > 1 else set())
    all_sounds = {w: k for k, v in SOUND_WORDS.items() for w in v if len(w) > 1}
    for sc in script.get("scenes", []):
        sid, t = sc.get("id"), sc.get("narration") or ""
        names_letter = bool(re.search(rf"(?<![A-Za-z'’]){L}(?![A-Za-z'’])", t)) and not (L in ("A", "I") and
                                                                                          not re.search(rf"\b(letter|big|little) {L}\b|\b{L} (says|is for)\b", t))
        # the spoken sound matches the letter's sound every time ("C says kuh")
        for m in re.finditer(rf"\b{L}\b[^.!?]*?\bsays\s+([A-Za-z\-]+)", t):
            said = m.group(1).lower()
            if said not in sound_words:
                issues.append(f"scene {sid}: '{L} says {m.group(1)}' but {L} is taught as /{snd}/ here "
                              f"(say it the same way every time, e.g. '{L} says {next((x for x in sorted(sound_words) if x.endswith("uh")), snd)}')")
        for w in re.findall(r"[A-Za-z\-]+", t):
            k = all_sounds.get(w.lower())
            if k and k != snd and w.lower() not in sound_words and len(w) > 2 and re.search(r"\bsays?\b|\bsound\b", t, re.I):
                issues.append(f"scene {sid}: the sound '{w}' is /{k}/, not the lesson's /{snd}/")
        # example words: "<word> starts with C", "C is for <word>", "C, like <word>", "kuh, <word>!"
        ex = set(re.findall(rf"\b([A-Za-z]+)\s+(?:starts|begins)\s+with\s+(?:the\s+(?:letter\s+)?)?(?:a\s+)?{L}\b", t, re.I))
        ex |= set(re.findall(rf"\b{L}\s+is\s+for\s+([A-Za-z]+)", t))
        ex |= set(re.findall(rf"\b{L}\b[^.!?]*?\blike\s+([A-Za-z]+)", t))
        for sw in sound_words:
            ex |= set(re.findall(rf"\b{re.escape(sw)}[,!]?\s+([A-Za-z]+)", t, re.I))
        for w in sorted(x for x in ex if x.lower() not in NOT_EXAMPLE and x.lower() not in sound_words):
            if not w.lower().startswith(letter):
                issues.append(f"scene {sid}: the example word '{w}' does not start with {L}")
            elif first_sound(w) != snd:
                issues.append(f"scene {sid}: '{w}' starts with {L} but not with the /{snd}/ sound (it says "
                              f"/{first_sound(w)}/): use a word like "
                              + {"k": "cat, cake, cookie, carrot, cup", "g": "goat, gift, game", "s": "sun, sock, sand"}
                              .get(snd, f"one that starts with /{snd}/"))
        # the letter is on screen, whole and right, wherever it is named
        if names_letter:
            props = [p if isinstance(p, dict) else {"name": p} for p in (sc.get("stage") or {}).get("props") or []]
            shown = [p for p in props if p.get("name") in ("abc_item",) and str(p.get("char") or p.get("letter") or "").lower() == letter]
            wrong = [p for p in props if p.get("name") == "abc_item" and (p.get("char") or p.get("letter"))
                     and str(p.get("char") or p.get("letter")).lower() != letter]
            if wrong:
                issues.append(f"scene {sid}: the letter on screen is '{wrong[0].get('char') or wrong[0].get('letter')}', "
                              f"not {L}")
            if not shown and not any(str(p.get("picture") or p.get("shape") or "").lower() in (letter, f"letter {letter}")
                                     for p in props):
                issues.append(f"scene {sid}: the narration names the letter {L} but no {L} is on screen (abc_item "
                              f"\"item\": \"letter\", \"char\": \"{L}\")")
    return issues


def check(script, cast_names):
    return natural_check(script, cast_names) + lesson_check(script)


if __name__ == "__main__":
    vd = sys.argv[1]
    s = json.load(open(os.path.join(vd, "src", "script.json")))
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from engine import catalog
    print(json.dumps(check(s, catalog.script_cast(s)), indent=1, ensure_ascii=False))
