"""Checks for a news script.json (used by `engine.news_build --preview` and the review).

  fact_issues(script, stories)        every number and proper name on screen or in the narration must appear in the
                                      linked story's source text (stories.json); quotes must be in the sources too
  structure_issues(script)            beat types/fields, story shape, recap quiz, Shorts shape, poll/hot-take rules
  timing_issues(script, timings)      hook in the first 3 s (Shorts 1.5 s), a participation beat every <= 25 s,
                                      Shorts reveal by ~70 %, lengths in range
"""
import json, re, unicodedata

QUIZ = {"guess", "truefalse", "number", "recap_quiz"}
PARTICIPATION = QUIZ | {"poll", "hot_take", "score", "cta"}
TYPES = QUIZ | {"hook", "title", "story", "poll", "hot_take", "score", "cta"}
FORMAT_WORDS = set("""i a an the and or but if so of to in on at for by with as is are was were be comment comments
follow subscribe like share news quiz daily true false guess agree disagree score your you we our today tonight
tomorrow yes no hot take question questions answer answers point points story stories recap shorts short youtube
round final bonus ready let lets here hello hi welcome okay ok now first second third last next number which what who
where when why how option options pick choose time drop vote poll sources source keep play along count countdown
quick one two three four five""".split())
RELIGION = re.compile(r"\b(religio\w*|hindu|muslim|islam\w*|christian\w*|church\w*|temple|mosque|sikh\w*|jew\w*|"
                      r"god|faith|caste|bible|quran|gita|pope)\b", re.I)
WHO_IS_RIGHT = re.compile(r"\b(who is right|who's right|is right\b|was right|is wrong|who is to blame|better party|"
                          r"which party)", re.I)


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = s.replace("’", "'")
    return " " + re.sub(r"[^a-z0-9.%$ ]+", " ", s.replace("'s ", " ")) + " "


def numbers(s):
    """Digits in s, normalized ('1,200' -> '1200', '3.50' -> '3.5')."""
    out = []
    for m in re.findall(r"\d[\d,]*(?:\.\d+)?", s or ""):
        x = m.replace(",", "")
        if "." in x:
            x = x.rstrip("0").rstrip(".")
        out.append(x)
    return out


def names(s):
    """Proper names / acronyms in s: capitalised words not starting a sentence, and ALL-CAPS words (2+ letters)."""
    out = []
    for sent in re.split(r"(?<=[.!?:])\s+|\n", s or ""):
        toks = re.findall(r"[A-Za-z][A-Za-z'’.\-]*", sent)
        for i, w in enumerate(toks):
            core = re.sub(r"['’]s$", "", w).strip(".'’-")
            if len(core) < 2:
                continue
            if core.lower() in FORMAT_WORDS:
                continue
            if core.isupper() and len(core) >= 2:
                out.append(core)
            elif core[0].isupper() and i > 0:
                out.append(core)
    return out


def story_text(st):
    parts = [st.get("headline", ""), st.get("summary", "")]
    for s in st.get("sources", []):
        parts += [s.get("title", ""), s.get("summary", ""), s.get("outlet", "")]
    return " ".join(parts)


