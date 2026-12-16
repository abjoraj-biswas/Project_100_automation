"""Verification + gate for a news run (after the review, before a video counts as done).

    python3 -m engine.news_verify <video_dir>                  # hard rules + independent check + gate + sort
    python3 -m engine.news_verify <video_dir> --videos roundup # re-verify only these (others keep their verdicts)
    python3 -m engine.news_verify <video_dir> --no-claude      # hard rules + automated checks only

1. Hard rules (no Claude, engine/news_check.py): quiz answers/reveals match the story's facts, every URL in the
   description files comes from stories.json, titles have no facts that aren't in the script, no story older than
   48 h unless it is an "update".
2. Independent check: ONE `claude -p --model haiku` call (max 3 turns, no tools, no MCP servers, no project settings,
   run from an empty temp folder so it never sees CLAUDE.md or the writer's session). It gets only the stories'
   source texts and the final narration + on-screen text of every video, and returns one verdict per claim:
   supported / contradicted / not_in_sources, with a risk flag -> review/verification.json (+ its cost).
3. Gate: a video is VERIFIED only if its automated review checks, the hard rules and the independent check (no
   "contradicted" claim, no high-risk flag) all pass -> review/gate.json.
4. Sort: ready/<video>/ (verified: the mp4 + its titles, description, tags, stickers, pinned comment, community post)
   and needs_review/<video>/ (+ REASONS.txt in plain English). Files are hard links (no extra disk space).
"""
import argparse, datetime, json, os, re, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import news_check as NC  # noqa: E402
from engine.log import log, error as log_error  # noqa: E402

VERIFY_MODEL = os.environ.get("NEWS_VERIFY_MODEL", "haiku")
# review notes that are warnings, not failures (the video itself is fine)
WARNING_NOTE = re.compile(r"built by the FFmpeg BACKUP|frames sheet failed")


def load(video_dir):
    from engine.news_build import load as nb_load
    return nb_load(video_dir)


def videos_files(video_dir, vid):
    """The files that belong to one video (what goes into ready/ or needs_review/)."""
    if vid == "roundup":
        return [("final.mp4", "roundup.mp4"), ("titles.txt", None), ("description.txt", None), ("tags.txt", None),
                ("pinned_comment.txt", None), ("community_post.txt", None), ("captions.srt", "roundup.srt")]
    return [(f"shorts/{vid}.mp4", None), (f"shorts/{vid}_title.txt", None), (f"shorts/{vid}_description.txt", None),
            ("tags.txt", None), (f"shorts/{vid}_stickers.txt", None), (f"shorts/{vid}.srt", None)]


# ---------------------------------------------------------------- hard rules
def hard_rules(video_dir, script, by_id, stories_meta):
    issues = NC.answer_issues(script, by_id)
    urls = {s["url"] for st in by_id.values() for s in st.get("sources", [])}
    sd = os.path.join(video_dir, "shorts")
    descs = ["description.txt"] + ([os.path.join("shorts", x) for x in sorted(os.listdir(sd)) if x.endswith("_description.txt")]
                                   if os.path.isdir(sd) else [])
    for f in descs:
        p = os.path.join(video_dir, f)
        if not os.path.exists(p):
            continue
        owner = "roundup" if f == "description.txt" else os.path.basename(f).replace("_description.txt", "")
        for u in re.findall(r"https?://\S+", open(p).read()):
            if u.rstrip(".,)") not in urls:
                issues.append(f"{owner}: {os.path.basename(f)} links {u[:80]}, which is not a source in stories.json")
    tp = os.path.join(video_dir, "titles.txt")
    if os.path.exists(tp):
        issues += ["roundup: " + i for i in NC.titles_issues([l.strip() for l in open(tp) if l.strip()], script)]
    for i, sh in enumerate(script.get("shorts", []), 1):
        issues += [f"short_{i}: " + x.replace("titles.txt", "Short title") for x in NC.titles_issues([sh.get("title", "")], script)]
    issues += NC.staleness_issues(script, by_id, stories_meta.get("fetched_at") or
                                  datetime.datetime.now(datetime.timezone.utc).isoformat())
    return issues


