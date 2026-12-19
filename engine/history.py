"""Per-channel script history = the permanent STORY LEDGER, so no story is ever made twice.

history/<channel>.jsonl keeps one line per finished video: title, topic, one-line premise, plot beats, characters and
side characters, setting, twist/lesson, key phrases (and the narration). It lives outside output/, so it survives when
old videos are deleted; scripts still in output/ are merged in too. The ledger block comes from script.json "ledger"
(written by CREATE); missing fields are derived from the scenes.

    python3 -m engine.history check   <video_dir> [--judge]   # exit 1 if src/script.json repeats an earlier story
    python3 -m engine.history similar A B [--no-judge]       # score one pair; A/B = video_dir, script.json or
                                                             # <channel>:<n> (the n-th ledger line)
    python3 -m engine.history record  <video_dir>             # add src/script.json to the ledger (make.py does this)
    python3 -m engine.history list    <channel>               # what a channel has already made
    python3 -m engine.history summary <channel> [N]           # the compact last-N premises CREATE prompts get

The check (story channels: kids-cartoon, kids-education, horror; news channels use the title/phrase part only):
  - same title or same premise as an earlier video -> reject
  - word/phrase overlap of the narration (3-word phrases, > 20 %) or of premise + plot (> 45 %) -> reject
  - a repeated sentence (6+ words, word for word) -> reject
  - same broad topic: allowed only with a new setting, new side character(s) and a new lesson/twist -> else reject
  - kids channels: engine/similarity.py scores topic, host, mystery type, locations, ending and hook pattern against the
    channel's last 10 videos (0-100; over the limit -> reject), and the script follows its topic plan entry
  - --judge: ONE Haiku call scores premise + plot against the last 10 videos + the 2 lexically closest older ones, 0-10;
    >= 6 -> reject
make.py runs all of it at the script stage (engine/script_gate.py), before the staging precheck and any render; on a
reject Claude rewrites (max 2 tries), and a script that still fails is never rendered.
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST_DIR = os.path.join(ROOT, "history")
MAX_OVERLAP = 0.20        # share of a new script's 3-word phrases that may appear in one old script
MAX_PLOT_OVERLAP = 0.45   # share of premise+plot word pairs that may appear in one old story
JUDGE_REJECT = 6          # Haiku similarity score (0-10) at which a story counts as a repeat
JUDGE_RECENT, JUDGE_OLDER = 10, 2   # the judge reads the last 10 videos + the 2 lexically closest older ones
KIDS = {"kids-cartoon", "kids-education"}
MIN_SENTENCE_WORDS = 6
# Channels whose words are fixed by a source text (traditional rhymes) may repeat lyrics; only titles count there.
LYRIC_CHANNELS = {"nursery-rhymes-songs"}
STORY_FIELDS = ("premise", "plot", "characters", "side_characters", "setting", "lesson", "key_phrases")


def norm(s):
    return re.sub(r"[^a-z0-9 ]+", "", (s or "").lower()).strip()


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text or "") if s.strip()]


def _scenes_text(script):
    return " ".join(s.get("narration", "") for s in script.get("scenes", []))


def _news_text(script):
    """News scripts: roundup + Shorts beats (narration and reveals)."""
    beats = list(script.get("roundup", {}).get("beats", []))
    for sh in script.get("shorts", []):
        beats += sh.get("beats", [])
    return " ".join(f"{b.get('narration', '')} {b.get('reveal', '')}".strip() for b in beats)


def ledger_of(script):
    """The story's ledger fields: script.json "ledger" block, gaps derived from the scenes."""
    L = dict(script.get("ledger") or {})
    scenes = script.get("scenes", [])
    if not L.get("premise"):
        L["premise"] = " ".join(_sentences(_scenes_text(script))[:2])[:240]
    if not L.get("plot"):
        L["plot"] = [(_sentences(s.get("narration", "")) or [""])[0][:90] for s in scenes][:12]
    if not L.get("setting"):
        sets = [((s.get("stage") or {}).get("set")) for s in scenes]
        L["setting"] = ", ".join(dict.fromkeys(x for x in sets if x)) or ""
    if not L.get("lesson"):
        L["lesson"] = script.get("lesson") or script.get("twist") or ""
    for k in ("characters", "side_characters", "key_phrases", "plot"):
        v = L.get(k) or []
        L[k] = [v] if isinstance(v, str) else list(v)
    return {k: L.get(k, "") for k in STORY_FIELDS}


