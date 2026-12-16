"""Project log: one timestamped line per thing the factory does.

  logs/project.log              every run, build, preview, review, history check (all channels, append-only)
  logs/runs/<date>_<channel>_videoN.log   full transcript of one make.py run: every message, file written,
                                          command run and its result by the Claude run

    from engine.log import log
    log("build", "start", video="output/...", renderer="2d")

    tail -f logs/project.log           # watch it live
"""
import datetime, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(ROOT, "logs")
PROJECT_LOG = os.path.join(LOG_DIR, "project.log")


def _rel(v):
    if isinstance(v, str) and os.path.isabs(v) and v.startswith(ROOT):
        return os.path.relpath(v, ROOT)
    return v


def _fmt(v):
    v = _rel(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False) if (" " in v or not v) else v
    return json.dumps(v, ensure_ascii=False, default=str)


def log(component, event, **fields):
    """Append `2026-11-25 14:50:01 | build    | start video=... renderer=2d` to logs/project.log."""
    line = (f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} | {component:<8} | {event}"
            + "".join(f" {k}={_fmt(v)}" for k, v in fields.items()))
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(PROJECT_LOG, "a") as f:
            f.write(line + "\n")
    except OSError:
        pass  # logging must never break a build


def run_log_path(video_dir):
    """logs/runs/<date>_<channel>_videoN.log for output/<date>/<channel>/videoN."""
    parts = os.path.relpath(os.path.abspath(video_dir), ROOT).split(os.sep)
    name = "_".join(parts[1:]) if parts and parts[0] == "output" else "_".join(parts)
    os.makedirs(os.path.join(LOG_DIR, "runs"), exist_ok=True)
    return os.path.join(LOG_DIR, "runs", f"{name}.log")


ERRORS_LOG = os.path.join(LOG_DIR, "errors.log")


def error(step, error, next=None, video=None, run=None):
    """One plain line per crash/failure in logs/errors.log (also in project.log):
    `2026-12-02 22:41:05 | run 3 (output/.../video7) | edit roundup | <error> | next: <what happened next>`"""
    if run is None and video:
        try:
            run = json.load(open(os.path.join(video if os.path.isabs(video) else os.path.join(ROOT, video),
                                              "src", "plan.json"))).get("run")
        except (OSError, ValueError):
            run = None
    who = f"run {run if run is not None else '?'}" + (f" ({_rel(video)})" if video else "")
    line = (f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} | {who} | {step} | "
            f"{' '.join(str(error).split())[:400]} | next: {next or '-'}")
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(ERRORS_LOG, "a") as f:
            f.write(line + "\n")
    except OSError:
        pass
    log("error", step, video=video, run=run, error=str(error)[:300], next=next)