# ---------------------------------------------------------------- the independent check (a separate Claude call)
SYSTEM = """You are an independent fact checker for short news videos. You did not write them. You get ONLY the
source texts of each story (headlines and summaries from news outlets) and the final narration and on-screen text of
each video. Judge every factual claim strictly against the sources; nothing else counts as evidence. Be concise."""

TASK = """Check every factual claim in the videos below against the SOURCES of the story it is about.

For each claim give: verdict "supported" (the sources say it), "contradicted" (the sources say otherwise) or
"not_in_sources" (the sources don't say it). Look especially for: changed numbers or units (million vs billion, %),
changed direction (rose vs fell, won vs lost), wrong dates, places or names, opinions stated as facts, one-sided
wording on contested topics, polls or hot takes about politics or religion, anything possibly defamatory about a
named person or company, a quiz answer or reveal that is wrong, and stories the sources show as corrected, cancelled
or outdated. Quiz decoy options (the wrong choices) are not claims. Questions, calls to comment and "follow us" lines
are not claims.

Set "risk": "high" for contradicted claims, wrong quiz answers, defamation risk, politics/religion polls or hot
takes, and opinions presented as facts on contested topics; "low" otherwise.

Reply with ONLY this JSON (no prose, no code fence):
{"claims": [{"video": "roundup|short_N", "claim": "<short quote or paraphrase>",
             "verdict": "supported|contradicted|not_in_sources", "reason": "<one short sentence>",
             "source": "<outlet or story key, or empty>", "flag": "<none|number|direction|date_place|opinion|one_sided|politics_religion|defamation|wrong_answer|outdated>",
             "risk": "low|high"}]}

SOURCES
{sources}

VIDEOS
{videos}"""


def _sources_text(script, by_id):
    out = []
    for s in script.get("stories", []):
        st = by_id.get(s.get("id"), {})
        out.append(f"[story {s['key']}] {st.get('headline', '')}")
        if st.get("summary"):
            out.append(f"  summary: {st['summary']}")
        for x in st.get("sources", []):
            out.append(f"  - {x.get('outlet')}: {x.get('title', '')}. {x.get('summary', '')}".rstrip())
        if st.get("update"):
            out.append(f"  (an UPDATE of an earlier story: {st.get('previous', '')}; new: {', '.join(st.get('new_info', []))})")
    return "\n".join(out)


def _video_text(vid, beats):
    out = [f"== {vid} =="]
    for k, b in enumerate(beats, 1):
        bits = [f"beat {k} [{b.get('type')}{' story ' + b['story'] if b.get('story') else ''}]"]
        for f in ("headline", "kicker", "text", "question", "statement", "label"):
            if b.get(f):
                bits.append(f"{f}: {b[f]}")
        if b.get("options"):
            a = b.get("answer")
            bits.append("options: " + " | ".join(o + (" (ANSWER)" if i == a else "") for i, o in enumerate(b["options"])))
        if b.get("type") == "truefalse":
            bits.append(f"answer: {b.get('answer')}")
        if b.get("type") == "number":
            bits.append(f"answer: {b.get('prefix', '')}{b.get('value')}{b.get('suffix', '')}")
        v = b.get("visual") or {}
        if v:
            bits.append("visual: " + json.dumps({k2: v2 for k2, v2 in v.items() if k2 != "kind"}, ensure_ascii=False))
        bits.append(f"narration: {b.get('narration', '')}")
        if b.get("reveal"):
            bits.append(f"reveal: {b['reveal']}")
        out.append("; ".join(bits))
    return "\n".join(out)


def _parse(text):
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    i, j = t.find("{"), t.rfind("}")
    return json.loads(t[i:j + 1])


