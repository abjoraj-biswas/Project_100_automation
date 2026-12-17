"""Claude usage / rate limits: never a pass, never a content failure.

Every Claude call (make.py's claude -p sessions and engine/haiku.py's checks) passes its answer text through
`hit(text)`. On a limit the caller calls `wait(text, step)`: the video's status.json gets
"state": "waiting_usage_limit" (with the step and the reset time), the process sleeps until the limit resets
(parsed from "resets 2am (Asia/Calcutta)" / "resets 9:30pm", else it re-tries every 15 min) and the caller then
re-runs the SAME step. The frame cache is untouched (make.py only deletes it for finished, ready videos).

`count(kind, seconds)` tallies the Claude calls of the current video (env MAKE_VIDEO_DIR) in
<video>/.work/claude_calls.json; make.py copies the totals into status.json.
"""
import datetime, json, os, re, time

PATTERN = re.compile(r"hit your .{0,30}limit|usage limit|rate[ _-]?limit(ed)?\b|resets \d{1,2}(:\d\d)?\s*[ap]m",
                     re.I)
RETRY_S = 15 * 60          # no reset time in the message: try again every 15 min
MAX_WAIT_S = 7 * 3600      # one wait never sleeps longer than this (then the step simply runs again)


def hit(text):
    return bool(text) and bool(PATTERN.search(str(text)))


def reset_time(text, now=None):
    """'resets 2am (Asia/Calcutta)' / 'resets 9:30pm' -> the next such local time (datetime) or None."""
    m = re.search(r"resets\s+(\d{1,2})(?::(\d\d))?\s*([ap]m)", str(text or ""), re.I)
    if not m:
        return None
    h, mi, ap = int(m.group(1)) % 12, int(m.group(2) or 0), m.group(3).lower()
    h += 12 if ap == "pm" else 0
    now = now or datetime.datetime.now()
    t = now.replace(hour=h, minute=mi, second=0, microsecond=0)
    if t <= now:
        t += datetime.timedelta(days=1)
    return t


def _video_dir():
    d = os.environ.get("MAKE_VIDEO_DIR")
    return d if d and os.path.isdir(d) else None


def _status_update(**fields):
    vd = _video_dir()
    if not vd:
        return
    p = os.path.join(vd, "status.json")
    try:
        st = json.load(open(p)) if os.path.exists(p) else {}
    except ValueError:
        st = {}
    st.update(fields)
    st = {k: v for k, v in st.items() if v is not None}
    try:
        json.dump(st, open(p, "w"), indent=1, ensure_ascii=False)
    except OSError:
        pass


def _calls_path():
    vd = _video_dir()
    if not vd:
        return None
    os.makedirs(os.path.join(vd, ".work"), exist_ok=True)
    return os.path.join(vd, ".work", "claude_calls.json")


def _calls_update(fn):
    p = _calls_path()
    if not p:
        return
    try:
        d = json.load(open(p)) if os.path.exists(p) else {}
    except ValueError:
        d = {}
    fn(d)
    try:
        json.dump(d, open(p, "w"), indent=1)
    except OSError:
        pass


def count(kind, seconds=0.0):
    """One Claude call of `kind` (session phase or check name) that took `seconds`."""
    def f(d):
        d["calls"] = d.get("calls", 0) + 1
        d["seconds"] = round(d.get("seconds", 0.0) + float(seconds or 0.0), 1)
        by = d.setdefault("by_kind", {})
        by[kind] = by.get(kind, 0) + 1
    _calls_update(f)


def totals(video_dir):
    p = os.path.join(video_dir, ".work", "claude_calls.json")
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return {}


def wait(text, step, log=print):
    """Block until the usage limit should have reset; marks the video waiting_usage_limit meanwhile."""
    now = datetime.datetime.now()
    t = reset_time(text, now)
    secs = (t - now).total_seconds() + 120 if t else RETRY_S      # +2 min after the stated reset
    secs = max(60, min(MAX_WAIT_S, secs))
    until = now + datetime.timedelta(seconds=secs)
    _status_update(state="waiting_usage_limit", waiting_step=step, waiting_since=now.isoformat(timespec="seconds"),
                   resume_at=until.isoformat(timespec="seconds"), limit_message=str(text)[-160:])

    def f(d):
        d["limit_waits"] = d.get("limit_waits", 0) + 1
        d["waited_minutes"] = round(d.get("waited_minutes", 0.0) + secs / 60, 1)
    _calls_update(f)
    log(f"[usage-limit] {step}: Claude usage limit hit; waiting_usage_limit until {until:%H:%M} "
        f"({secs / 60:.0f} min), then this step runs again")
    try:
        import sys
        sys.stdout.flush()
    except Exception:
        pass
    time.sleep(secs)
    _status_update(state="building", waiting_step=None, waiting_since=None, resume_at=None, limit_message=None)
