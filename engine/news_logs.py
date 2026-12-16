"""Readable logs for the news runs (written by make.py at the end of every run).

  logs/videos.csv          one row per video (append-only; header written if missing)
  logs/daily/<date>.md     the day's report, rewritten after every run: totals, videos table, stories, failures,
                           backups, warnings (few fresh stories, Premiere fell back, disk < 20 GB free)
  logs/errors.log          one line per crash/failure (engine.log.error)
  logs/news_runs.jsonl     one JSON line per run (make.py)
"""
import csv, datetime, glob, json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.environ.get("NEWS_LOGS_DIR") or os.path.join(ROOT, "logs")   # override for tests
CSV_PATH = os.path.join(LOGS, "videos.csv")
FIELDS = ["date", "time", "run", "video", "title", "stories", "categories", "outlets", "editor", "length", "verified",
          "main_reason", "rebuilt_rounds", "run_cost", "file", "channel", "kind"]   # channel/kind: added for 5 channels
DISK_WARN_GB = 20


def video_rows(video_dir, run, run_cost):
    """One videos.csv row per video of this run folder (from script.json, render_report, gate.json)."""
    vd = video_dir if os.path.isabs(video_dir) else os.path.join(ROOT, video_dir)
    script = json.load(open(os.path.join(vd, "src", "script.json")))
    stories = {s["key"]: s for s in script.get("stories", [])}
    rep = json.load(open(os.path.join(vd, ".work", "render_report.json"))) \
        if os.path.exists(os.path.join(vd, ".work", "render_report.json")) else {}
    gate = json.load(open(os.path.join(vd, "review", "gate.json")))["videos"] \
        if os.path.exists(os.path.join(vd, "review", "gate.json")) else {}
    now = datetime.datetime.now()
    rows = []
    vids = [("roundup", script.get("title", ""), [s["key"] for s in script.get("stories", [])])] \
        if script.get("roundup", {}).get("beats") else []
    vids += [(f"short_{i}", sh.get("title", ""), [sh.get("story")]) for i, sh in enumerate(script.get("shorts", []), 1)]
    for vid, title, keys in vids:
        r = rep.get(vid) or {}
        if not r.get("output") or not os.path.exists(os.path.join(vd, r["output"])):
            continue
        g = gate.get(vid) or {}
        ss = [stories[k] for k in keys if k in stories]
        outlets = list(dict.fromkeys(src["outlet"] for s in ss for src in s.get("sources", [])))
        verified = bool(g.get("verified"))
        folder = "ready" if verified else "needs_review"
        fname = "roundup.mp4" if vid == "roundup" else f"{vid}.mp4"
        path = os.path.join(vd, folder, vid, fname)
        rows.append(dict(
            channel=script.get("channel", "news-daily"), kind=script.get("kind") or "news",
            date=script.get("date"), time=now.strftime("%H:%M:%S"), run=run, video=vid, title=title,
            stories=" | ".join(s.get("label", s["key"]) for s in ss),
            categories=";".join(s.get("category", "") for s in ss), outlets=";".join(outlets),   # aligned with stories
            editor="premiere" if r.get("renderer") == "premiere" else "ffmpeg backup",
            length=round(r.get("duration", 0), 1), verified="yes" if verified else "no",
            main_reason="" if verified else (g.get("reasons") or ["not verified"])[0][:200],
            rebuilt_rounds=max(0, len(r.get("rounds", [1])) - 1), run_cost=round(run_cost, 4),
            file=os.path.relpath(path if os.path.exists(path) else os.path.join(vd, r["output"]), ROOT)))
    return rows