def beat_texts(b):
    """(field, text) pairs of a beat that state facts. Decoy options of a guess are not facts (only the answer is)."""
    out = [("narration", b.get("narration", "")), ("reveal", b.get("reveal", ""))]
    for k in ("headline", "text", "question", "statement", "label"):
        if k == "statement" and b.get("type") == "truefalse" and b.get("answer") is False:
            continue        # a FALSE statement is wrong on purpose; its reveal (checked) gives the facts
        if b.get(k):
            out.append((k, str(b[k])))
    if b["type"] in ("guess", "recap_quiz") and b.get("options"):
        a = b.get("answer", 0)
        if isinstance(a, int) and 0 <= a < len(b["options"]):
            out.append(("answer", b["options"][a]))
    if b["type"] == "number" and "value" in b:
        out.append(("value", f"{b.get('value')}"))
    v = b.get("visual") or {}
    for k in ("label", "place", "text"):
        if v.get(k):
            out.append((f"visual.{k}", str(v[k])))
    if v.get("kind") == "number" and "value" in v:
        out.append(("visual.value", str(v["value"])))
    for k in ("labels", "points"):
        for x in v.get(k, []) or []:
            out.append((f"visual.{k}", str(x)))
    for x in v.get("values", []) or []:
        out.append(("visual.values", str(x)))
    for k in ("home", "away", "home_score", "away_score", "formation", "title"):     # football visuals
        if v.get(k) not in (None, ""):
            out.append((f"visual.{k}", str(v[k])))
    for row in v.get("rows", []) or []:                    # league table: [name, value]
        for x in row:
            out.append(("visual.rows", str(x)))
    for ev in v.get("events", []) or []:                   # timeline: [when, what]
        for x in ev:
            out.append(("visual.events", str(x)))
    return [(k, t) for k, t in out if t]


def _videos(script):
    out = [("roundup", script.get("roundup", {}).get("beats", []))]
    for i, sh in enumerate(script.get("shorts", []), 1):
        out.append((f"short_{i}", sh.get("beats", [])))
    return out


def fact_issues(script, stories_by_id):
    """-> list of 'video beat k: ...' problems."""
    keys = {s["key"]: s for s in script.get("stories", [])}
    picked = [stories_by_id.get(s.get("id"), {}) for s in script.get("stories", [])]
    all_text = norm(" ".join(story_text(st) for st in picked))
    all_nums = set(numbers(" ".join(story_text(st) for st in picked)))
    issues = []
    for vid, beats in _videos(script):
        for k, b in enumerate(beats, 1):
            sk = b.get("story")
            if sk and sk not in keys:
                issues.append(f"{vid} beat {k}: story '{sk}' is not in script.json stories"); continue
            if sk and keys[sk].get("id") not in stories_by_id:
                issues.append(f"{vid} beat {k}: story id '{keys[sk].get('id')}' is not in stories.json"); continue
            raw = story_text(stories_by_id[keys[sk]["id"]]) if sk else None
            text, nums = (norm(raw), set(numbers(raw))) if sk else (all_text, all_nums)
            fmt_beat = b.get("type") in ("title", "score", "cta", "hook") and not sk
            for field, s in beat_texts(b):
                for n in numbers(s):
                    if n in nums:
                        continue
                    if fmt_beat and n.isdigit() and int(n) <= 10:
                        continue
                    if b.get("type") == "recap_quiz" and field == "question" and n in ("1", "2", "3"):
                        continue
                    issues.append(f"{vid} beat {k} ({b.get('type')}) {field}: number '{n}' is not in the "
                                  f"{'story' if sk else 'picked stories'}' sources")
                for nm in names(s):
                    parts = [p for p in re.split(r"[\s\-]+", nm) if len(p) > 1]
                    if all(norm(p).strip() and norm(p) in text for p in parts):
                        continue
                    issues.append(f"{vid} beat {k} ({b.get('type')}) {field}: name '{nm}' is not in the "
                                  f"{'story' if sk else 'picked stories'}' sources")
                for q in re.findall(r"[\"“]([^\"”]{12,})[\"”]", s):
                    if b.get("type") == "hot_take" and field == "statement":
                        continue
                    if norm(q).strip() not in text:
                        issues.append(f"{vid} beat {k}: quote \"{q[:40]}\" is not word for word in the sources")
    return list(dict.fromkeys(issues))


REPORT_WORDS = re.compile(r"\b(report|reports|reported|reportedly|according to|rumou?r|rumou?red|linked|talks|could|"
                          r"set to|in line to|close to|nearing)\b", re.I)