def _entry(script, video_dir):
    e = {"video_dir": os.path.relpath(os.path.abspath(video_dir), ROOT),
         "channel": script.get("channel", ""), "date": script.get("date", ""), "topic": script.get("topic", ""),
         "title": script.get("title", ""),
         "narration": _scenes_text(script) or _news_text(script)}
    if script.get("scenes"):
        e.update(ledger_of(script))
        if script.get("sub_genre"):
            e["sub_genre"] = script["sub_genre"]
        if script.get("channel") in KIDS:
            from engine import similarity
            e["facts"] = similarity.facts(script)
    return e


def _load_script(video_dir):
    p = video_dir if video_dir.endswith(".json") else os.path.join(video_dir, "src", "script.json")
    return json.load(open(p)) if os.path.exists(p) else None


def _order(e):
    """Sort key: the day and number of the video folder (output/<date>/<channel>/video<N>)."""
    m = re.search(r"(\d{4}-\d\d-\d\d)/[^/]+/video(\d+)", e.get("video_dir") or "")
    return (m.group(1), int(m.group(2))) if m else ("", 0)


def never_rendered(video_dir):
    """True for a script the script-stage checks refused: it was never made, so it is no earlier story."""
    try:
        return json.load(open(os.path.join(video_dir, "status.json"))).get("state") == "script_rejected"
    except (OSError, ValueError, AttributeError):
        return False


def load_entry(video_dir):
    return _entry(_load_script(video_dir) or {}, video_dir)


def earlier(video_dir):
    """The channel's ledger entries made before this video, oldest first."""
    me = load_entry(video_dir)
    ch = me["channel"] or os.path.basename(os.path.dirname(os.path.abspath(video_dir)))
    return [e for e in entries(ch) if e.get("video_dir") != me["video_dir"] and _order(e) <= _order(me)]


def entries(channel):
    """Every script this channel has made, oldest first: history file + any script.json still in output/."""
    out, seen = [], set()
    path = os.path.join(HIST_DIR, f"{channel}.jsonl")
    if os.path.exists(path):
        for line in open(path):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            out.append(_fill(e)); seen.add(e.get("video_dir"))
    for p in sorted(glob.glob(os.path.join(ROOT, "output", "*", channel, "video*", "src", "script.json"))):
        vd = os.path.dirname(os.path.dirname(p))
        rel = os.path.relpath(vd, ROOT)
        if rel in seen or never_rendered(vd):
            continue
        try:
            out.append(_entry(json.load(open(p)), vd))
        except Exception:
            pass
    return sorted(out, key=_order)


def _fill(e):
    """Older ledger lines (before the ledger fields existed) of story channels: premise/plot from the narration."""
    if "premise" in e or not e.get("narration") or str(e.get("channel", "")).startswith(("news", "football")):
        return e
    sents = _sentences(e["narration"])
    e = dict(e, premise=" ".join(sents[:2])[:240], plot=[x[:90] for x in sents[2:14:2]], characters=[],
             side_characters=[], setting="", lesson="", key_phrases=[], derived=True)
    return e


def resolve(arg):
    """A video_dir / script.json on disk, or a ledger line: "<channel>:<n>" (1-based) or a video_dir in a ledger.
    -> ledger entry"""
    if os.path.exists(arg):
        s = _load_script(arg)
        return _entry(s, os.path.dirname(os.path.dirname(arg)) if arg.endswith(".json") else arg)
    if re.fullmatch(r"[\w-]+:\d+", arg):
        ch, n = arg.split(":")
        return entries(ch)[int(n) - 1]
    for f in glob.glob(os.path.join(HIST_DIR, "*.jsonl")):
        for e in entries(os.path.basename(f)[:-6]):
            if e.get("video_dir") == arg.rstrip("/"):
                return e
    raise SystemExit(f"not found: {arg} (a video_dir, a script.json, or <channel>:<n> from the ledger)")


