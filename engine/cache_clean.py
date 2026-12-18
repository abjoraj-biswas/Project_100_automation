"""Frame-cache cleanup: <video>/.work/blender (3-5 GB of rendered PNG frames per video).

Rules (make.py runs `after_video` at the end of every story video; `python3 make.py --clean-cache` applies the same
rules to the videos already in output/, after a yes):
  - a READY video: deleted once final.mp4 exists, ffprobe reads it (length = status.json length +-1 s; 1080x1920 for a
    Short) and status.json says ok, and the package sits in <video>/ready/;
  - a NEEDS_REVIEW video keeps its cache (a fix + rebuild reuses the frames) for 3 days, then it is deleted; and when
    all caches together pass 20 GB, the oldest needs_review caches are deleted first until they fit;
  - never for a video that is waiting_usage_limit, aborted, failed (no final.mp4), still being built (cache written in
    the last 15 min or the queue lock names it) or run with --keep-cache;
  - only ever the video's own .work/blender: resolved path checked to lie inside output/, no symlink followed (a
    symlink inside the cache is removed as a link, its target is never touched);
  - before deleting, a mid-video frame is saved as <video>/preview.jpg; status.json gets "cache_cleanup".
"""
import datetime, json, os, subprocess, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT = os.path.realpath(os.path.join(ROOT, "output"))
NEEDS_REVIEW_DAYS = 3
CAP_BYTES = 20e9      # all frame caches together: above this, the oldest needs_review caches go first
BUSY_S = 15 * 60


def _status(vd):
    try:
        return json.load(open(os.path.join(vd, "status.json")))
    except (OSError, ValueError):
        return None


def _size(path):
    tot = 0
    for d, dirs, files in os.walk(path, followlinks=False):
        for f in files:
            p = os.path.join(d, f)
            try:
                tot += os.lstat(p).st_size
            except OSError:
                pass
    return tot


def cache_dir(vd):
    return os.path.join(vd, ".work", "blender")


def _safe_target(vd):
    """The resolved .work/blender of this video, or None if it is not a plain folder inside output/."""
    vd_real = os.path.realpath(vd)
    work, target = os.path.join(vd, ".work"), cache_dir(vd)
    if os.path.islink(vd) or os.path.islink(work) or os.path.islink(target) or not os.path.isdir(target):
        return None
    real = os.path.realpath(target)
    if real != os.path.join(vd_real, ".work", "blender"):
        return None
    if not real.startswith(OUTPUT + os.sep) or os.path.commonpath([real, OUTPUT]) != OUTPUT:
        return None
    if os.path.basename(real) != "blender" or os.path.basename(os.path.dirname(real)) != ".work":
        return None
    return real


def probe(mp4):
    """-> (duration s, width, height) or None."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:format=duration", "-of", "json", mp4],
                           capture_output=True, text=True, timeout=60)
        d = json.loads(r.stdout)
        s = d["streams"][0]
        return float(d["format"]["duration"]), int(s["width"]), int(s["height"])
    except Exception:
        return None


def _busy(vd, target):
    newest = 0.0
    for d, dirs, files in os.walk(target, followlinks=False):
        for f in files[:50]:
            try:
                newest = max(newest, os.lstat(os.path.join(d, f)).st_mtime)
            except OSError:
                pass
        if time.time() - newest < BUSY_S:
            return True
    # the queue lock (logs/make.lock) is held by a running make.py that names this video
    import fcntl
    lock = os.path.join(ROOT, "logs", "make.lock")
    try:
        line = open(lock).read()
    except OSError:
        line = ""
    rel = os.path.relpath(os.path.realpath(vd), os.path.realpath(ROOT))
    if f"video={rel}" in line.split() or f"video={rel}\n" in line:
        fd = os.open(lock, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)      # gets it only when no make.py holds the lock
            fcntl.flock(fd, fcntl.LOCK_UN)
        except BlockingIOError:
            return True
        finally:
            os.close(fd)
    return False


def check(vd, now=None, auto_only=False, own=False):
    """-> (eligible, reason, bytes) for one video folder."""
    now = now or time.time()
    target = _safe_target(vd)
    if not target:
        return False, "no frame cache (or not a plain folder inside output/)", 0
    size = _size(target)
    st = _status(vd)
    if st is None:
        return False, "no status.json (failed or still building)", size
    if st.get("state") == "waiting_usage_limit":
        return False, "waiting_usage_limit: kept for the resume", size
    if st.get("aborted_test") or st.get("error"):
        return False, "failed / aborted run: kept", size
    if st.get("keep_cache"):
        return False, "made with --keep-cache", size
    if not own and _busy(vd, target):     # own: make.py checking the video it has just finished
        return False, "still being built (cache written in the last 15 min or queue lock held)", size
    mp4 = os.path.join(vd, "final.mp4")
    if not os.path.exists(mp4):
        return False, "no final.mp4", size
    pr = probe(mp4)
    if not pr:
        return False, "ffprobe cannot read final.mp4", size
    dur, w, h = pr
    want = st.get("length_s")
    if want and abs(float(want) - dur) > 1.0:
        return False, f"final.mp4 is {dur:.1f} s, status says {want} s", size
    short = dur <= 61 or (st.get("format") or "").upper() == "STORY_ADVENTURE"
    if short and (w, h) != (1080, 1920):
        return False, f"final.mp4 is {w}x{h}, a Short must be 1080x1920", size
    ready = os.path.isdir(os.path.join(vd, "ready")) and os.listdir(os.path.join(vd, "ready"))
    if st.get("ok") and ready:
        return True, "ready", size
    needs = os.path.isdir(os.path.join(vd, "needs_review")) and os.listdir(os.path.join(vd, "needs_review"))
    if needs or not st.get("ok"):
        if auto_only and st.get("cache_policy") != "auto":
            return False, "needs_review, made before the automatic cleanup: only --clean-cache touches it", size
        age = (now - os.path.getmtime(os.path.join(vd, "status.json"))) / 86400
        if age >= NEEDS_REVIEW_DAYS:
            return True, f"needs_review, {age:.0f} days old", size
        return False, f"needs_review, {age:.1f} days old (kept {NEEDS_REVIEW_DAYS} days for a fast rebuild)", size
    return False, "not in ready/", size


def _preview(vd, dur):
    out = os.path.join(vd, "preview.jpg")
    if os.path.exists(out):
        return
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0.0, dur / 2):.2f}", "-i", os.path.join(vd, "final.mp4"),
                    "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "4", out], capture_output=True, timeout=120)


def clean(vd, reason=""):
    """Delete this video's .work/blender (after check()). -> bytes freed."""
    target = _safe_target(vd)
    if not target:
        return 0
    pr = probe(os.path.join(vd, "final.mp4"))
    if pr:
        _preview(vd, pr[0])
    freed = 0
    for d, dirs, files in os.walk(target, topdown=False, followlinks=False):
        if not os.path.realpath(d).startswith(target):
            continue
        for f in files:
            p = os.path.join(d, f)
            try:
                freed += os.lstat(p).st_size
                os.unlink(p)                     # a symlink is removed as a link: its target is never touched
            except OSError:
                pass
        for x in dirs:
            p = os.path.join(d, x)
            try:
                os.unlink(p) if os.path.islink(p) else os.rmdir(p)
            except OSError:
                pass
    try:
        os.rmdir(target)
    except OSError:
        pass
    p = os.path.join(vd, "status.json")
    try:
        st = json.load(open(p))
        st["cache_cleanup"] = dict(freed_bytes=freed, freed_gb=round(freed / 1e9, 2), reason=reason,
                                   at=datetime.datetime.now().isoformat(timespec="seconds"))
        json.dump(st, open(p, "w"), indent=1, ensure_ascii=False)
    except (OSError, ValueError):
        pass
    return freed