def reported_issues(script, stories_by_id):
    """football: a transfer story marked "reported" (no outlet calls it done) is a report, never a done deal: each
    video that covers it must say so ("reportedly", "according to reports", ...)."""
    issues = []
    for s in script.get("stories", []):
        st = stories_by_id.get(s.get("id"), {})
        if not st.get("reported"):
            continue
        for vid, beats in _videos(script):
            text = " ".join(f"{b.get('narration', '')} {b.get('reveal', '')} {b.get('headline', '')} {b.get('kicker', '')}"
                            for b in beats if b.get("story") == s.get("key"))
            if text.strip() and not REPORT_WORDS.search(text):
                issues.append(f"{vid}: story {s.get('key')} is only REPORTED (not confirmed): call it a report "
                              f"(\"reportedly\", \"according to reports\"), never a done deal")
    return issues


def update_issues(script, stories_by_id):
    """A picked story marked "update" (used before, new development since) must say what is new: one of its new_info
    numbers/words in that story's narration, and a beat that says it is an update."""
    issues = reported_issues(script, stories_by_id)
    for s in script.get("stories", []):
        st = stories_by_id.get(s.get("id"), {})
        if not st.get("update"):
            continue
        text = " ".join(f"{b.get('narration', '')} {b.get('reveal', '')} {b.get('headline', '')} {b.get('kicker', '')}"
                        for vid, beats in _videos(script) for b in beats if b.get("story") == s.get("key"))
        t = norm(text)
        if not any(norm(x).strip() and norm(x) in t for x in st.get("new_info", [])):
            issues.append(f"story {s.get('key')} is an UPDATE of an earlier video ('{st.get('previous', '')[:60]}'): say "
                          f"what is new (one of: {', '.join(st.get('new_info', [])[:6])})")
        if not re.search(r"\b(update|new|now|latest|today)\b", text, re.I):
            issues.append(f"story {s.get('key')} is an UPDATE: say so (e.g. kicker \"UPDATE\", 'new today: ...')")
    return issues


