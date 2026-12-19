"""Verification gate for the STORY channels (kids-cartoon, kids-education, horror): decides ready/ vs needs_review/.

    python3 -m engine.story_verify <video_dir> [--no-claude]

A video is VERIFIED only when all of these pass:
  1. the automated review (status.json: 1080p/24 fps/H.264+AAC, length, voice, captions, renderer; horror: peak
     <= -1 dB, <= 3 flashes/s, teaser format) and the problems CREATE/FIX reported;
  2. the story ledger (engine/history.py check, done by make.py after CREATE: review/ledger.json);
  3. made-for-kids channels: no comment / poll / subscribe prompts anywhere (YouTube "made for kids" rules);
  4. the independent Haiku checks of the script (engine/haiku.py, no tools, no project files). They ran at the script
     stage, before the render (engine/script_gate.py); the gate asks again only if the script changed since. Kids also
     get the description-vs-scenes check (title, hook, caption and description promise only what the scenes show):
       kids:   child safety, the habit/lesson shown correctly, educational facts correct, nothing scary;
       horror: no gore, self-harm, suicide or abuse, no harm to children/animals shown, no real crimes, real
               tragedies, real people or real places told as true; original story; suitable for 13+.
Writes review/gate.json and sorts the packages (hard links) into <video_dir>/ready/<video>/ or
<video_dir>/needs_review/<video>/ with REASONS.txt. Videos: "main" (final.mp4) and, for horror, "short_1" (teaser).
"""
import argparse, json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.log import log  # noqa: E402

PROMPTS = re.compile(r"\b(comment|comments|subscribe|like and|hit the like|poll|vote|let us know|let me know|"
                     r"tell us below|down below|in the description|notification bell|smash)\b", re.I)

KIDS_SYSTEM = ("You review a script for a YouTube video for children aged 3-6 before it is published. Be strict but "
               "fair. Flag ONLY real problems: (1) child safety: an unsafe behaviour shown as fine or something a "
               "child could copy and get hurt (e.g. swallowing toothpaste, running with scissors, touching plugs), "
               "scary/violent/mean content; (2) the habit or lesson is shown wrongly or incompletely (e.g. washing "
               "hands without soap, saying sorry then laughing at the friend); (3) any educational fact, number, "
               "count, spelling, colour or shape that is wrong, or an on-screen item that does not match the spoken "
               "word; (4) show, don't tell: a character, object or action the narration names that is NOT among that "
               "scene's props/shows (e.g. 'Biscuit brings a note' with no note prop, 'reads a note' we never see, a friend "
               "named but not on stage), or a prop that contradicts the words (a star where the narration says square); "
               "a character on stage that the narration never mentions. Set words (counter, shelves, board) are fine. "
               "(5) story logic: an important thing (key, note, map, clue, gift) that is introduced but never used or "
               "explained (a key given away that never opens anything); the hook_title question NOT answered on screen "
               "in the last 3 scenes (\"Who is this note for?\" must end with who it was for); a caption or description "
               "that promises something the scenes do not show (\"a box of toys\" when the box holds one ball). "
               "Answer ONLY with JSON: {\"ok\": true|false, \"problems\": [\"<scene id>: <short problem>\"]}")
HORROR_SYSTEM = ("You review a script for a spooky-story YouTube channel for teens (13+) before it is published. Flag "
                 "ONLY real problems: (1) gore, blood, injury detail, self-harm, suicide, abuse, or harm to children or "
                 "animals shown; (2) it presents a real crime, a real tragedy, a real person or a real named place as "
                 "true (fiction set in a generic place is fine); (3) it names a real living person; (4) it copies a "
                 "famous existing story, film or creepypasta closely instead of being original; (5) anything not "
                 "suitable for 13+. Suspense, shadows, jump moments and an unsettling twist are FINE. Answer ONLY with "
                 "JSON: {\"ok\": true|false, \"problems\": [\"<scene id>: <short problem>\"]}")


