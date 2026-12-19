"""Verification gate for the STORY channels (kids-cartoon, kids-education, horror): decides ready/ vs needs_review/.

    python3 -m engine.story_verify <video_dir> [--no-claude]

A video is VERIFIED only when all of these pass:
  1. the automated review (status.json: 1080p/24 fps/H.264+AAC, length, voice, captions, renderer; horror: peak
     <= -1 dB, <= 3 flashes/s, teaser format) and the problems CREATE/FIX reported;
  2. the story ledger (engine/history.py check, done by make.py after CREATE: review/ledger.json);
  3. made-for-kids channels: no comment / poll / subscribe prompts anywhere (YouTube "made for kids" rules);
  4. ONE independent Haiku check of the script (engine/haiku.py, no tools, no project files):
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
    """The same independent (Haiku) script check the gate runs, used right after CREATE so its findings can still be
    fixed before anything is rendered. -> (problems list, cost, error or None)."""
    from engine.haiku import ask_json
    s, ch = load(video_dir)
    system = HORROR_SYSTEM if ch.get("format") == "horror" else KIDS_SYSTEM
    extra = "\nChannel rules:\n" + "\n".join(f"- {x}" for x in ch.get("extra_checks", []))
    safety, cost, err = ask_json(system, script_text(s) + extra)
    if err:
        return [], cost, err
    probs = (safety or {}).get("problems") or []
    if safety and not safety.get("ok", False):
        return probs or ["flagged (no detail)"], cost, None
    return [], cost, None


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
        from engine.haiku import ask_json
        system = HORROR_SYSTEM if ch.get("format") == "horror" else KIDS_SYSTEM
        extra = "\nChannel rules:\n" + "\n".join(f"- {x}" for x in ch.get("extra_checks", []))
        safety, cost, err = ask_json(system, script_text(s) + extra)
        if err:
            reasons.append(f"independent check did not answer ({err[:120]}): not verified")
        elif safety and not safety.get("ok", False):
            reasons += [f"independent check: {p}" for p in (safety.get("problems") or ["flagged (no detail)"])]
        elif safety and safety.get("problems"):
            warnings += [f"independent check note: {p}" for p in safety["problems"]]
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