def structure_issues(script, stories_range=(3, 5), plan=None):
    """plan (make.py's src/plan.json): {"roundup": bool, "stories": n} = exactly n stories, roundup or Shorts only."""
    issues = []
    st = script.get("stories", [])
    plan = plan or {}
    if plan.get("stories"):
        if len(st) != plan["stories"]:
            issues.append(f"{len(st)} stories picked, this run wants exactly {plan['stories']}")
    elif not stories_range[0] <= len(st) <= stories_range[1]:
        issues.append(f"{len(st)} stories picked, want {stories_range[0]}-{stories_range[1]}")
    want_roundup = plan.get("roundup", True)
    if not want_roundup and script.get("roundup", {}).get("beats"):
        issues.append("this run makes Shorts only: leave roundup.beats empty")
    keys = [s.get("key") for s in st]
    if len(set(keys)) != len(keys):
        issues.append("story keys are not unique")
    shorts = script.get("shorts", [])
    if len(shorts) != len(st):
        issues.append(f"{len(shorts)} Shorts for {len(st)} stories: one Short per story")
    for vid, beats in _videos(script):
        if not beats:
            if vid != "roundup":
                issues.append(f"{vid}: no beats")
            continue
        for k, b in enumerate(beats, 1):
            t = b.get("type")
            if t not in TYPES:
                issues.append(f"{vid} beat {k}: unknown type '{t}'"); continue
            if not (b.get("narration") or "").strip():
                issues.append(f"{vid} beat {k} ({t}): no narration")
            if t in ("guess", "recap_quiz"):
                o = b.get("options") or []
                if not 2 <= len(o) <= 4:
                    issues.append(f"{vid} beat {k} ({t}): needs 2-4 options")
                if not (isinstance(b.get("answer"), int) and 0 <= b["answer"] < len(o)):
                    issues.append(f"{vid} beat {k} ({t}): answer must be the index of the right option")
            if t == "truefalse" and not isinstance(b.get("answer"), bool):
                issues.append(f"{vid} beat {k} (truefalse): answer must be true or false")
            if t == "number" and not isinstance(b.get("value"), (int, float)):
                issues.append(f"{vid} beat {k} (number): value must be a number")
            if t in QUIZ and not (b.get("reveal") or "").strip():
                issues.append(f"{vid} beat {k} ({t}): no reveal (every guess/quiz needs a spoken reveal)")
            if t == "poll":
                if len(b.get("options") or []) != 2:
                    issues.append(f"{vid} beat {k} (poll): needs exactly 2 options (A/B)")
                if WHO_IS_RIGHT.search(b.get("question", "") + " " + b.get("narration", "")):
                    issues.append(f"{vid} beat {k} (poll): polls ask predictions/preferences, never who is right")
            if t in ("poll", "hot_take"):
                sk = b.get("story")
                story = next((s for s in st if s.get("key") == sk), {})
                txt = " ".join(str(b.get(x, "")) for x in ("statement", "question", "narration"))
                if t == "hot_take" and (story.get("category") == "politics" or RELIGION.search(txt)):
                    issues.append(f"{vid} beat {k} (hot_take): never on politics or religion")
                if t == "poll" and RELIGION.search(txt):
                    issues.append(f"{vid} beat {k} (poll): no polls about religion")
            if t == "story" and not (b.get("headline") or "").strip():
                issues.append(f"{vid} beat {k} (story): needs a headline (our own words)")
            if t == "story" and (b.get("visual") or {}).get("kind") == "map":
                from engine.news_gfx import find_place
                if not find_place((b.get("visual") or {}).get("place", "")):
                    issues.append(f"{vid} beat {k}: map place '{b['visual'].get('place')}' unknown (use a country, "
                                  f"an Indian state or a big city)")
    rb = script.get("roundup", {}).get("beats", [])
    if want_roundup and not rb:
        issues.append("roundup: no beats")
    if rb and want_roundup:
        if rb[0].get("type") != "hook":
            issues.append("roundup: the first beat must be a hook")
        if rb[-1].get("type") != "cta":
            issues.append("roundup: the last beat must be a cta")
        rq = [b for b in rb if b.get("type") == "recap_quiz"]
        if len(rq) != 3:
            issues.append(f"roundup: {len(rq)} recap_quiz beats, want exactly 3 near the end")
        if not any(b.get("type") == "score" for b in rb):
            issues.append("roundup: no score beat ('comment your score out of 3')")
        for s in st:
            sb = [b for b in rb if b.get("story") == s.get("key")]
            if not any(b.get("type") == "story" for b in sb):
                issues.append(f"roundup: story {s.get('key')} has no story beat")
            if not any(b.get("type") in QUIZ - {"recap_quiz"} | {"poll", "hot_take"} for b in sb):
                issues.append(f"roundup: story {s.get('key')} has no question/guess beat")
    for i, sh in enumerate(shorts, 1):
        bs = sh.get("beats", [])
        if bs and bs[0].get("type") != "hook":
            issues.append(f"short_{i}: the first beat must be a hook")
        if bs and bs[-1].get("type") != "cta":
            issues.append(f"short_{i}: must end on a cta (comment question)")
        part = [b for b in bs if b.get("type") in ("guess", "truefalse", "number", "poll")]
        if len(part) != 1:
            issues.append(f"short_{i}: needs exactly one guess/truefalse/number/poll beat (has {len(part)})")
        stk = sh.get("stickers") or {}
        if not stk.get("question") or len(stk.get("options", [])) != 2:
            issues.append(f"short_{i}: stickers needs a question and exactly 2 options")
    for k in ("titles", "tags", "pinned_comment", "community_post", "description"):
        if not script.get(k):
            issues.append(f"script.json has no '{k}'")
    if len(script.get("titles", [])) and len(script["titles"]) != 5:
        issues.append(f"{len(script['titles'])} titles, want 5")
    return issues