def independent_check(video_dir, script, by_id, videos):
    """One haiku call for `videos`. -> dict(claims, cost_usd, seconds, model, error)"""
    vids = {v: beats for v, beats in NC._videos(script) if beats and v in videos}
    prompt = TASK.replace("{sources}", _sources_text(script, by_id)).replace(
        "{videos}", "\n\n".join(_video_text(v, b) for v, b in vids.items()))
    cmd = ["claude", "-p", prompt, "--model", VERIFY_MODEL, "--max-turns", "3", "--tools", "",
           "--strict-mcp-config", "--mcp-config", '{"mcpServers": {}}', "--setting-sources", "",
           "--system-prompt", SYSTEM, "--output-format", "json", "--no-session-persistence"]
    env = dict(os.environ, CLAUDE_CODE_DISABLE_AUTO_MEMORY="1")
    t0 = time.time()
    with tempfile.TemporaryDirectory() as empty:     # no CLAUDE.md, no project: an independent reader
        try:
            r = subprocess.run(cmd, cwd=empty, env=env, capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired) as e:
            return dict(claims=[], cost_usd=0.0, seconds=round(time.time() - t0, 1), model=VERIFY_MODEL,
                        error=f"claude did not run: {e}")
    cost, err, claims = 0.0, None, []
    try:
        res = json.loads(r.stdout)
        cost = float(res.get("total_cost_usd") or 0.0)
        claims = _parse(res.get("result") or "")["claims"]
        claims = [c for c in claims if isinstance(c, dict) and c.get("video") in vids]
    except (ValueError, KeyError, TypeError) as e:
        err = f"unreadable answer ({type(e).__name__}): {(r.stdout or r.stderr)[-300:]}"
    return dict(claims=claims, cost_usd=round(cost, 5), seconds=round(time.time() - t0, 1), model=VERIFY_MODEL,
                error=err, prompt_chars=len(prompt))


# ---------------------------------------------------------------- gate
def plain(reason):
    """A review/check message in plain English for REASONS.txt."""
    r = re.sub(r"^(roundup|short_\d+):?\s*", "", reason)
    r = r.replace("beat ", "part ").replace("not_in_sources", "not in the sources")
    return r[0].upper() + r[1:] if r else r


def gate(video_dir, use_claude=True, videos=None):
    script, ch, by_id = load(video_dir)
    meta = json.load(open(os.path.join(video_dir, "src", "stories.json"))) \
        if os.path.exists(os.path.join(video_dir, "src", "stories.json")) else {}
    rv = os.path.join(video_dir, "review"); os.makedirs(rv, exist_ok=True)
    auto = json.load(open(os.path.join(rv, "auto_review.json"))) if os.path.exists(os.path.join(rv, "auto_review.json")) \
        else {"issues": [], "notes": [], "facts": {}}
    built = [v for v in NC.video_ids(script) if v in auto.get("facts", {})]
    videos = [v for v in (videos or built) if v in built]
    hard = hard_rules(video_dir, script, by_id, meta)
    # independent check: new verdicts for `videos`, earlier verdicts kept for the others
    vp = os.path.join(rv, "verification.json")
    ver = json.load(open(vp)) if os.path.exists(vp) else {"claims": [], "passes": []}
    if use_claude and videos:
        chk = independent_check(video_dir, script, by_id, videos)
        ver["claims"] = [c for c in ver["claims"] if c.get("video") not in videos] + chk["claims"]
        ver["passes"].append({k: chk[k] for k in ("model", "cost_usd", "seconds", "error")} |
                             {"videos": videos, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "claims": len(chk["claims"])})
        if chk["error"]:
            log_error("verify", chk["error"], "the videos it covers stay unverified (needs_review)", video=video_dir)
        log("verify", "independent", video=video_dir, model=chk["model"], videos=videos, claims=len(chk["claims"]),
            cost_usd=chk["cost_usd"], error=chk["error"])
        ver["cost_usd"] = round(sum(p.get("cost_usd", 0) for p in ver["passes"]), 5)
        json.dump(ver, open(vp, "w"), indent=1, ensure_ascii=False)
    last_err = {v: p.get("error") for p in ver.get("passes", []) for v in p.get("videos", [])}
    out = {}
    for v in built:
        reasons, fixable, warnings = [], [], []
        def add(msg, fix=True):
            reasons.append(msg)
            if fix:
                fixable.append(msg)
        for i in auto.get("issues", []) + hard:
            owners = NC.issue_videos(i, script)
            if not owners or v in owners:
                add(i if i.startswith(v) else f"{v}: {i}" if owners else i)
        for n in auto.get("notes", []):
            if n.startswith(v + ":") or not re.match(r"(roundup|short_\d+):", n):
                (warnings.append(n) if WARNING_NOTE.search(n) else add(n, fix=False))
        for c in ver.get("claims", []):
            if c.get("video") == v and (c.get("verdict") == "contradicted" or c.get("risk") == "high"):
                add(f"{v}: independent check: \"{c.get('claim', '')[:90]}\" is {c.get('verdict', '').replace('_', ' ')}"
                    f"{' (' + c['flag'] + ')' if c.get('flag') not in (None, '', 'none') else ''}: {c.get('reason', '')}")
        if use_claude and v not in last_err:
            add(f"{v}: not checked by the independent fact check", fix=False)
        elif last_err.get(v):
            add(f"{v}: the independent fact check failed ({last_err[v][:120]})", fix=False)
        out[v] = dict(verified=not reasons, reasons=reasons, fixable=fixable, warnings=warnings,
                      editor=(auto.get("facts", {}).get(v) or {}).get("renderer"))
    g = dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), videos=out, verify_cost_usd=ver.get("cost_usd", 0.0),
             hard_rules=hard)
    json.dump(g, open(os.path.join(rv, "gate.json"), "w"), indent=1, ensure_ascii=False)
    log("verify", "gate", video=video_dir, verified=[v for v, x in out.items() if x["verified"]],
        needs_review=[v for v, x in out.items() if not x["verified"]])
    return g