def story_rows(video_dir, run, run_cost):
    """videos.csv rows of a story video (kids / horror): main + teaser Short, from script.json, render_report, gate."""
    vd = video_dir if os.path.isabs(video_dir) else os.path.join(ROOT, video_dir)
    script = json.load(open(os.path.join(vd, "src", "script.json")))
    rep = json.load(open(os.path.join(vd, ".work", "render_report.json"))) \
        if os.path.exists(os.path.join(vd, ".work", "render_report.json")) else {}
    gate = json.load(open(os.path.join(vd, "review", "gate.json")))["videos"] \
        if os.path.exists(os.path.join(vd, "review", "gate.json")) else {}
    how = list((rep.get("scenes") or {}).values())
    editor = ("blender" if how and all(h == "blender" for h in how) else
              "blender + 2d backup" if any(h == "blender" for h in how) else
              "2d backup" if rep.get("renderer") == "blender" else "2d")
    now = datetime.datetime.now()
    rows = []
    for vid, path, title in (("main", "final.mp4", script.get("title", "")),
                             ("short_1", os.path.join("shorts", "teaser.mp4"), (script.get("short") or {}).get("title", ""))):
        if not os.path.exists(os.path.join(vd, path)):
            continue
        g = gate.get(vid) or {}
        verified = bool(g.get("verified"))
        dur = 0.0
        try:
            import subprocess
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                        os.path.join(vd, path)], capture_output=True, text=True).stdout.strip() or 0)
        except (OSError, ValueError):
            pass
        pkg = os.path.join(vd, "ready" if verified else "needs_review", vid, os.path.basename(path))
        rows.append(dict(channel=script.get("channel", ""), kind="teaser" if vid != "main" else "story",
                         date=script.get("date"), time=now.strftime("%H:%M:%S"), run=run, video=vid, title=title or script.get("title", ""),
                         stories=script.get("topic", ""), categories=script.get("sub_genre", ""), outlets="",
                         editor=editor, length=round(dur, 1), verified="yes" if verified else "no",
                         main_reason="" if verified else (g.get("reasons") or ["not verified"])[0][:200],
                         rebuilt_rounds=0, run_cost=round(run_cost, 4),
                         file=os.path.relpath(pkg if os.path.exists(pkg) else os.path.join(vd, path), ROOT)))
    return rows