def timing_issues(vid, beats, timings, rng, short=False, max_gap=25.0):
    """timings: per beat dicts with start, dur, q0, q1, h0, h1, r0, r1 (relative to the beat start)."""
    issues = []
    total = timings[-1]["start"] + timings[-1]["dur"] if timings else 0
    if not rng[0] <= total <= rng[1]:
        issues.append(f"{vid}: length {total:.1f}s outside {rng[0]}-{rng[1]}s: shorten/lengthen narration")
    if beats and beats[0].get("type") == "hook":
        # the hook text is on screen from 0.1 s; its spoken line must be short enough to land in the first seconds
        first = timings[0]["start"] + timings[0]["q1"]
        limit = 3.2 if short else 4.0
        if first > limit:
            issues.append(f"{vid}: hook line takes {first:.1f}s (max {limit}s): shorten the hook so it lands in the "
                          f"first {1.5 if short else 3} s")
    starts = [tm["start"] for b, tm in zip(beats, timings) if b.get("type") in PARTICIPATION]
    gaps = [b - a for a, b in zip([0.0] + starts, starts + [total])]
    worst = max(gaps) if gaps else total
    if not short and worst > max_gap:
        i = gaps.index(worst)
        issues.append(f"{vid}: {worst:.0f}s without a participation beat (before beat at {starts[i] if i < len(starts) else total:.0f}s); "
                      f"max {max_gap:.0f}s: add a guess/poll/true-false or shorten the story beats")
    if short:
        rv = [tm["start"] + tm["r0"] for b, tm in zip(beats, timings) if b.get("type") in QUIZ and tm.get("r0") is not None]
        if rv and rv[0] > 0.72 * total:
            issues.append(f"{vid}: reveal at {rv[0]:.1f}s of {total:.1f}s; reveal by ~70 %")
    return issues


# ---------------------------------------------------------------- which video an issue belongs to; what to rebuild
def video_ids(script):
    return [v for v, beats in _videos(script) if beats]


def issue_videos(issue, script):
    """Videos an issue is about: 'roundup: ...', 'short_2 beat 3 ...' -> that video; 'story B ...' -> every video with
    beats about story B; anything else (titles, tags, picked-story count...) -> [] (extra files only, no re-render)."""
    m = re.match(r"\s*(roundup|short_\d+)\b", issue)
    if m:
        return [m.group(1)]
    m = re.search(r"\bstory ([A-Z])\b", issue)
    if m:
        return [v for v, beats in _videos(script) if any(b.get("story") == m.group(1) for b in beats)]
    return []