def sort_outputs(video_dir, g):
    """ready/<video>/ and needs_review/<video>/ (hard links; rebuilt from scratch every time)."""
    for d in ("ready", "needs_review"):
        shutil.rmtree(os.path.join(video_dir, d), ignore_errors=True)
    for v, x in g["videos"].items():
        dest = os.path.join(video_dir, "ready" if x["verified"] else "needs_review", v)
        os.makedirs(dest, exist_ok=True)
        for src, name in videos_files(video_dir, v):
            p = os.path.join(video_dir, src)
            if not os.path.exists(p):
                continue
            q = os.path.join(dest, name or os.path.basename(src))
            try:
                os.link(p, q)
            except OSError:
                shutil.copy2(p, q)
        if not x["verified"]:
            lines = [f"{v} is NOT ready to upload. It was made, but it did not pass every check:", ""]
            lines += [f"- {plain(r)}" for r in x["reasons"]]
            if x["warnings"]:
                lines += ["", "Also note:"] + [f"- {plain(w)}" for w in x["warnings"]]
            lines += ["", "What to do: read the reasons, check the claim against the sources in description.txt (or "
                          "../../src/stories.json), fix it by hand or skip this video. Details: ../../review/gate.json, "
                          "../../review/verification.json."]
            open(os.path.join(dest, "REASONS.txt"), "w").write("\n".join(lines) + "\n")
        elif x["warnings"]:
            open(os.path.join(dest, "NOTES.txt"), "w").write("\n".join(f"- {plain(w)}" for w in x["warnings"]) + "\n")
    return {d: sorted(os.listdir(os.path.join(video_dir, d))) if os.path.isdir(os.path.join(video_dir, d)) else []
            for d in ("ready", "needs_review")}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video_dir"); ap.add_argument("--videos"); ap.add_argument("--no-claude", action="store_true")
    a = ap.parse_args(); vd = os.path.abspath(a.video_dir)
    g = gate(vd, not a.no_claude, a.videos.split(",") if a.videos else None)
    sorted_ = sort_outputs(vd, g)
    print(json.dumps(dict(verified=[v for v, x in g["videos"].items() if x["verified"]],
                          needs_review={v: x["reasons"] for v, x in g["videos"].items() if not x["verified"]},
                          warnings={v: x["warnings"] for v, x in g["videos"].items() if x["warnings"]},
                          sorted=sorted_, verify_cost_usd=g["verify_cost_usd"]), indent=1, ensure_ascii=False))
