"""The script stage for the story channels: every check that needs only src/script.json, run BEFORE the staging precheck
and before any render. make.py sends a failing script back to REWRITE with the reason; a script that still fails is never
rendered (status.json state "script_rejected").

    python3 -m engine.script_gate <video_dir> [--no-claude]

Kinds, in the order they are sent back:
  duplicate    the story ledger (engine/history.py): repeated title / premise / phrases, the variety rules, the topic plan
               entry, the ending type, the similarity score against the last 10 videos (engine/similarity.py), then the
               Haiku judge
  show         kids: engine/story_rules.py (show, don't tell; capabilities; narration; counting; story logic; caption,
               description and "visual" lines name only what is staged) + the made-for-kids prompt rules
  description  the Haiku description-vs-scenes check (engine/story_verify.py)
  safety       the Haiku safety / facts / continuity check
The free checks run first; Claude (Haiku) is asked only when they all pass, and its answers are kept with a fingerprint
of the script, so an unchanged script is never asked about twice. Result: review/script_gate.json (+ review/ledger.json,
which the gate after the render reads).
"""
import hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
KINDS = ("duplicate", "show", "description", "safety")


def _read(path):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return {}


def _judge(vd):
    """The ledger judge, asked once per story (title, premise, plot, setting, side characters, lesson)."""
    from engine import history
    me = history.load_entry(vd)
    key = hashlib.sha256(json.dumps([me.get(k) for k in ("title", "premise", "plot", "setting", "side_characters", "lesson")],
                                    ensure_ascii=False).encode()).hexdigest()
    p = os.path.join(vd, "review", "judge.json")
    known = _read(p)                 # {story fingerprint: answer}
    if key in known:
        return dict(known[key], cost=0.0)
    total = 0.0
    for _ in range(2):
        issues, judged, cost, err = history.judge_check(vd)
        total += cost
        if not err:
            break
    out = dict(issues=issues, judged=judged, error=err, cost=round(total, 5))
    if not err:
        json.dump(dict(known, **{key: out}), open(p, "w"), indent=1, ensure_ascii=False)
    return out


def run(video_dir, use_claude=True):
    """-> dict(ok, issues {kind: [...]}, similarity, judged, cost, error)"""
    from engine import history, story_rules, story_verify
    vd = os.path.abspath(video_dir)
    os.makedirs(os.path.join(vd, "review"), exist_ok=True)
    s, ch = story_verify.load(vd)
    issues = {k: [] for k in KINDS}
    led = history.check(vd)
    issues["duplicate"] = list(led["issues"])
    if ch.get("made_for_kids"):
        issues["show"] += story_verify.kids_prompt_issues(s)
    if (s.get("template") or "").upper() == "STORY_ADVENTURE" and s.get("format") != "horror":
        issues["show"] += story_rules.all_checks(s, vd)[0]
    cost, judged, error = 0.0, [], None
    if use_claude and not any(issues.values()):
        j = _judge(vd)
        cost, judged, error = j["cost"], j["judged"], j["error"]
        issues["duplicate"] += j["issues"]
        if not error and not j["issues"]:
            v = story_verify.script_check(vd)
            cost += v["cost"]; error = v["error"]
            issues["description"], issues["safety"] = list(v["promise"]), list(v["problems"])
    sim = led.get("similarity")
    if sim is not None:
        scores = [x[1] for x in judged if x[1] is not None]
        sim = dict(sim, judge_max=max(scores) if scores else None, judge_max_allowed=history.JUDGE_REJECT - 1)
    out = dict(ok=not any(issues.values()) and not error, issues=issues, similarity=sim, judged=judged,
               cost=round(cost, 5), error=error)
    json.dump(out, open(os.path.join(vd, "review", "script_gate.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(dict(ok=not issues["duplicate"], issues=issues["duplicate"], judged=judged, similarity=sim),
              open(os.path.join(vd, "review", "ledger.json"), "w"), indent=1, ensure_ascii=False)
    return out


if __name__ == "__main__":
    r = run(sys.argv[1], "--no-claude" not in sys.argv)
    print(json.dumps(r, indent=1, ensure_ascii=False))
    sys.exit(0 if r["ok"] else 1)