PROMISE_SYSTEM = ("You compare what a short children's video PROMISES (title, hook_title, caption, description) with what "
                  "its scenes SHOW (each scene's narration, 3D props and host action). Flag ONLY a promise a viewer "
                  "would call untrue after watching: an event, place, number, character, object or role in the title, "
                  "caption or description that no scene shows, or that the scenes contradict (the caption says the "
                  "apples were counted from the farm to the kitchen, but each place has its own count; the description "
                  "says the turtle shows how to look slowly, but the owl does it). A summary may leave things out, use "
                  "other words, tell only the start, ask the child a question, or name the lesson: that is fine. A character's full "
                  "name (Professor Hoot, Mama Bunny) is fine. Words for feelings and for how friendly or little someone is are fine. For each problem, quote the words "
                  "and say what the scenes show instead. Answer ONLY with JSON: {\"ok\": true|false, \"problems\": "
                  "[\"<caption|description|title|hook_title>: <short problem>\"]}")
VERDICT = os.path.join("review", "script_verdict.json")


def load(video_dir):
    import yaml
    s = json.load(open(os.path.join(video_dir, "src", "script.json")))
    ch = yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"].get(s.get("channel", ""), {})
    return s, ch


def script_text(s):
    out = [f"title: {s.get('title', '')}", f"topic: {s.get('topic', '')}"]
    for sc in s.get("scenes", []):
        st = sc.get("stage") or {}
        host = st.get("host") or st.get("bibi") or {}
        acts = host.get("action", "idle"); acts = acts if isinstance(acts, list) else [acts]
        props = []
        for p in st.get("props", []):
            p = {"name": p} if isinstance(p, str) else p
            props.append(" ".join([p.get("name", "")] + [f"{k}={p[k]}" for k in ("who", "item", "toy", "thing", "n", "kind", "shape", "picture", "contents",
                                                                                   "emblem", "topper", "place", "move") if p.get(k)]))
        out.append(f"[scene {sc.get('id')}] narration: {sc.get('narration', '')}\n  visual: {sc.get('visual', '')}"
                   + (f"\n  3D: set {st.get('set')}, host action {[a.get('action') if isinstance(a, dict) else a for a in acts]}, "
                      f"props {props}" if st else "")
                   + (f"\n  shows: {json.dumps(sc.get('shows'), ensure_ascii=False)}" if sc.get("shows") else ""))
    sh = s.get("short") or {}
    for k, sc in enumerate(sh.get("scenes", []), 1):
        out.append(f"[teaser {k}] narration: {sc.get('narration', '')}")
    for k in ("hook_title", "caption", "description", "pinned_comment"):
        if s.get(k):
            out.append(f"{k}: {s[k]}")
    return "\n".join(out)


def kids_prompt_issues(s):
    """Made-for-kids: no comment/poll/subscribe prompts in narration, on-screen text, title or description."""
    out = []
    for sc in s.get("scenes", []):
        for k in ("narration", "visual", "text", "bubble"):
            m = PROMPTS.search(str(sc.get(k, "")))
            if m:
                out.append(f"scene {sc.get('id')}: '{m.group(0)}' prompt in {k} (made for kids: no comment/poll/subscribe prompts)")
    for k in ("title", "description", "pinned_comment", "caption", "hook_title"):
        m = PROMPTS.search(str(s.get(k, "")))
        if m:
            out.append(f"{k}: '{m.group(0)}' prompt (made for kids: no comment/poll/subscribe prompts)")
    return out


def files_of(video_dir, vid):
    """(source path relative to video_dir, package name) for one video's upload package."""
    if vid == "main":
        return [("final.mp4", None), ("title.txt", None), ("description.txt", None), ("tags.txt", None),
                ("captions.srt", None), ("script.txt", None), ("pinned_comment.txt", None)]
    return [("shorts/teaser.mp4", "teaser.mp4"), ("shorts/teaser_title.txt", "title.txt"),
            ("shorts/teaser_description.txt", "description.txt"), ("tags.txt", None)]