def used_topics(channel):
    return sorted({e["topic"] for e in entries(channel) if e.get("topic")}, key=str.lower)


def record(video_dir):
    s = _load_script(video_dir)
    if not s:
        return False
    e = _entry(s, video_dir)
    ch = e["channel"] or os.path.basename(os.path.dirname(os.path.abspath(video_dir)))
    path = os.path.join(HIST_DIR, f"{ch}.jsonl")
    if os.path.exists(path) and any(json.loads(l).get("video_dir") == e["video_dir"] for l in open(path) if l.strip()):
        lines = [l for l in open(path) if l.strip() and json.loads(l).get("video_dir") != e["video_dir"]]
        open(path, "w").writelines(lines)          # re-record: replace the old line for this video
    os.makedirs(HIST_DIR, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return True


def summary(channel, n=30):
    """Compact ledger for the CREATE prompt: one line per story (last n)."""
    lines = []
    for e in entries(channel)[-n:]:
        prem = e.get("premise") or " ".join(_sentences(e.get("narration", ""))[:1])
        side = ", ".join(e.get("side_characters") or [])
        bits = [f"\"{e.get('title', '')}\"", prem[:140]]
        if e.get("setting"):
            bits.append(f"set: {e['setting'][:40]}")
        if side:
            bits.append(f"side: {side[:40]}")
        if e.get("lesson"):
            bits.append(f"lesson/twist: {e['lesson'][:70]}")
        lines.append("  - " + " | ".join(bits))
    return "\n".join(lines) or "  (none yet)"


# ---------------------------------------------------------------- similarity
def _grams(text, n=3):
    w = norm(text).split()
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def overlap(new, old, n=3):
    a, b = _grams(new, n), _grams(old, n)
    return len(a & b) / len(a) if a else 0.0


def _story_text(e):
    return f"{e.get('premise', '')} {' '.join(e.get('plot') or [])}"


def repeated_sentences(new_text, old_text):
    old = {norm(s) for s in _sentences(old_text) if len(norm(s).split()) >= MIN_SENTENCE_WORDS}
    return [s for s in _sentences(new_text) if len(norm(s).split()) >= MIN_SENTENCE_WORDS and norm(s) in old]


def lexical(me, e):
    """-> dict(narration, plot) overlaps of story `me` against earlier entry `e`."""
    return dict(narration=overlap(me.get("narration", ""), e.get("narration", "")),
                plot=overlap(_story_text(me), _story_text(e) or e.get("narration", ""), 2))


JUDGE_SYSTEM = ("You judge whether a NEW short story is a repeat of OLDER stories from the same channel. Score each older "
                "story 0-10 for how similar its premise and plot are to the new one: 0 = unrelated, 3 = same broad topic "
                "but a clearly new situation, setting and turn, 6 = the same story idea retold with small changes, "
                "10 = the same story. Judge story idea and plot shape, not shared topic words or the hero's name. "
                "Answer ONLY with JSON: {\"scores\": [{\"id\": \"...\", \"score\": 0, \"why\": \"<8 words\"}]}")


def judge(me, olds):
    """One Haiku call: similarity 0-10 of `me` against each of `olds`. -> (scores {id: (score, why)}, cost, error)"""
    from engine.haiku import ask_json
    def card(e):
        return (f"title: {e.get('title', '')}\npremise: {e.get('premise', '')}\nplot: {' / '.join(e.get('plot') or [])}\n"
                f"setting: {e.get('setting', '')}\nside characters: {', '.join(e.get('side_characters') or [])}\n"
                f"lesson/twist: {e.get('lesson', '')}")
    prompt = "NEW STORY\n" + card(me) + "\n\nOLDER STORIES\n" + "\n\n".join(
        f"[id {k}]\n{card(e)}" for k, e in enumerate(olds, 1))
    data, cost, err = ask_json(JUDGE_SYSTEM, prompt)
    out = {}
    for x in (data or {}).get("scores", []):
        try:
            out[int(str(x.get("id")).strip("[] id"))] = (float(x.get("score", 0)), str(x.get("why", ""))[:80])
        except (ValueError, TypeError):
            pass
    return out, cost, err


def compare(me, e, ch=""):
    """Rule-based reasons why story `me` repeats earlier entry `e` (empty list = fine)."""
    issues = []
    where = f"{e.get('video_dir')} ('{e.get('title')}')"
    if norm(e.get("title")) and norm(e.get("title")) == norm(me.get("title")):
        issues.append(f"title '{me.get('title')}' was already used by {e.get('video_dir')}")
    if ch in LYRIC_CHANNELS:
        return issues
    if norm(me.get("premise")) and norm(me.get("premise")) == norm(e.get("premise")):
        issues.append(f"same premise as {where}")
    lx = lexical(me, e)
    if lx["narration"] > MAX_OVERLAP:
        issues.append(f"narration repeats {lx['narration']:.0%} of the phrases in {where}; max {MAX_OVERLAP:.0%}. "
                      f"Write a different story/wording.")
    if me.get("premise") and e.get("premise") and lx["plot"] > MAX_PLOT_OVERLAP:
        issues.append(f"premise + plot repeat {lx['plot']:.0%} of {where}; max {MAX_PLOT_OVERLAP:.0%}")
    rep = repeated_sentences(me.get("narration", ""), e.get("narration", ""))
    if rep:
        issues.append(f"{len(rep)} sentence(s) repeated word for word from {where}: \"{rep[0][:70]}\"")
    if me.get("premise") is not None and norm(me.get("topic")) and norm(me.get("topic")) == norm(e.get("topic")):
        same = []
        if norm(me.get("setting")) and norm(me.get("setting")) == norm(e.get("setting")):
            same.append("setting")
        sm = {norm(x) for x in me.get("side_characters") or []} & {norm(x) for x in e.get("side_characters") or []}
        if sm - {""}:
            same.append(f"side character ({', '.join(sorted(sm))})")
        if norm(me.get("lesson")) and overlap(me.get("lesson", ""), e.get("lesson", ""), 2) > 0.6:
            same.append("lesson/twist angle")
        if same:
            issues.append(f"topic '{me.get('topic')}' was made before ({where}): a repeat topic needs a NEW setting, "
                          f"side character and lesson angle; same {', '.join(same)}")
    return issues


def check(video_dir, use_judge=False):
    """-> dict(ok, issues, judged [(video_dir, score, why)], similarity, cost_usd, judge_error). Without the judge it
    costs nothing (no Claude call)."""
    s = _load_script(video_dir)
    if not s:
        return dict(ok=False, issues=[f"no src/script.json in {video_dir}"], judged=[], cost_usd=0.0)
    me = _entry(s, video_dir)
    ch = me["channel"] or os.path.basename(os.path.dirname(os.path.abspath(video_dir)))
    olds = [e for e in entries(ch) if e.get("video_dir") != me["video_dir"]]
    issues, sim = [], None
    for e in olds:
        issues += compare(me, e, ch)
    from engine import variety     # STORY_ADVENTURE variety rules (locations, mystery type, hook/caption patterns)
    issues += variety.check(s, video_dir)
    if ch in KIDS and s.get("scenes"):
        from engine import similarity, topic_plan
        plan = topic_plan.of_video(video_dir)
        si, sim = similarity.compare(me, [e for e in olds if _order(e) <= _order(me)])
        issues += si + topic_plan.script_issues(s, plan)
        if plan:
            issues += similarity.ending_issues(s, plan["ending_type"])
    judged, cost, jerr = [], 0.0, None
    if use_judge:
        ji, judged, cost, jerr = judge_check(video_dir)
        issues += ji
    return dict(ok=not issues, issues=issues, judged=judged, similarity=sim, cost_usd=cost, judge_error=jerr)


def judge_check(video_dir):
    """The Haiku judge alone: this story against the channel's last 10 videos + the 2 lexically closest older ones.
    -> (issues, judged [(video_dir, score, why)], cost, error)"""
    s = _load_script(video_dir) or {}
    me = _entry(s, video_dir)
    ch = me["channel"] or os.path.basename(os.path.dirname(os.path.abspath(video_dir)))
    olds = [e for e in entries(ch) if e.get("video_dir") != me["video_dir"]]
    if not olds or not s.get("scenes") or ch in LYRIC_CHANNELS:
        return [], [], 0.0, None
    old = sorted(olds[:-JUDGE_RECENT], key=lambda e: -(lexical(me, e)["plot"] + lexical(me, e)["narration"]))[:JUDGE_OLDER]
    ranked = old + olds[-JUDGE_RECENT:]
    scores, cost, jerr = judge(me, ranked)
    if not scores and not jerr:
        jerr = "the judge gave no scores"
    issues, judged = [], []
    for k, e in enumerate(ranked, 1):
        sc, why = scores.get(k, (None, ""))
        judged.append((e.get("video_dir"), sc, why))
        if sc is not None and sc >= JUDGE_REJECT:
            issues.append(f"similarity judge: {sc:g}/10 vs {e.get('video_dir')} ('{e.get('title')}'): {why}. "
                          f"Write a clearly different story.")
    return issues, judged, cost, jerr


def similar(a, b, use_judge=True):
    """Score one pair (demo / debugging): lexical overlaps, rule reasons and the Haiku score."""
    ea, eb = resolve(a), resolve(b)
    out = dict(a=ea["title"], b=eb["title"], **{k: round(v, 3) for k, v in lexical(ea, eb).items()},
               reasons=compare(ea, eb, ea.get("channel", "")))
    if use_judge:
        sc, cost, err = judge(ea, [eb])
        out.update(judge_score=sc.get(1, (None,))[0], judge_why=sc.get(1, (None, ""))[1], cost_usd=cost,
                   judge_error=err)
    rejected = bool(out["reasons"]) or (out.get("judge_score") or 0) >= JUDGE_REJECT
    out["verdict"] = "REJECT (repeat)" if rejected else "PASS (new story)"
    return out


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    flags = {x for x in sys.argv[1:] if x.startswith("--")}
    if not args or args[0] not in ("check", "record", "list", "similar", "summary"):
        sys.exit(__doc__)
    cmd = args[0]
    if cmd == "list":
        for e in entries(args[1]):
            print(f"{e.get('video_dir')}: {e.get('topic')} | {e.get('title')}")
    elif cmd == "summary":
        print(summary(args[1], int(args[2]) if len(args) > 2 else 30))
    elif cmd == "record":
        print("recorded" if record(args[1]) else "nothing to record (no src/script.json)")
    elif cmd == "similar":
        print(json.dumps(similar(args[1], args[2], "--no-judge" not in flags), indent=1, ensure_ascii=False))
    else:
        r = check(args[1], "--judge" in flags)
        from engine.log import log
        log("history", "check", video=args[1], unique=r["ok"], issues=r["issues"], judged=r["judged"],
            cost_usd=r["cost_usd"])
        if "--json" in flags:
            print(json.dumps(r, ensure_ascii=False))
        for i in r["issues"]:
            print("NOT UNIQUE:", i)
        for vd, sc, why in r["judged"]:
            print(f"judge: {sc}/10 vs {vd} ({why})")
        if r.get("judge_error"):
            print("judge error:", r["judge_error"])
        if r["issues"]:
            sys.exit(1)
        print("unique: no earlier story of this channel repeats this title, premise, plot or narration")


if __name__ == "__main__":
    main()