def after_video(vd):
    """make.py, end of one video: clean it if it is finished and ready. -> (bytes freed, reason)"""
    ok, why, _ = check(vd, own=True)
    return (clean(vd, why), why) if ok else (0, why)


def candidates(auto_only=False):
    """Every video folder under output/ with a frame cache: [(folder, eligible, reason, bytes)]."""
    out = []
    for date in sorted(os.listdir(OUTPUT)):
        dp = os.path.join(OUTPUT, date)
        if not os.path.isdir(dp) or date.startswith("exec_") or date == "history":
            continue
        for ch in sorted(os.listdir(dp)):
            cp = os.path.join(dp, ch)
            if not os.path.isdir(cp) or ch.startswith("exec_"):
                continue
            for v in sorted(os.listdir(cp)):
                vd = os.path.join(cp, v)
                if os.path.isdir(cache_dir(vd)):
                    ok, why, size = check(vd, auto_only=auto_only)
                    out.append((vd, ok, why, size))
    return out


def total_bytes():
    """All frame caches under output/ together."""
    tot = 0
    for date in os.listdir(OUTPUT):
        for vd in _video_dirs(os.path.join(OUTPUT, date)):
            if os.path.isdir(cache_dir(vd)) and not os.path.islink(cache_dir(vd)):
                tot += _size(cache_dir(vd))
    return tot


def _video_dirs(dp):
    if not os.path.isdir(dp) or os.path.basename(dp).startswith("exec_") or os.path.basename(dp) == "history":
        return []
    out = []
    for ch in sorted(os.listdir(dp)):
        cp = os.path.join(dp, ch)
        if os.path.isdir(cp) and not ch.startswith("exec_"):
            out += [os.path.join(cp, v) for v in sorted(os.listdir(cp)) if os.path.isdir(os.path.join(cp, v))]
    return out


def sweep_auto():
    """End of a run: (1) needs_review caches of videos made with the automatic cleanup, once 3 days old; (2) while all
    caches together are over CAP_BYTES, the oldest needs_review caches (never ready/, building, waiting_usage_limit or
    failed ones). -> bytes freed"""
    freed = 0
    rows = candidates(auto_only=True)
    for vd, ok, why, size in rows:
        if ok and why.startswith("needs_review"):
            freed += clean(vd, why)
    total = total_bytes()
    if total > CAP_BYTES:
        keep = [(os.path.getmtime(os.path.join(vd, "status.json")), vd, why) for vd, ok, why, size in rows
                if not ok and why.startswith("needs_review") and os.path.isdir(cache_dir(vd))]
        for _, vd, why in sorted(keep):          # oldest first
            if total <= CAP_BYTES:
                break
            f = clean(vd, f"cache cap {CAP_BYTES / 1e9:.0f} GB: oldest needs_review first ({why})")
            freed += f; total -= f
    return freed