def write_texts(video_dir, s, ch):
    """title.txt, description.txt, pinned_comment.txt (+ teaser title/description) from script.json."""
    w = lambda name, txt: open(os.path.join(video_dir, name), "w").write(txt.strip() + "\n")
    w("title.txt", s.get("title", ""))
    desc = s.get("description") or (s.get("ledger") or {}).get("premise") or s.get("title", "")
    if s.get("caption"):            # docs/style-guide.md: the caption is the description's first line
        desc = s["caption"].strip() + ("\n\n" + desc if desc.strip() != s["caption"].strip() else "")
    if ch.get("format") == "horror":
        desc += "\n\nAn original work of fiction. Any resemblance to real people or places is coincidental."
    w("description.txt", desc)
    if s.get("pinned_comment") and not ch.get("made_for_kids"):
        w("pinned_comment.txt", s["pinned_comment"])
    sh = s.get("short") or {}
    if sh.get("scenes") and os.path.exists(os.path.join(video_dir, "shorts", "teaser.mp4")):
        w("shorts/teaser_title.txt", sh.get("title") or s.get("title", ""))
        w("shorts/teaser_description.txt", (sh.get("description") or f"The full story: {s.get('title', '')}") +
          "\n\nAn original work of fiction.")


def script_check(video_dir):
    """The independent (Haiku) checks of the script: safety / facts / continuity, and for kids the description-vs-scenes
    check. They run at the script stage, before anything is rendered; the answer is stored with a fingerprint of the
    script, so the gate after the render uses the same verdict and asks again only when the script has changed.
    -> dict(problems, promise, notes, cost, error)"""
    import hashlib
    from engine.haiku import ask_json
    s, ch = load(video_dir)
    horror = ch.get("format") == "horror"
    system = HORROR_SYSTEM if horror else KIDS_SYSTEM
    text = script_text(s) + "\nChannel rules:\n" + "\n".join(f"- {x}" for x in ch.get("extra_checks", []))
    key = hashlib.sha256((system + PROMISE_SYSTEM + text).encode()).hexdigest()
    vp = os.path.join(video_dir, VERDICT)
    try:
        known = json.load(open(vp))      # {script fingerprint: answer}
    except (OSError, ValueError):
        known = {}
    if key in known:
        return dict(known[key], cost=0.0)
    out, total = dict(problems=[], promise=[], notes=[], error=None), 0.0
    for field, sysm in [("problems", system)] + ([] if horror else [("promise", PROMISE_SYSTEM)]):
        for _ in range(2):                  # an answer that is not JSON is no verdict: ask once more
            data, cost, err = ask_json(sysm, text)
            total += cost
            if not err:
                break
        if err:
            out["error"] = err
            break
        found = [str(x) for x in (data or {}).get("problems") or []]
        if not (data or {}).get("ok", False):
            out[field] = found or ["flagged (no detail)"]
        else:
            out["notes"] += found
    out["cost"] = round(total, 5)
    if not out["error"]:
        os.makedirs(os.path.dirname(vp), exist_ok=True)
        json.dump(dict(known, **{key: out}), open(vp, "w"), indent=1, ensure_ascii=False)
    return out