def append_videos_csv(rows):
    os.makedirs(LOGS, exist_ok=True)
    new = not os.path.exists(CSV_PATH) or os.path.getsize(CSV_PATH) == 0
    with open(CSV_PATH, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


def _ch(r):
    """Channel of a log row (rows from before the five channels are news-daily)."""
    if r.get("channel"):
        return r["channel"]
    m = re.search(r"output/[^/]+/([^/]+)/", str(r.get("video") or r.get("file") or r.get("exec_dir") or ""))
    return m.group(1) if m and not m.group(1).startswith("exec_") else "news-daily"


def day_rows(date, channel=None):
    if not os.path.exists(CSV_PATH):
        return []
    with open(CSV_PATH, newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("date") == date]
    last = {}
    for r in rows:          # the latest row per (channel, run, video) counts
        r["channel"] = _ch(r)
        last[(r["channel"], r["run"], r["video"], r.get("file"))] = r
    return [r for r in last.values() if channel in (None, r["channel"])]


def day_runs(date, channel=None):
    p = os.path.join(LOGS, "news_runs.jsonl")
    if not os.path.exists(p):
        return []
    rows = [r for r in (json.loads(l) for l in open(p) if l.strip()) if r.get("date") == date]
    return [dict(r, channel=_ch(r)) for r in rows if channel in (None, _ch(r))]


def day_errors(date):
    p = os.path.join(LOGS, "errors.log")
    return [l.rstrip() for l in open(p) if l.startswith(date)] if os.path.exists(p) else []


def disk_free_gb():
    return shutil.disk_usage(ROOT).free / 1e9


def day_execs(date, channel=None):
    p = os.path.join(LOGS, "news_execs.jsonl")
    if not os.path.exists(p):
        return []
    rows = [r for r in (json.loads(l) for l in open(p) if l.strip()) if r.get("date") == date]
    return [dict(r, channel=_ch(r)) for r in rows if channel in (None, _ch(r))]


def write_daily_report(date, channel=None, target=None):
    """logs/daily/<date>.md (rewritten after every run): totals per channel, then executions, videos, failures and
    warnings of every channel that ran that day."""
    rows, runs, errs, execs = day_rows(date), day_runs(date), day_errors(date), day_execs(date)
    made = len(rows)
    ver = sum(r["verified"] == "yes" for r in rows)
    cost = sum(r.get("cost_usd", 0) for r in runs)
    mins = sum(r.get("minutes", 0) or 0 for r in runs)
    free = disk_free_gb()
    money = lambda c: f"${c:.2f}" if c >= 0.1 else f"${c:.4f}"
    L = [f"# Daily report: {date}", "",
         f"Updated {datetime.datetime.now():%Y-%m-%d %H:%M}.", "",
         "| channel | videos made | verified (ready/) | needs review | runs | Claude cost | minutes |",
         "|---|---|---|---|---|---|---|"]
    chans = list(dict.fromkeys([r["channel"] for r in rows] + [r["channel"] for r in runs]))
    for ch in chans:
        rr, ru = [r for r in rows if r["channel"] == ch], [r for r in runs if r["channel"] == ch]
        L.append(f"| {ch} | {len(rr)} | {sum(r['verified'] == 'yes' for r in rr)} | "
                 f"{sum(r['verified'] != 'yes' for r in rr)} | {len(ru)} | {money(sum(r.get('cost_usd', 0) for r in ru))} | "
                 f"{sum(r.get('minutes', 0) or 0 for r in ru):.0f} |")
    L += [f"| **all** | {made} | {ver} | {made - ver} | {len(runs)} | {money(cost)} | {mins:.0f} |", ""]
    if execs:
        L += ["## Executions", "", "| time | channel | requested | made | verified | needs review | runs | cost | minutes | folder | stop |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        L += [f"| {e['time']} | {e['channel']} | {e['requested']} | {e['videos_made']} | {e['verified']} | {e['needs_review']} | "
              f"{e['batches']} | ${e['cost_usd']:.2f} | {e['minutes']} | `{e['exec_dir']}` | {e['stop']} |" for e in execs]
        L += [""]
    L += [
         "## Videos", "",
         "| time | channel | run | video | title | editor | length | verified | reason | file |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["time"], r["run"], r["video"])):
        L.append(f"| {r['time']} | {r['channel']} | {r['run']} | {r['video']} | {r['title'][:60]} | {r['editor']} | {r['length']} s | "
                 f"{r['verified']} | {r['main_reason'][:80].replace('|', '/')} | `{r['file']}` |")
    stories = {}
    for r in rows:
        ss, cs = r["stories"].split(" | "), r["categories"].split(";")
        for k, s in enumerate(ss):
            if s:
                stories.setdefault(s, set()).add(cs[k] if len(cs) == len(ss) else "")
    L += ["", "## Stories covered", ""] + [f"- {s} ({', '.join(sorted(c for c in cats if c))})" for s, cats in stories.items()]
    fails = [r for r in runs if not r.get("ok")]
    backups = [r for r in rows if r["editor"] in ("ffmpeg backup",)]
    fallbacks_2d = [r for r in rows if r["editor"] in ("blender + 2d backup", "2d backup")]
    L += ["", "## Failures and backups", ""]
    L += [f"- run {r['run']}: {r.get('error') or 'finished with videos to review'} ({r.get('video')})" for r in fails] or ["- none"]
    L += [f"- {r['channel']} {r['video']} of run {r['run']} was built by the FFmpeg backup (Premiere failed)" for r in backups]
    L += [f"- {r['channel']} {r['file']}: some scenes used the 2D backup (Blender failed)" for r in fallbacks_2d]
    if errs:
        L += ["", "Errors log (logs/errors.log):", ""] + [f"    {e}" for e in errs[-15:]]
    warn = []
    for r in runs:
        if r.get("widened"):
            warn.append(f"run {r['run']}: few fresh stories, pool widened ({'; '.join(r['widened'])})")
        if r.get("planned_videos") is not None and r.get("candidates", 99) < 4:
            warn.append(f"run {r['run']}: only {r.get('candidates')} fresh candidates")
    if backups:
        warn.append(f"Premiere fell back to FFmpeg for {len(backups)} video(s)")
    if free < DISK_WARN_GB:
        warn.append(f"disk: only {free:.1f} GB free (< {DISK_WARN_GB} GB)")
    L += ["", "## Warnings", ""] + ([f"- {w}" for w in warn] or ["- none"])
    L += ["", f"Disk free: {free:.1f} GB."]
    d = os.path.join(LOGS, "daily"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f"{date}.md")
    open(p, "w").write("\n".join(L) + "\n")
    return os.path.relpath(p, ROOT)