def video_hashes(script):
    """Hash of each video's beats (what its picture and sound are made from)."""
    import hashlib
    return {v: hashlib.sha1(json.dumps(beats, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
            for v, beats in _videos(script) if beats}


def rebuild_plan(issues, before, script_after):
    """-> dict(rebuild=[...], kept=[...], why={video: reason}): the videos the issues name + every video whose beats
    changed (hash before vs after the FIX); all other finished videos are kept as they are."""
    after = video_hashes(script_after)
    why = {}
    for i in issues:
        for v in issue_videos(i, script_after):
            if v in after:
                why.setdefault(v, f"flagged: {i[:90]}")
    for v, h in after.items():
        if before.get(v) != h:
            why.setdefault(v, "its beats changed in the FIX" if v in before else "new video")
    order = list(after)
    return dict(rebuild=[v for v in order if v in why], kept=[v for v in order if v not in why], why=why)


# ---------------------------------------------------------------- hard rules (no Claude)
SIG = lambda s: {w for w in re.findall(r"[a-z0-9]+", norm(s)) if len(w) > 3 and w not in FORMAT_WORDS} | set(numbers(s))


def answer_issues(script, stories_by_id):
    """Every quiz/guess answer must match the facts of its own story, and the spoken reveal must give that answer."""
    keys = {s["key"]: s for s in script.get("stories", [])}
    issues = []
    for vid, beats in _videos(script):
        for k, b in enumerate(beats, 1):
            t = b.get("type")
            if t not in QUIZ:
                continue
            st = stories_by_id.get(keys.get(b.get("story"), {}).get("id"), {}) if b.get("story") else {}
            src = norm(story_text(st)) if st else None
            rev = b.get("reveal", "")
            if t in ("guess", "recap_quiz"):
                o, a = b.get("options") or [], b.get("answer")
                if not (isinstance(a, int) and 0 <= a < len(o)):
                    continue
                sig = SIG(o[a])
                if src is not None and sig and not any(f" {w} " in src for w in sig):
                    issues.append(f"{vid} beat {k} ({t}): the answer '{o[a]}' is not supported by story "
                                  f"{b.get('story')}'s sources")
                if sig and not any(f" {w} " in norm(rev) for w in sig) and "abcd"[a] not in norm(rev).split():
                    issues.append(f"{vid} beat {k} ({t}): the reveal '{rev[:60]}' does not give the answer '{o[a]}'")
            elif t == "number":
                v = b.get("value")
                if isinstance(v, (int, float)):
                    vs = numbers(f"{v:g}")
                    if vs and vs[0] not in numbers(rev):
                        issues.append(f"{vid} beat {k} (number): the reveal '{rev[:60]}' does not say {v:g}")
            elif t == "truefalse":
                r = norm(rev)
                said_true, said_false = " true " in r, " false " in r or " not true " in r
                if b.get("answer") is True and said_false and not said_true:
                    issues.append(f"{vid} beat {k} (truefalse): answer is TRUE but the reveal says false")
                if b.get("answer") is False and said_true and not said_false:
                    issues.append(f"{vid} beat {k} (truefalse): answer is FALSE but the reveal says true")
    return issues


def titles_issues(titles, script):
    """titles.txt: every number and name in a title must be in the script (narration / on-screen text / labels)."""
    text = norm(" ".join([script.get("title", "")] + [s.get("label", "") for s in script.get("stories", [])] +
                         [t for v, beats in _videos(script) for b in beats for _, t in beat_texts(b)]))
    nums = set(numbers(text))
    issues = []
    for t in titles:
        for n in numbers(t):
            if n not in nums:
                issues.append(f"titles.txt: '{t[:60]}' has the number {n}, which is not in the script")
        for nm in names(t):
            if not all(norm(p) in text for p in re.split(r"[\s\-]+", nm) if len(p) > 1):
                issues.append(f"titles.txt: '{t[:60]}' names '{nm}', which is not in the script")
    return issues


def staleness_issues(script, stories_by_id, now_iso, max_hours=48):
    """No picked story whose newest source is older than max_hours, unless it is marked "update"."""
    import datetime
    now = datetime.datetime.fromisoformat(now_iso)
    issues = []
    for s in script.get("stories", []):
        st = stories_by_id.get(s.get("id"), {})
        if st.get("update") or not st.get("updated"):
            continue
        age = (now - datetime.datetime.fromisoformat(st["updated"])).total_seconds() / 3600
        if age > max_hours:
            issues.append(f"story {s.get('key')}: newest source is {age:.0f} h old (> {max_hours} h) and it is not "
                          f"marked as an update")
    return issues


if __name__ == "__main__":
    # python3 -m engine.news_check rebuild-plan <video_dir> --before <script.json before the FIX> [--issue "..."]...
    import argparse, os
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["rebuild-plan"]); ap.add_argument("video_dir")
    ap.add_argument("--before", required=True); ap.add_argument("--issue", action="append", default=[])
    a = ap.parse_args()
    before = video_hashes(json.load(open(a.before)))
    after = json.load(open(os.path.join(a.video_dir, "src", "script.json")))
    print(json.dumps(rebuild_plan(a.issue, before, after), indent=1, ensure_ascii=False))