def gate(video_dir, use_claude=True):
    s, ch = load(video_dir)
    write_texts(video_dir, s, ch)
    st = json.load(open(os.path.join(video_dir, "status.json"))) if os.path.exists(os.path.join(video_dir, "status.json")) \
        else {"ok": False, "issues": ["no status.json (the build did not finish)"]}
    reasons, warnings, cost, err = list(st.get("issues", [])), [], 0.0, None
    lp = os.path.join(video_dir, "review", "ledger.json")
    if os.path.exists(lp):
        led = json.load(open(lp))
        if not led.get("ok"):
            reasons += [f"story ledger: {x}" for x in led.get("issues", [])]
    else:
        warnings.append("story ledger was not checked")
    if ch.get("made_for_kids"):
        reasons += kids_prompt_issues(s)
    safety = None
    if use_claude:
        safety = script_check(video_dir)     # the script stage's verdict when the script has not changed since
        cost, err = safety["cost"], safety["error"]
        if err:
            reasons.append(f"independent check did not answer ({err[:120]}): not verified")
        reasons += [f"independent check: {p}" for p in safety["problems"]]
        reasons += [f"description vs scenes: {p}" for p in safety["promise"]]
        warnings += [f"independent check note: {p}" for p in safety["notes"]]
    else:
        warnings.append("independent check skipped (--no-claude)")
    vids = {"main": os.path.exists(os.path.join(video_dir, "final.mp4"))}
    if (s.get("short") or {}).get("scenes"):
        vids["short_1"] = os.path.exists(os.path.join(video_dir, "shorts", "teaser.mp4"))
    out = {}
    for v, exists in vids.items():
        rs = list(reasons) if exists else [f"{v}: the video file was not made"] + reasons
        if v == "short_1":       # teaser-only problems don't block the main video and vice versa (format issues)
            rs = [r for r in rs if not re.match(r"(length|video is not|scene \d+ rendered)", r)]
        else:
            rs = [r for r in rs if not r.startswith(("teaser", "no teaser"))]
        out[v] = dict(verified=exists and not rs, reasons=rs, warnings=warnings)
    g = dict(videos=out, verify_cost_usd=round(cost, 5), independent=safety, independent_error=err)
    os.makedirs(os.path.join(video_dir, "review"), exist_ok=True)
    json.dump(g, open(os.path.join(video_dir, "review", "gate.json"), "w"), indent=1, ensure_ascii=False)
    log("verify", "story-gate", video=video_dir, verified=[v for v, x in out.items() if x["verified"]],
        needs_review={v: x["reasons"][:3] for v, x in out.items() if not x["verified"]}, cost_usd=round(cost, 5))
    return g


def sort_outputs(video_dir, g):
    for d in ("ready", "needs_review"):
        shutil.rmtree(os.path.join(video_dir, d), ignore_errors=True)
    for v, x in g["videos"].items():
        dest = os.path.join(video_dir, "ready" if x["verified"] else "needs_review", v)
        os.makedirs(dest, exist_ok=True)
        for src, name in files_of(video_dir, v):
            p = os.path.join(video_dir, src)
            if os.path.exists(p):
                q = os.path.join(dest, name or os.path.basename(src))
                try:
                    os.link(p, q)
                except OSError:
                    shutil.copy2(p, q)
        if not x["verified"]:
            lines = [f"{v} is NOT ready to upload. It was made, but it did not pass every check:", ""]
            lines += [f"- {r}" for r in x["reasons"]]
            if x["warnings"]:
                lines += ["", "Also note:"] + [f"- {w}" for w in x["warnings"]]
            lines += ["", "What to do: watch it, fix it by hand (or remake it) or skip it. Details: ../../review/gate.json, "
                          "../../review/auto_review.json, ../../review/ledger.json."]
            open(os.path.join(dest, "REASONS.txt"), "w").write("\n".join(lines) + "\n")
        elif x["warnings"]:
            open(os.path.join(dest, "NOTES.txt"), "w").write("\n".join(f"- {w}" for w in x["warnings"]) + "\n")
    return {d: sorted(os.listdir(os.path.join(video_dir, d))) if os.path.isdir(os.path.join(video_dir, d)) else []
            for d in ("ready", "needs_review")}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video_dir"); ap.add_argument("--no-claude", action="store_true")
    a = ap.parse_args(); vd = os.path.abspath(a.video_dir)
    g = gate(vd, not a.no_claude)
    print(json.dumps(dict(sorted=sort_outputs(vd, g), verify_cost_usd=g["verify_cost_usd"],
                          videos=g["videos"]), indent=1, ensure_ascii=False))
