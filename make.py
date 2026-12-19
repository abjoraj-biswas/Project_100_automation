#!/usr/bin/env python3
"""One command for all five channels:

    python3 make.py --all                        # every active channel's videos_per_execute (channels.yaml, default
                                                 # 2 each = 10), in execution_order under ONE lock:
                                                 # news-daily, football, kids-cartoon, kids-education, horror
    python3 make.py --all --simulate             # what one --all execution would make per channel (no Claude/render)
    python3 make.py <channel> --videos N         # N NEW videos of one channel
    python3 make.py news-daily --dry-run         # fetch + the first batch's plan and CREATE prompt
    python3 make.py kids-cartoon "washing hands" --videos 1   # kids/horror: optional topic
    python3 make.py --plan kids-cartoon          # the next 10 planned videos of a kids channel (content/topic_plan.json)
    python3 make.py --list                       # the five active channels, engine, content source
    python3 make.py --today [<channel>]          # today's totals per channel (videos, verified, needs review, cost)
    python3 make.py --check-premiere | --install-premiere

Channels (channels.yaml):
  news-daily, football   kind: news   2D motion graphics edited in Premiere Pro (FFmpeg backup). Batches: fetch ->
                                      CREATE (1 claude call per batch) -> graphics -> Premiere -> review -> verify.
                                      football: ~1 in 3 batches is a KNOWLEDGE video (Wikipedia, 1 landscape + 1 Short).
                                      The last batch shrinks to fit exactly (logged).
  kids-cartoon, kids-education, horror   kind: story   Blender 3D (2D backup per scene). Per video: CREATE (1 claude
                                      call) -> SCRIPT STAGE (engine/script_gate.py: repeats, similarity to the last 10
                                      videos, description vs scenes, show rules, safety; REWRITE max 2x per kind, a
                                      script that still fails is never rendered) -> STAGING -> BUILD (+ FIX max 2 rounds) -> review -> verify (Haiku safety gate). horror = 1 story + 1 teaser
                                      Short (2 videos); with 1 video left it makes the story only.

Output: every video folder is output/<date>/<channel>/videoN (os.mkdir: never shared). Each execution also gets
output/<date>/exec_<HHMM>/ready/<channel>/<videoN>_<video>/ and needs_review/<channel>/... (REASONS.txt): hard links.
The last stdout line is ONE JSON object for n8n (per channel + totals, cost, report path). A channel that crashes is
logged (logs/errors.log) and the execution goes on with the next channel.

Queue: an exclusive flock on logs/make.lock (holder: pid, channel, start time); another make.py waits and checks every
30 s; the kernel drops the lock of a dead process. --all holds it for every channel (children run with
MAKE_LOCK_HELD=1). --dry-run, --simulate, --list and --today don't take it.

Tokens: model sonnet, max-turns 30, preview cap 2 (CREATE) / 1 (FIX), Haiku for the independent checks and the
similarity judge; the cost of every phase is logged per channel (logs/project.log, news_runs.jsonl, daily report).
Exit codes: 0 ok, 1 nothing made (all crashed), 2 videos made but some need review (single kids/horror video), 130 Ctrl-C.
"""
import argparse, datetime, fcntl, glob, json, os, random, re, shutil, subprocess, sys, threading, time
import yaml

from engine import history
from engine.log import log, run_log_path

BLENDER_BIN = os.environ.get("BLENDER_BIN", "/Applications/Blender.app/Contents/MacOS/Blender")
ROOT = os.path.dirname(os.path.abspath(__file__))
PY_BIN_DIR = "/opt/miniconda3/bin"                       # python3 with PIL, numpy, yaml, faster_whisper
DEFAULT_MODEL = "sonnet"
CREATE_TURNS, FIX_TURNS, FIX_ROUNDS = 30, 15, 2
REWRITE_TRIES = 2      # script stage: rewrites per kind of problem (repeat, show, description, safety)
LEDGER_IN_PROMPT = 30  # last N premises of the channel in the CREATE prompt
NEWS_CREATE_TURNS = 30
IDLE_AFTER_DONE = 90   # s: a claude process still alive this long after its final answer is stopped (hung on exit)
USED_TOPICS_IN_PROMPT = 20
LOCK_PATH = os.path.join(ROOT, "logs", "make.lock")   # the queue: one make.py makes a video at a time
LOCK_POLL = 30         # s between checks while another make.py holds the lock
RETRY_WAIT = 60        # s before the one rebuild (without Claude) after a crash that looks temporary

ALLOWED_TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "Bash(python3:*)", "Bash(ls:*)", "Bash(mkdir:*)"]
DENIED_TOOLS = [  # the engine is described in engine/API.md; runs extend it only through engine/addons/
    "Read(engine/kit.py)", "Read(engine/blender_render.py)", "Read(assets/**)",
    "Edit(engine/kit.py)", "Write(engine/kit.py)", "Edit(engine/blender_render.py)", "Write(engine/blender_render.py)",
    "Edit(engine/build.py)", "Edit(engine/review.py)", "Edit(engine/history.py)", "Edit(make.py)",
    "Edit(assets/**)", "Write(assets/**)", "Edit(engine/addons/*/_template.py)",
    "ScheduleWakeup", "CronCreate", "Monitor", "Agent", "WebSearch", "WebFetch",
]
CLAUDE_FLAGS = ["--permission-mode", "acceptEdits", "--output-format", "stream-json", "--verbose",
                "--strict-mcp-config", "--mcp-config", '{"mcpServers": {}}',        # no MCP servers: not needed, they stall exit
                "--setting-sources", "project", "--settings", '{"autoMemoryEnabled": false}']   # project CLAUDE.md only, no user memory

RENDERER_NOTE = {
    "2d": "Renderer: 2d. No stage blocks; src/scenes.py is the video.",
    "blender": ('Renderer: blender. Put "renderer": "blender" in script.json and a "stage" block in EVERY scene '
                "(engine/API.md). Home sets: {home}. src/scenes.py is still required (2D backup)."),
}

# A random spin per run so two runs on the same topic still tell different stories.
SETTINGS = ["a sunny park", "the kitchen", "a rainy day at home", "the beach", "a farm", "the bedroom at bedtime",
            "a snowy garden", "a picnic", "the bathroom", "a playground", "grandma's house", "a forest path",
            "the garden in spring", "a train ride", "a cosy living room"]
SPINS = ["a small friend (a duck, a snail or a puppy) joins in", "a funny little mix-up gets fixed",
         "the host teaches a toy how to do it", "it is told as a gentle game", "a song-like repeated line",
         "the host gets it wrong first, then tries again", "a surprise helper appears", "a counting game along the way",
         "the host asks the viewer to help at each step", "it happens on a special day (first snow, market day)"]
SPIN_HINT = "for a new friend or prop: reuse an existing add-on from engine/API.md or create a new one"


def _short(x, n=300):
    x = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    x = " ".join(x.split())
    return x if len(x) <= n else x[:n] + f"... (+{len(x) - n} chars)"


def child_env():
    env = dict(os.environ)
    env["PATH"] = PY_BIN_DIR + os.pathsep + env.get("PATH", "")       # Claude never has to touch PATH
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    return env


def write_log(run_log, tag, text):
    with open(run_log, "a") as L:
        L.write(f"{datetime.datetime.now():%H:%M:%S} [{tag}] {text}\n")


# ---------------------------------------------------------------- claude -p
def run_claude(cmd, run_log, phase):
    """Run claude -p with streamed JSON; every step goes to run_log, a short progress line to the terminal."""
    t0 = time.time()
    result = {}
    last = {"t": time.time(), "result": False}
    raw = []
    w = lambda tag, text: write_log(run_log, f"{phase}:{tag}", text)
    p = subprocess.Popen(cmd, cwd=ROOT, env=child_env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)

    def watchdog():  # claude -p can stay alive after its final answer (e.g. waiting on a helper process)
        while p.poll() is None:
            time.sleep(5)
            if last["result"] and time.time() - last["t"] > IDLE_AFTER_DONE and p.poll() is None:
                w("watchdog", f"final answer given but still running after {IDLE_AFTER_DONE}s idle: stopping it")
                log("make", "watchdog-stop", phase=phase)
                p.terminate()
                try:
                    p.wait(15)
                except subprocess.TimeoutExpired:
                    p.kill()
    threading.Thread(target=watchdog, daemon=True).start()
    for line in p.stdout:
        last["t"] = time.time(); last["result"] = False
        try:
            ev = json.loads(line)
        except ValueError:
            w("out", line.rstrip()); raw.append(line.rstrip()); continue
        kind = ev.get("type")
        if kind == "system" and ev.get("subtype") == "init":
            w("init", f"model={ev.get('model')} session={ev.get('session_id')}")
        elif kind == "assistant":
            for c in ev.get("message", {}).get("content", []):
                if c.get("type") == "text" and c.get("text", "").strip():
                    w("claude", c["text"].strip()); print(f"[{phase.lower()}] {_short(c['text'], 160)}", flush=True)
                elif c.get("type") == "tool_use":
                    inp = c.get("input", {})
                    what = inp.get("command") or inp.get("file_path") or inp.get("pattern") or inp
                    w(f"tool:{c.get('name')}", _short(what, 2000))
                    print(f"[tool] {c.get('name')}: {_short(what, 140)}", flush=True)
                    if c.get("name") in ("Write", "Edit"):
                        log("claude", c["name"].lower(), phase=phase, file=inp.get("file_path"))
                    elif c.get("name") == "Bash":
                        log("claude", "bash", phase=phase, cmd=_short(inp.get("command", ""), 200))
        elif kind == "user":
            content = ev.get("message", {}).get("content")
            for c in content if isinstance(content, list) else []:
                if c.get("type") == "tool_result":
                    body = c.get("content")
                    if isinstance(body, list):
                        body = " ".join(b.get("text", "") for b in body if isinstance(b, dict))
                    w("error" if c.get("is_error") else "result", _short(body or "", 1500))
        elif kind == "result":
            result = ev; last["result"] = True
            w("done", f"{ev.get('subtype')} turns={ev.get('num_turns')} cost_usd={ev.get('total_cost_usd')}")
            if ev.get("result"):
                w("final", ev["result"])
    rc = p.wait()
    if rc and last["result"]:
        rc = 0  # stopped by the watchdog after its final answer: not a failure
    w("exit", f"code={rc} minutes={(time.time() - t0) / 60:.1f}")
    if raw:
        result = dict(result, _raw="\n".join(raw[-6:]))
    return rc, result, time.time() - t0


PREVIEW_LIMITS = {"CREATE": 2, "FIX": 1}     # overwritten from channels.yaml max_previews for news runs


def claude_phase(phase, prompt, max_turns, model, run_log, video_dir, costs):
    os.environ["NEWS_PHASE"] = phase              # the news preview command counts its calls per phase (hard cap)
    os.environ["NEWS_MAX_PREVIEWS"] = str(PREVIEW_LIMITS.get(re.sub(r"\d+$", "", phase), 1))
    write_log(run_log, phase, f"--- prompt ({len(prompt)} chars) ---\n{prompt}\n--- run ---")
    log("make", f"{phase.lower()}-start", video=video_dir, model=model, max_turns=max_turns, prompt_chars=len(prompt))
    cmd = ["claude", "-p", prompt, "--model", model, "--max-turns", str(max_turns),
           "--allowedTools", *ALLOWED_TOOLS, "--disallowedTools", *DENIED_TOOLS, *CLAUDE_FLAGS]
    from engine import usage_limit
    while True:
        rc, result, secs = run_claude(cmd, run_log, phase)
        usage_limit.count(phase, secs)
        cost = float(result.get("total_cost_usd") or 0.0)
        costs.append((phase, cost))
        txt = (result.get("result") or "") + "\n" + (result.get("_raw") or "")
        # a usage / rate limit is never a finished phase: wait for the reset, then run the SAME phase again
        if (result.get("is_error") or rc or len(txt) < 600) and usage_limit.hit(txt):
            write_log(run_log, phase, f"usage limit: {txt.strip()[-200:]} -> waiting, then this phase runs again")
            usage_limit.wait(txt.strip(), phase, log=lambda m: print(m, flush=True))
            continue
        break
    log("make", f"{phase.lower()}-done", video=video_dir, model=model, exit=rc, outcome=result.get("subtype"),
        turns=result.get("num_turns"), cost_usd=round(cost, 4), minutes=round(secs / 60, 1))
    return rc, result


def reported_issues(result):
    """Claude ends CREATE/FIX with a line `ISSUES: [...]` (JSON list) of problems it could not fix."""
    text = (result or {}).get("result") or ""
    for line in reversed(text.strip().splitlines()):
        m = re.match(r"\s*`?ISSUES:\s*(\[.*\])`?\s*$", line)
        if m:
            try:
                return [str(x) for x in json.loads(m.group(1))]
            except ValueError:
                return [m.group(1)]
    return []


# ---------------------------------------------------------------- queue: one video at a time
def acquire_queue_lock(channel):
    """Exclusive fcntl.flock on logs/make.lock. While another make.py holds it: say so once, then wait, checking
    again every LOCK_POLL s. The kernel drops a flock when its process ends or dies, so a dead run never blocks the
    queue. -> lock handle for release_queue_lock (its fd is not inherited by claude/build/Blender children)."""
    if os.environ.get("MAKE_LOCK_HELD") == "1":     # a child of `make.py --all`: the parent holds the lock
        return {"fd": None, "channel": channel, "started": f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}"}
    os.makedirs(os.path.dirname(LOCK_PATH), exist_ok=True)
    fd = os.open(LOCK_PATH, os.O_RDWR | os.O_CREAT, 0o644)
    waiting_since = None
    try:
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if waiting_since is None:
                    waiting_since = time.time()
                    holder = lock_holder() or "?"
                    print(f"[make] waiting for another video to finish ({holder}); checking every {LOCK_POLL} s",
                          flush=True)
                    log("make", "waiting for another video to finish", channel=channel, holder=holder)
                time.sleep(LOCK_POLL)
    except BaseException:  # e.g. Ctrl-C while waiting
        os.close(fd)
        raise
    lock = {"fd": fd, "channel": channel, "started": f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}"}
    write_lock_holder(lock)
    if waiting_since is not None:
        mins = round((time.time() - waiting_since) / 60, 1)
        print(f"[make] the other video is done (waited {mins} min): starting", flush=True)
        log("make", "lock-acquired", channel=channel, waited_minutes=mins)
    return lock


def write_lock_holder(lock, video=None):
    """logs/make.lock names its holder: pid, channel, start time (and the video folder once it is reserved)."""
    line = f"pid={os.getpid()} channel={lock['channel']} started={lock['started']}" + (f" video={video}" if video else "")
    if lock.get("fd") is None:
        return
    os.ftruncate(lock["fd"], 0)
    os.pwrite(lock["fd"], (line + "\n").encode(), 0)


def lock_holder():
    try:
        with open(LOCK_PATH) as f:
            return f.read().strip()
    except OSError:
        return ""


def release_queue_lock(lock):
    if lock.get("fd") is None:
        return
    try:
        os.ftruncate(lock["fd"], 0)  # cleared while still held (a killed run leaves its line; the flock is the lock)
        fcntl.flock(lock["fd"], fcntl.LOCK_UN)
    finally:
        os.close(lock["fd"])


# ---------------------------------------------------------------- python phases
def build(video_dir, run_log, label, module="engine.build", extra=()):
    """python3 -m engine.build <dir> in the foreground. -> (issues, crash)
    issues: the automated review's list; crash: None, or {"exit", "tail"} when the build itself failed (non-zero
    exit or no review/auto_review.json); issues is then ["build failed (exit N): <last lines>"]."""
    t0 = time.time()
    log("make", "build-start", video=video_dir, round=label)
    print(f"[make] BUILD ({label}): rendering, this takes a while"
          f"{' (Blender 1080p: ~10-15 min)' if module == 'engine.build' else ''}...", flush=True)
    py = os.path.join(PY_BIN_DIR, "python3") if os.path.exists(os.path.join(PY_BIN_DIR, "python3")) else sys.executable
    p = subprocess.Popen([py, "-m", module, video_dir, *extra], cwd=ROOT, env=child_env(),
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    tail = []
    for line in p.stdout:
        line = line.rstrip()
        if "ctranslate2" in line or not line:
            continue
        write_log(run_log, f"BUILD:{label}", line); tail = (tail + [line])[-60:]
        if line.startswith(("[blender]", "{", "[build]", "[gfx]", "[edit]", "[premiere]", '{"ffmpeg', "[usage-limit]")):
            print(f"[build] {_short(line, 160)}", flush=True)
    rc = p.wait()
    rv = os.path.join(ROOT, video_dir, "review", "auto_review.json")
    crash = None
    if rc != 0 or not os.path.exists(rv):
        crash = {"exit": rc, "tail": tail}
        issues = [f"build failed (exit {rc}): " + " | ".join(tail[-8:])]
    else:
        issues = json.load(open(rv))["issues"]
    log("make", "build-done", video=video_dir, round=label, exit=rc, issues=issues, minutes=round((time.time() - t0) / 60, 1))
    return issues, crash


def staging_pass(video_dir, run_log):
    """Kids Shorts in 3D: `python3 -m engine.build <dir> --staging` stages every scene in Blender and runs the staging
    precheck (it fixes what it can by moving friends / things / the camera) without rendering a frame.
    -> {"checked", "fixed", "failed": {scene id: [problems]}} or None when it could not run."""
    py = os.path.join(PY_BIN_DIR, "python3") if os.path.exists(os.path.join(PY_BIN_DIR, "python3")) else sys.executable
    t0 = time.time()
    p = subprocess.run([py, "-m", "engine.build", video_dir, "--staging"], cwd=ROOT, env=child_env(),
                       capture_output=True, text=True, timeout=3600)
    for line in (p.stdout + p.stderr).splitlines():
        if line.strip():
            write_log(run_log, "STAGING", line)
        if line.startswith("[precheck]"):
            print(_short(line, 160), flush=True)
    res = None
    for line in reversed(p.stdout.splitlines()):
        if line.startswith('{"staging"'):
            res = json.loads(line)["staging"]; break
    log("make", "staging", video=video_dir, exit=p.returncode, result=res, minutes=round((time.time() - t0) / 60, 1))
    return res


# A build crash is not a content issue: no FIX round can bring back a missing src/script.json or fix ffmpeg, edge-tts,
# Blender or the network, so Claude never gets one, except a traceback through this video's own code (which FIX edits).
TEMPORARY = re.compile(r"edge-tts|timed out|timeout|connect|network|name resolution|nodename nor servname|"
                       r"no route to host|host is down|max retries|temporar|\bssl|http error 5\d\d|5\d\d server error",
                       re.I)


def is_news_dir(video_dir):
    return os.path.basename(os.path.dirname(os.path.normpath(video_dir))) in NEWS_CHANNELS


NEWS_CHANNELS = set()   # filled in main() from channels.yaml (kind: news)


def missing_sources(video_dir):
    need = ("src/script.json",) if is_news_dir(video_dir) else ("src/script.json", "src/scenes.py")
    return [f for f in need if not os.path.exists(os.path.join(ROOT, video_dir, f))]


def traceback_lines(crash):
    """The last traceback in a crashed build's output (or the whole kept tail if there is none)."""
    tail = crash["tail"]
    starts = [i for i, line in enumerate(tail) if line.startswith("Traceback (most recent call last)")]
    return tail[starts[-1]:] if starts else tail


def own_frames(video_dir, crash):
    """'<file> line <n>' for each traceback frame in code a FIX round may edit: this video's src/ or engine/addons/."""
    own = (os.path.join(video_dir, "src") + os.sep, os.path.join("engine", "addons") + os.sep)
    out = []
    for line in traceback_lines(crash):
        m = re.match(r'\s*File "([^"]+)", line (\d+)', line)
        if m and os.path.isabs(m.group(1)) and os.path.relpath(m.group(1), ROOT).startswith(own):
            out.append(f"{os.path.relpath(m.group(1), ROOT)} line {m.group(2)}")
    return out


def crash_kind(video_dir, crash):
    """'fixable' (the traceback runs through this video's own code: a FIX round may fix it), 'temporary' (network,
    edge-tts, timeout: worth one rebuild without Claude) or 'fatal' (src files missing, ffmpeg, Blender, engine...)."""
    if missing_sources(video_dir):
        return "fatal"
    if own_frames(video_dir, crash):
        return "fixable"
    tb = "\n".join(traceback_lines(crash))
    if re.search(r"ValueError: Invalid (pitch|rate|volume)", tb):   # a bad value in the script, not the network
        return "fatal"
    return "temporary" if TEMPORARY.search(tb) else "fatal"


def crash_error(crash):
    """The line that says what went wrong (a traceback's last line, e.g. 'FileNotFoundError: ...')."""
    return _short(crash["tail"][-1], 300) if crash["tail"] else f"exit {crash['exit']}, no output"


def not_for_claude(video_dir, issues, renderer):
    """Why no FIX round can help with these issues (then the run stops as a crash), or None."""
    missing = missing_sources(video_dir)
    if missing:
        return f"{' and '.join(missing)} missing"
    if renderer == "news":
        return None
    if renderer == "blender" and not os.path.exists(BLENDER_BIN):
        return f"Blender not found at {BLENDER_BIN}"
    return next((f"Blender did not start: {x}" for x in issues if "blender did not run: [Errno" in x), None)


def stop_crashed(video_dir, error, kind, issues, costs, t_start, model):
    """A crash Claude can't fix, so no FIX call: status.json ok=false with the error, log 'end', exit 1."""
    st = {"ok": False, "error": error, "issues": issues}
    if kind == "usage_limit":
        st["state"] = "waiting_usage_limit"      # the frame cache is kept: rerun to resume from the cached frames
    try:
        os.makedirs(os.path.join(ROOT, video_dir), exist_ok=True)  # (the folder may be what went missing)
        json.dump(st, open(os.path.join(ROOT, video_dir, "status.json"), "w"))
    except OSError as e:
        print(f"[make] could not write status.json: {e}", flush=True)
    total = round(sum(x for _, x in costs), 4)
    log("make", "end", video=video_dir, ok=False, crash=kind, error=error, issues=issues, model=model,
        cost_usd=total, cost_by_phase={k: round(v, 4) for k, v in costs}, minutes=round((time.time() - t_start) / 60, 1))
    print(f"[make] build crashed ({kind}), no FIX round: {error}\n[make] status: {json.dumps(st)}\n"
          f"[make] cost:   ${total} ({', '.join(f'{k} ${v:.2f}' for k, v in costs)})", flush=True)
    sys.exit(1)


def write_script_txt(video_dir):
    s = json.load(open(os.path.join(ROOT, video_dir, "src", "script.json")))
    lines = [s.get("title", ""), ""]
    for sc in s["scenes"]:
        lines += [f"{sc['id']}. Visual: {sc.get('visual', '')}", f"   Narration: {sc.get('narration', '')}", ""]
    open(os.path.join(ROOT, video_dir, "script.txt"), "w").write("\n".join(lines))


def ensure_tags(video_dir, channel_cfg):
    path = os.path.join(ROOT, video_dir, "tags.txt")
    if os.path.exists(path) and len([l for l in open(path) if l.strip()]) >= 5:
        return None
    s = json.load(open(os.path.join(ROOT, video_dir, "src", "script.json")))
    tags = [s.get("topic", ""), s.get("title", ""), channel_cfg["host"]["name"], channel_cfg["name"],
            f"kids {channel_cfg.get('audience', '')}", "cartoon for kids", "preschool", "learning video"]
    open(path, "w").write("\n".join(t for t in tags if t.strip()) + "\n")
    return "tags.txt was missing: wrote basic tags from script.json"


def finish(video_dir, visual_issues):
    """python3 -m engine.review <dir> --status [...] -> status.json (automated issues merged in)."""
    vd = os.path.join(ROOT, video_dir)
    if not os.path.exists(os.path.join(vd, "review", "auto_review.json")):
        st = {"ok": False, "issues": ["no finished build (final.mp4 / auto_review.json missing)"] + visual_issues}
        json.dump(st, open(os.path.join(vd, "status.json"), "w"))
        log("review", "status", video=video_dir, ok=False, issues=st["issues"])
        return st
    py = os.path.join(PY_BIN_DIR, "python3") if os.path.exists(os.path.join(PY_BIN_DIR, "python3")) else sys.executable
    subprocess.run([py, "-m", "engine.review", video_dir, "--status", json.dumps(visual_issues)], cwd=ROOT,
                   env=child_env(), capture_output=True, text=True)
    return json.load(open(os.path.join(vd, "status.json")))


# ---------------------------------------------------------------- prompts
def uniqueness_note(channel, topic_given, renderer, rng, planned=False):
    """Extra prompt text that makes this run's script different from every earlier one."""
    past = history.entries(channel)
    lines = []
    same = [e for e in past if topic_given and history.norm(e.get("topic")) == history.norm(topic_given)]
    if same:
        lines.append(f"This topic was already made {len(same)} time(s). Make a NEW story with a new title, situation "
                     "and wording; do not reuse these:")
        for e in same[-5:]:
            lines.append(f"  - \"{e.get('title')}\": {' '.join(e.get('narration', '').split()[:25])}...")
    titles = list(dict.fromkeys(e["title"] for e in past if e.get("title")))[-USED_TOPICS_IN_PROMPT:]
    if titles:
        lines.append("Titles already used (never reuse): " + "; ".join(titles))
    if planned:              # the topic plan already gives the twist
        return "\n".join(lines)
    spin = rng.choice(SPINS)
    where = "" if renderer == "blender" else f"set it in {rng.choice(SETTINGS)}; "
    lines.append(f"Creative spin: {where}{spin} ({SPIN_HINT}).")
    return "\n".join(lines)


def next_sub_genre(channel, c):
    """horror: the sub-genre after the last one used (ledger), so the eight rotate."""
    subs = c.get("sub_genres") or ["haunted house"]
    last = next((e.get("sub_genre") for e in reversed(history.entries(channel)) if e.get("sub_genre") in subs), None)
    return subs[(subs.index(last) + 1) % len(subs)] if last else subs[0]


def style_vars(c):
    """docs/style-guide.md values for a channel's CREATE prompt (channels.yaml "style")."""
    st = c.get("style") or {}
    return dict(template=st.get("default_template", "STORY_ADVENTURE"), templates=", ".join(st.get("templates", [])) or "any",
                series=st.get("series", c.get("name", "")), home_sets=", ".join(c.get("home_sets", [])) or "any",
                friends=c.get("friends", "none"))


def create_prompt(cfg, a, c, video_dir, rng, teaser=True):
    """-> (topic, CREATE prompt, topic plan entry or None). Kids: the given topic, else the next unused entry of
    content/topic_plan.json (plan used up: a random unused idea of the channel). Horror: the next sub-genre in the rotation. Both get the compact story ledger (last LEDGER_IN_PROMPT premises)."""
    fmt = lambda x: x if isinstance(x, str) else json.dumps(x)
    common = dict(channel_key=a.channel, channel_name=c["name"], video_dir=video_dir, voice=c["voice"], rate=c["rate"],
                  duration=c["duration"], scenes=c["scenes"], music=json.dumps(c["music"]), fade_color=c["fade_color"],
                  caption_accent=c["caption_accent"], host_name=c["host"]["name"], host_look=c["host"]["look"],
                  host_module=c["host"]["module"], ledger_n=LEDGER_IN_PROMPT,
                  ledger=history.summary(a.channel, LEDGER_IN_PROMPT).replace("\n", "\n  "),
                  prompt=c["prompt"].strip().replace("\n", "\n  "),
                  extra_checks="\n  ".join(f"- {x}" for x in c.get("extra_checks", [])), **style_vars(c))
    if c.get("format") == "horror":
        sub = a.topic or next_sub_genre(a.channel, c)
        short_note = ("Also write the teaser Short in script.json \"short\" (CLAUDE.md)." if teaser else
                      "NO teaser Short this time (the execution has 1 video left): leave \"short\" out.")
        prompt = cfg["horror_run_prompt"].format(
            sub_genre=sub, short_note=short_note, sets=", ".join(c.get("home_sets", [])), pitch=c.get("pitch", "+0Hz"),
            short_duration=c.get("short_duration", [40, 55]), **common).strip()
        return sub, prompt, None
    used_n = {history.norm(t) for t in history.used_topics(a.channel)}
    from engine import topic_plan
    topic, entry = a.topic, None
    if not topic:
        entry = next(iter(topic_plan.upcoming(a.channel, 1)), None)
        topic = entry and entry["topic"]
    if not topic:
        fresh = [t for t in c["topic_ideas"] if history.norm(t) not in used_n]
        if fresh:
            topic = rng.choice(fresh)        # make.py picks, at random, so runs don't all start with the same idea
        else:
            topic = ("none given and every listed idea is used: invent a NEW topic in the spirit of the channel's "
                     f"ideas ({'; '.join(c['topic_ideas'])}) that is not in the ledger")
    same = [e for e in history.entries(a.channel) if history.norm(e.get("topic")) == history.norm(topic)]
    topic_history = (f"This broad topic was made {len(same)} time(s) before (see the ledger): make a clearly NEW story "
                     "with a new setting, a new side character and a new lesson angle." if same else
                     "This topic is new on the channel.")
    uniqueness = uniqueness_note(a.channel, a.topic or (topic if not topic.startswith("none given") else None),
                                 a.renderer, rng, planned=bool(entry))
    from engine import variety
    vnote = variety.prompt_note(a.channel, c.get("home_sets", []))
    uniqueness = uniqueness + ("\n" + vnote if vnote else "") + ("\n" + topic_plan.prompt_note(entry) if entry else "")
    prompt = cfg["run_prompt"].format(
        topic=topic, topic_history=topic_history, uniqueness=uniqueness,
        renderer_note=RENDERER_NOTE[a.renderer].format(home=", ".join(c.get("home_sets", [])) or "any"),
        **common).strip()
    return topic, prompt, entry


REWRITE_PROMPT = """REWRITE (story ledger) for {video_dir}: this script repeats an earlier story of the channel
(if every line starts with "variety:", "plan:", "ending:" or "cake": fix just what it names and keep the story; a
"similarity N/100" line lists which parts match most, change those parts):
{issues}
Rewrite {video_dir}/src/script.json (and src/scenes.py to match) as a CLEARLY NEW story: new premise, plot, setting,
side character and lesson/twist; new title; no sentence copied from the ledger below. Update the "ledger" block.
KEEP THE TOPIC: this video's topic is "{topic}" (a topic may repeat with a new story, setting, side character and
twist: CLAUDE.md "Story ledger"); never switch to another topic or lesson to escape the repeat.{plan}
Ledger (never repeat):
{ledger}
Then run `python3 -m engine.history check {video_dir}` and stop. Don't render previews.
End with one line: ISSUES: [<problems you could not fix, as JSON strings>]"""


PRECHECK_PROMPT = """SCRIPT FIX for {video_dir} (before the build; follow CLAUDE.md, Kids/Horror rules): the independent
safety/continuity check read src/script.json and found:
{issues}
Fix exactly these points in src/script.json (narration, stage props, scenes) and src/scenes.py if a scene's 2D backup
changes. Keep the story, length, sets, mystery_type, hook_title and caption unless a point names them. A side
character or grown-up the narration says is present must be in that scene's stage props (and in scenes.py). Then run
`python3 -m engine.history check {video_dir}` once. No preview. Stop with `ISSUES: [...]`."""

SHOW_PROMPT = """REWRITE (show, don't tell) for {video_dir} (before the build; follow CLAUDE.md "Kids: CREATE" and
docs/style-guide.md "Show, don't tell"): the script rules (engine/story_rules.py) found:
{issues}
Fix every point in src/script.json (and src/scenes.py to match). Each scene's narration may name ONLY characters and
things that are on its stage AND in its "shows" block ({{"characters": [...], "items": [...], "action": ..., "uses": ...}});
things come from the asset catalogue in engine/API.md (story_item: cookie_jar, note, book, key, cake, gift_box, box,
window, tiles, tray; toybox "contents"; party_things...). Either put the thing on the stage (and in shows) or change the
words. Every scene needs a visible host action (walk, reach, pick_up, hold_up, open_lid, peek, point, jump, give,
read, tiptoe, knock, bring...); at least half the scenes the host uses a thing (shows.uses). Every action, feeling and
event a line names must be one its stage shows (engine/API.md "Words the narration may use only when the stage shows
them": knock + kid_door, giggle / laugh / smile, a friend's or grown-up's move): rewrite exactly the lines named above,
by adding what shows it or by changing the words. Counting scenes: only "count": {{"n": N, "thing": "..."}} (the engine
places the card; never a count_card prop) and the spoken numbers and things match it. One third-person narrator; no
"What happens next?". Set "payoff" and show it in the last scene. Then run `python3 -m engine.story_rules {video_dir}` until
it prints no issues and `python3 -m engine.history check {video_dir}` once. No preview. Stop with `ISSUES: [...]`."""

DESC_PROMPT = """REWRITE (description vs scenes) for {video_dir} (before any render; follow CLAUDE.md "Kids: CREATE"): the
title, hook_title, caption or description promises something the scenes do not show:
{issues}
Fix it in src/script.json only: reword the title / hook_title / caption / description so it says just what the scenes
show (plain and true: who does what, where, with which thing), keeping the caption's form (one line + one emoji + a
question to the child). Leave the scenes, stages and narration as they are unless a promise is the point of the story
and one small change shows it. Then run `python3 -m engine.story_rules {video_dir}` and
`python3 -m engine.history check {video_dir}` until both print no issues. No preview. Stop with `ISSUES: [...]`."""

STAGE_PROMPT = """REWRITE (staging) for {video_dir} (before any render; follow CLAUDE.md "Kids: CREATE" and engine/API.md
"What the engine can stage"): Blender staged every scene and measured it from the camera. It moved friends, things and
the camera where it could, but these scenes still cannot be shown as written:
{issues}
Rewrite ONLY these scenes in src/script.json (and src/scenes.py to match): change the stage (another thing that can be
where the narration says, friends beside the host instead of behind, a thing within reach on the camera side, a calmer
grown-up move) or change the words so they say what the stage can show. Keep every other scene, the story, sets and
length. Then run `python3 -m engine.story_rules {video_dir}` until it prints no issues and
`python3 -m engine.history check {video_dir}` once. No preview. Stop with `ISSUES: [...]`."""
STAGE_TRIES = 2

FIX_PROMPT = """FIX phase for {video_dir} (follow CLAUDE.md "Story: FIX"). {found}
{issues}
Files: {video_dir}/src/script.json, {video_dir}/src/scenes.py (reference: engine/API.md){addons}
Only edit files in this video's src/ and engine/addons/. Don't list or read other videos, logs or folders.
Frames sheet of the built video (narration in each title bar): {video_dir}/review/frames.png
Blender logs for failed scenes: {video_dir}/.work/blender/s<id>_*/blender.log
Fix ONLY the scenes named above, then stop: make.py rebuilds. If you change narration, run
`python3 -m engine.history check {video_dir}`. End with one line: ISSUES: [<problems you could not fix, as JSON strings>]
(a change you made that only waits for the rebuild is NOT an issue: make.py rebuilds and re-checks every scene)."""
FIX_FOUND = {"review": "The full build ran; the automated review found:",
             "crash": "The build crashed in this video's own code (no new frames sheet); fix that code:"}


def new_addons(since):
    out = []
    for f in glob.glob(os.path.join(ROOT, "engine", "addons", "*", "*.py")):
        if not os.path.basename(f).startswith("_") and os.path.getmtime(f) >= since:
            out.append(os.path.relpath(f, ROOT))
    return sorted(out)


# ---------------------------------------------------------------- video folders
def _video_numbers(base):
    try:
        names = os.listdir(os.path.join(ROOT, base))
    except FileNotFoundError:
        return []
    return [int(m.group(1)) for n in names if (m := re.fullmatch(r"video(\d+)", n))]


def peek_video_dir(date, channel):
    """The folder the next run would get, without creating anything (--dry-run)."""
    base = os.path.join("output", date, channel)
    return os.path.join(base, f"video{max(_video_numbers(base), default=0) + 1}")


def next_video_dir(date, channel):
    """Reserve output/<date>/<channel>/videoN for this run alone. os.mkdir is atomic: when two runs go for the same N,
    one creates it and the other gets FileExistsError and tries N+1. Any existing videoN counts as taken (empty or
    unfinished too): numbering starts after the highest one."""
    base = os.path.join("output", date, channel)
    os.makedirs(os.path.join(ROOT, base), exist_ok=True)      # the shared parent folders only
    n = max(_video_numbers(base), default=0) + 1
    while True:
        try:
            os.mkdir(os.path.join(ROOT, base, f"video{n}"))
            return os.path.join(base, f"video{n}")
        except FileExistsError:
            n += 1


# ---------------------------------------------------------------- news runs
NEWS_ALLOWED = ["Read", "Write", "Edit", "Bash(python3 -m engine.news_build:*)", "Bash(python3 -m engine.history:*)"]
NEWS_DENIED = ["Read(engine/**)", "Read(assets/**)", "Read(make.py)", "Read(premiere/**)", "Read(logs/**)",
               "Edit(engine/**)", "Write(engine/**)", "Edit(make.py)", "Edit(channels.yaml)", "Write(assets/**)",
               "Glob", "Grep", "ScheduleWakeup", "CronCreate", "Monitor", "Agent", "WebSearch", "WebFetch"]

NEWS_FIX_PROMPT = """FIX phase, NEWS, for {video_dir} (CLAUDE.md "News: FIX"). The build, review and independent
fact check found (only the videos you change, or that are named here, will be rebuilt):
{issues}
Edit only {video_dir}/src/script.json (facts only from {stories}). Optionally check with
`python3 -m engine.news_build {video_dir} --preview` (once: a second call is refused). If you change narration, run
`python3 -m engine.history check {video_dir}`. Then stop: make.py rebuilds.
End with one line: ISSUES: [<problems you could not fix, as JSON strings>]"""


def news_prompt(cfg, c, a, video_dir, stories_rel, data, plan):
    used = [e.get("title") for e in history.entries(a.channel) if e.get("title")][-USED_TOPICS_IN_PROMPT:]
    if data.get("kind") == "knowledge":
        from engine import football_knowledge as FK
        t = data["topic"]
        kv, sh = c.get("knowledge_video", c["roundup"]), c["short"]
        return cfg["football_knowledge_prompt"].format(
            channel_name=c["name"], video_dir=video_dir, date=a.date, topic_title=t["title"], topic_category=t["category"],
            stories_path=stories_rel, pages=", ".join(f"\"{p}\"" for p in t["pages"]),
            what=(f"a landscape knowledge video in roundup.beats (duration_range {kv['duration']} s) and ONE Short "
                  f"(duration_range {sh['duration']} s) about the same topic"),
            voice_host=c["voices"]["host"], voice_quiz=c["voices"]["quiz"], rate=c.get("rate", "+0%"),
            max_previews=PREVIEW_LIMITS.get("CREATE", 2), **style_vars(c),
            used_topics="; ".join(u["topic"] for u in FK.used()[-40:]) or "none yet",
            used_titles="; ".join(dict.fromkeys(used)) or "none yet").strip()
    mix = c["news"].get("region_mix", {"india": 2, "global": 3})
    n_upd = sum(1 for s in data["stories"] if s.get("update"))
    what = (f"ONE script.json with the roundup (duration_range {plan.get('roundup_duration') or c['roundup']['duration']} s) and one Short per picked "
            f"story (duration_range {c['short']['duration']} s)" if plan["roundup"] else
            f"Shorts ONLY this run (leave roundup.beats empty): one Short per picked story "
            f"(duration_range {c['short']['duration']} s)")
    return cfg["news_run_prompt"].format(
        channel_name=c["name"], channel_key=a.channel, video_dir=video_dir, date=a.date,
        stories_path=stories_rel, n_candidates=len(data["stories"]), n_stories=plan["stories"],
        mix=f"{mix['india']} : {mix['global']}", what=what, focus=data.get("focus", "top news"),
        updates=(f"{n_upd} candidate(s) are marked \"update\" (covered in an earlier video; new_info lists what is new): "
                 f"if you pick one, say what is new (kicker \"UPDATE\")." if n_upd else "No candidate is a repeat."),
        voice_host=c["voices"]["host"], voice_quiz=c["voices"]["quiz"], rate=c.get("rate", "+0%"),
        max_previews=PREVIEW_LIMITS.get("CREATE", 2), **style_vars(c),
        used_titles="; ".join(dict.fromkeys(used)) or "none yet",
        channel_rules=channel_rules(c, data)).strip()


def channel_rules(c, data):
    """Extra CREATE rules of a news-kind channel other than news-daily (football): its prompt + checks + reports."""
    if not c.get("gfx_theme"):
        return ""
    rep = [s["id"] for s in data.get("stories", []) if s.get("reported")]
    out = ["Channel rules (CLAUDE.md \"Football\"): " + " ".join(c.get("prompt", "").split())]
    out += [f"- {x}" for x in c.get("extra_checks", [])]
    if rep:
        out.append(f"Candidates {', '.join(rep)} are only REPORTED (transfer not confirmed): say \"reportedly\" / "
                   f"\"according to reports\" in every beat about them.")
    return "\n  ".join(out)


def videos_today(date, channel):
    """Finished videos of the day on disk: roundups (final.mp4) + Shorts (shorts/short_N.mp4)."""
    base = os.path.join(ROOT, "output", date, channel)
    r = len(glob.glob(os.path.join(base, "video*", "final.mp4")))
    sh = len([p for p in glob.glob(os.path.join(base, "video*", "shorts", "short_*.mp4")) if re.search(r"short_\d+\.mp4$", p)])
    return dict(roundups=r, shorts=sh, total=r + sh)


def plan_run(c, data, remaining):
    """How many stories (= Shorts) and whether a roundup, from per_run, the fresh candidates and the videos left
    before the daily target (never more than `remaining`). The last batch shrinks to fit exactly: a roundup is kept
    when it fits with at least `roundup_min_stories_fit` (2) stories (its length range scaled down), else Shorts only.
    -> dict(roundup, stories, videos, notes[, roundup_duration])"""
    per = c.get("per_run", {"roundup": 1, "shorts": 4})
    S, want_r, min_r = per.get("shorts", 4), per.get("roundup", 1) > 0, c["stories"][0]
    min_fit = c.get("roundup_min_stories_fit", 2)
    F = len(data["stories"])
    n, roundup, notes = min(S, F), False, []
    if F < S:
        notes.append(f"only {F} fresh stories (wanted {S})")
    if want_r and n >= min_r and n + 1 <= remaining:
        roundup = True                                           # the normal batch
    elif want_r and remaining >= min_fit + 1 and n >= min_fit:
        n, roundup = min(n, remaining - 1), True                 # shrunk to fit: roundup of n + n Shorts
        notes.append(f"fit to the {remaining} videos left: roundup of {n} stories + {n} Shorts")
    else:
        n = min(S, F, remaining)
        if want_r:
            notes.append(f"Shorts only: {n} (a roundup needs {min_fit}+ fresh stories and {min_fit + 1}+ videos left)")
    plan = dict(roundup=roundup, stories=max(0, n), videos=max(0, n) + (1 if roundup else 0), notes=notes)
    if roundup and n < min_r:                                    # fewer stories: a shorter roundup
        lo, hi = c["roundup"]["duration"]
        plan["roundup_duration"] = [round(lo * n / min_r), round(hi * n / min_r)]
    return plan


def pretend_pick(data, n, mix):
    """Simulation stand-in for Claude's choice: n stories with the region mix, in candidate order."""
    want_i = round(n * mix["india"] / (mix["india"] + mix["global"]))
    ind = [s for s in data["stories"] if s["region"] == "india"][:want_i]
    glo = [s for s in data["stories"] if s["region"] != "india"][: n - len(ind)]
    take = ind + glo
    take += [s for s in data["stories"] if s not in take][: n - len(take)]
    return take


def want_knowledge(c, remaining, k_made=0, made=0):
    """football: is the next batch a knowledge video? Keeps ~knowledge_share of all football videos (history +
    this execution) as knowledge videos; needs 2 videos left (1 landscape + 1 Short)."""
    share = c.get("knowledge_share") or 0
    if not share or remaining < 2:
        return False
    from engine import football_knowledge as FK
    k, total = FK.knowledge_share_now()              # logs/news_runs.jsonl (real batches, this execution's too)
    k, total = k + k_made, total + made               # + simulated batches (--simulate writes no run log)
    return total == 0 and share >= 0.3 or (total > 0 and k / total < share)


EXEC = None      # while an execution loops its batches: {"batches": [...]} (final_line records each batch there)


def news_main(cfg, a, c):
    """One execution = N NEW videos (--videos N, default channels.yaml videos_per_execute), made in batches."""
    PREVIEW_LIMITS.update(c.get("max_previews", {}))
    n = a.videos or c.get("videos_per_execute", 10)
    target = c.get("daily_target") or 0          # off by default; when set (> 0), today's total on disk caps it
    if target:
        done = videos_today(a.date, a.channel)["total"]
        if done >= target:
            print(f"[make] daily_target {target} reached ({done} videos today): nothing to do", flush=True)
            log("make", "target-reached", channel=a.channel, date=a.date, videos=done, target=target)
            print(json.dumps(dict(channel=a.channel, ok=True, requested=n, videos_made=0, verified=0, needs_review=0, batches=0, cost_usd=0.0,
                                  folders=[], ready_dir=None, report=os.path.join("logs", "daily", f"{a.date}.md"),
                                  skipped="daily_target reached")), flush=True)
            return
        n = min(n, target - done)
    if a.simulate:
        return simulate_execution(cfg, a, c, n)
    if a.dry_run:
        from engine import news
        data, _ = news.candidates_for_run(a.channel, a.date, write_as="stories_dryrun.json")
        plan = plan_run(c, data, n)
        news.show(data)
        print(f"[dry-run] first batch of --videos {n}: plan {plan}\n")
        print(news_prompt(cfg, c, a, peek_video_dir(a.date, a.channel), "<video_dir>/src/stories.json", data, plan))
        return
    try:
        lock = acquire_queue_lock(a.channel)       # the lock is taken ONCE for the whole execution
    except KeyboardInterrupt:
        log("make", "ABORTED", channel=a.channel, reason="stopped with Ctrl-C while waiting for another run")
        sys.exit(130)
    try:
        execute(cfg, a, c, lock, n)
    finally:
        release_queue_lock(lock)


def exec_dir_for(date, channel=None):
    """output/<date>/exec_<HHMM>[_k]: one folder per execution (--all shares it across channels via --exec-dir)."""
    base = os.path.join("output", date, f"exec_{datetime.datetime.now():%H%M}")
    d, k = base, 2
    while os.path.exists(os.path.join(ROOT, d)):
        d, k = f"{base}_{k}", k + 1
    return d


def execute(cfg, a, c, lock, n):
    """Batches (per_run each, the last one shrunk to fit) until n new videos exist. Each batch: fresh news, the next
    rotation focus, no story used today/yesterday, one CREATE call, its own videoN folder. A crashed batch is logged
    and the next one starts (2 crashed in a row -> stop). Then exec_<HHMM>/ready/ gets every verified video of this
    execution, and ONE JSON line is printed. Exit 0 unless every batch crashed."""
    global EXEC
    from engine import news
    from engine.log import error as log_error
    t0, cap = time.time(), c.get("max_batches_per_run", 12)
    exec_dir = a.exec_dir or exec_dir_for(a.date)
    EXEC = {"batches": []}
    made, crashed_in_row, nb, stop = 0, 0, 0, "done"
    print(f"[exec] {a.channel}: {n} new videos in batches of {c.get('per_run', {}).get('shorts', 4) + 1} "
          f"(max {cap} batches) -> {exec_dir}/ready", flush=True)
    log("make", "execute-start", channel=a.channel, requested=n, exec_dir=exec_dir, max_batches=cap)
    k_made = 0                                        # knowledge videos made in this execution (football)
    while made < n:
        if nb >= cap:
            stop = f"safety cap: max_batches_per_run {cap}"; break
        if want_knowledge(c, n - made):
            from engine import football_knowledge as FK
            try:
                data, stories_path = FK.candidates_for_knowledge(a.date)
            except Exception as e:
                log_error(f"knowledge batch {nb + 1}", f"{type(e).__name__}: {e}", "making a news batch instead")
                data, stories_path = news.candidates_for_run(a.channel, a.date)
        else:
            data, stories_path = news.candidates_for_run(a.channel, a.date)
        if data.get("kind") == "knowledge":
            plan = dict(kind="knowledge", roundup=True, stories=1, videos=2,
                        notes=[f"knowledge video: '{data['topic']['title']}' ({data['topic']['category']}), "
                               f"1 landscape + 1 Short"])
            log("make", "plan-knowledge", channel=a.channel, run=data["run"], topic=data["topic"]["key"],
                share=c.get("knowledge_share"))
        else:
            plan = plan_run(c, data, n - made)
        print(f"[exec] batch {nb + 1}: run {data['run']} focus '{data['focus']}', {len(data['stories'])} fresh candidates, "
              f"plan {plan['videos']} videos ({'roundup + ' if plan['roundup'] else ''}{plan['stories']} Shorts)"
              f"{'; ' + '; '.join(plan['notes']) if plan['notes'] else ''}", flush=True)
        if plan["notes"]:
            log("make", "plan-fit", channel=a.channel, run=data["run"], plan=plan)
        if plan["stories"] == 0:
            stop = "no fresh stories left (repeats are never remade without new information)"
            log("make", "no-fresh-stories", channel=a.channel, run=data["run"], focus=data["focus"],
                widened=data["widened"], skipped_repeats=data["skipped_repeats"])
            break
        nb += 1
        before = len(EXEC["batches"])
        try:
            make_news(cfg, a, c, lock, stories_path, data, plan)
        except SystemExit:
            pass
        except Exception as e:                      # make_news never got to report: count it as a crash
            err = f"{type(e).__name__}: {e}"[:300]
            log_error(f"batch {nb}", err, "continuing with the next batch", run=data["run"])
            EXEC["batches"].append(dict(ok=False, crashed=True, made=0, verified=0, needs=0, cost=0.0, video_dir=None,
                                        error=err))
        if len(EXEC["batches"]) == before:          # exited without a result line
            EXEC["batches"].append(dict(ok=False, crashed=True, made=0, verified=0, needs=0, cost=0.0, video_dir=None,
                                        error="batch ended without a result"))
        r = EXEC["batches"][-1]
        made += r["made"]
        if data.get("kind") == "knowledge":
            k_made += r["made"]
        if r.get("crashed"):
            crashed_in_row += 1
            log_error(f"batch {nb}", r.get("error") or "crashed", "continuing with the next batch"
                      if crashed_in_row < 2 else "stopping: 2 crashed batches in a row", video=r.get("video_dir"),
                      run=data["run"])
            if crashed_in_row >= 2:
                stop = "2 crashed batches in a row"; break
        else:
            crashed_in_row = 0
        print(f"[exec] batch {nb} done: {r['made']} videos ({r['verified']} verified); {made}/{n} so far", flush=True)
    batches = EXEC["batches"]
    EXEC = None
    finish_execution(a, c, exec_dir, n, made, batches, stop, t0)


def finish_execution(a, c, exec_dir, n, made, results, stop, t0):
    """End of one channel's execution (news batches or story videos): link ready/ + needs_review/ into the exec
    folder, log the execution (logs/news_execs.jsonl), rewrite the daily report and print ONE JSON line. Exits 1 if
    every run crashed, else 0."""
    from engine import news_logs
    folders = [b["video_dir"] for b in results if b.get("video_dir")]
    ready, needs_n = link_exec(exec_dir, a.channel, folders)
    ver = sum(b["verified"] for b in results); needs = sum(b["needs"] for b in results)
    cost = round(sum(b["cost"] for b in results), 4)
    all_crashed = bool(results) and all(b.get("crashed") for b in results)
    row = dict(date=a.date, time=f"{datetime.datetime.now():%H:%M:%S}", channel=a.channel, exec_dir=exec_dir,
               requested=n, videos_made=made, verified=ver, needs_review=needs, batches=len(results),
               crashed_batches=sum(1 for b in results if b.get("crashed")), cost_usd=cost,
               minutes=round((time.time() - t0) / 60, 1), folders=folders, stop=stop)
    with open(os.path.join(ROOT, "logs", "news_execs.jsonl"), "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    log("make", "execute-end", **row)
    report = news_logs.write_daily_report(a.date)
    if not getattr(a, "keep_cache", False):
        try:
            from engine import cache_clean
            FREED["bytes"] += cache_clean.sweep_auto()
        except Exception as e:
            print(f"[cache] sweep skipped: {type(e).__name__}: {e}", flush=True)
    try:
        from engine import cache_clean
        cache_total = cache_clean.total_bytes()
    except Exception:
        cache_total = 0
    print(f"[cache] frame-cache cleanup freed {FREED['bytes'] / 1e9:.2f} GB in this run; all frame caches now "
          f"{cache_total / 1e9:.2f} GB (cap {20:.0f} GB)", flush=True)
    print(f"[exec] {a.channel}: {made}/{n} videos made in {len(results)} run(s), {ver} verified ({ready} in "
          f"{exec_dir}/ready/{a.channel}), {needs} need review, ${cost:.2f}, {row['minutes']} min; stop: {stop}", flush=True)
    print(json.dumps(dict(channel=a.channel, ok=not all_crashed and made >= n, requested=n, videos_made=made, verified=ver,
                          needs_review=needs, runs=len(results), cost_usd=cost, folders=folders,
                          ready_dir=os.path.join(exec_dir, "ready", a.channel),
                          needs_review_dir=os.path.join(exec_dir, "needs_review", a.channel), report=report,
                          **({"stopped": stop} if stop != "done" else {})), ensure_ascii=False), flush=True)
    sys.exit(1 if all_crashed else 0)


def link_exec(exec_dir, channel, folders):
    """exec_<HHMM>/ready/<channel>/<videoN>_<video>/ and needs_review/<channel>/<videoN>_<video>/ (with REASONS.txt):
    hard links to every package of this execution. -> (ready count, needs_review count)"""
    counts = []
    for kind in ("ready", "needs_review"):
        out = os.path.join(ROOT, exec_dir, kind, channel)
        k = 0
        for f in folders:
            src = os.path.join(ROOT, f, kind)
            for vid in sorted(os.listdir(src)) if os.path.isdir(src) else []:
                dest = os.path.join(out, f"{os.path.basename(f)}_{vid}"); os.makedirs(dest, exist_ok=True)
                for name in os.listdir(os.path.join(src, vid)):
                    p, q = os.path.join(src, vid, name), os.path.join(dest, name)
                    if os.path.exists(q):
                        os.remove(q)
                    try:
                        os.link(p, q)
                    except OSError:
                        shutil.copy2(p, q)
                k += 1
        counts.append(k)
    return tuple(counts)


def simulate_execution(cfg, a, c, n):
    """--simulate: the batches an execution of --videos n would make, without Claude or rendering: real fresh fetches,
    plans, a pretend pick per batch recorded in a simulation ledger (news/<date>/<channel>/sim/, reset first; real runs
    never read it) so the next batch sees it. football: knowledge batches too (real Wikipedia fetch, cached)."""
    from engine import news
    shutil.rmtree(news.day_dir(a.channel, a.date, True), ignore_errors=True)
    made, nb, total_planned, stop, k_made, sim_topics = 0, 0, [], "done", 0, []
    cap = c.get("max_batches_per_run", 12)
    print(f"[simulate] {a.channel} --videos {n}: batches of {c.get('per_run', {}).get('shorts', 4) + 1}, max {cap} batches "
          f"(no Claude, no rendering)")
    first_real = news.next_run_number(a.channel, a.date)
    while made < n and nb < cap:
        run = first_real + nb
        if want_knowledge(c, n - made, k_made, made):
            from engine import football_knowledge as FK
            topic = FK.pick(exclude=sim_topics)
            data, _ = FK.candidates_for_knowledge(a.date, topic, run=run, sim=True)
            sim_topics.append(topic["key"])
            nb += 1; made += 2; k_made += 2; total_planned.append(2)
            src = data["stories"][0]["sources"]
            print(f"\n[simulate] batch {nb} = run {run}, KNOWLEDGE (share {c.get('knowledge_share')}): '{topic['title']}' "
                  f"({topic['category']}); Wikipedia: {', '.join(x['title'] for x in src)} "
                  f"({sum(len(x['summary']) for x in src)} chars)")
            print(f"[simulate]   plan: 2 videos = 1 landscape knowledge video ({c.get('knowledge_video', c['roundup'])['duration']} s) + 1 Short")
            log("make", "plan-knowledge", channel=a.channel, run=run, topic=topic["key"], simulated=True)
            continue
        data, _ = news.candidates_for_run(a.channel, a.date, run=run, sim=True)
        plan = plan_run(c, data, n - made)
        if plan["stories"] == 0:
            stop = "no fresh stories left"; break
        picked = pretend_pick(data, plan["stories"], c["news"].get("region_mix", {"india": 2, "global": 3}))
        nb += 1; made += plan["videos"]
        print(f"\n[simulate] batch {nb} = run {run}, focus '{data['focus']}': {len(data['stories'])} fresh candidates "
              f"({data['skipped_repeats']} repeats skipped{', ' + '; '.join(data['widened']) if data['widened'] else ''})")
        print(f"[simulate]   plan: {plan['videos']} videos = {'1 roundup + ' if plan['roundup'] else ''}{plan['stories']} Shorts"
              f"{' (roundup ' + str(plan['roundup_duration']) + ' s)' if plan.get('roundup_duration') else ''}"
              f"{'  [' + '; '.join(plan['notes']) + ']' if plan['notes'] else ''}")
        if plan["notes"]:
            log("make", "plan-fit", channel=a.channel, run=run, plan=plan, simulated=True)
        for s_ in picked:
            print(f"[simulate]   {s_['region']:<6} {s_['category']:<13} {'REPORTED ' if s_.get('reported') else ''}{s_['headline'][:85]}")
        news.record_used(a.channel, a.date, picked, run, f"(simulated batch {nb})", sim=True)
        total_planned.append(plan["videos"])
    print(f"\n[simulate] {nb} batch(es), {made}/{n} videos ({' + '.join(map(str, total_planned))}); stop: {stop}")
    log("make", "simulate-execution", channel=a.channel, requested=n, batches=nb, videos=made, stop=stop)
    print(json.dumps(dict(channel=a.channel, ok=True, simulated=True, requested=n, videos_made=0, planned=made,
                          batches=nb, verified=0, needs_review=0, cost_usd=0.0,
                          **({"stopped": stop} if stop != "done" else {})), ensure_ascii=False), flush=True)


def cleanup_media(video_dir, c):
    """After an OK run: delete the ProRes alpha clips (and the backup's temp files) of premiere/media/*; keep the
    .prproj, job.json, voice, music, bg.mp4, captions and the final videos. -> bytes freed"""
    if c.get("keep_media", False):
        return 0
    freed = 0
    media = os.path.join(ROOT, video_dir, "premiere", "media")
    for p in glob.glob(os.path.join(media, "*", "*.mov")) + glob.glob(os.path.join(media, "*", "ffmpeg_tmp", "*")) + \
            glob.glob(os.path.join(media, "*", "premiere_export.mp4")):
        try:
            freed += os.path.getsize(p); os.remove(p)
        except OSError:
            pass
    for d in glob.glob(os.path.join(media, "*", "ffmpeg_tmp")):
        try:
            os.rmdir(d)
        except OSError:
            pass
    return freed


def final_line(a, c, ok, made=0, verified=0, needs=0, cost=0.0, video_dir=None, error=None, **extra):
    """End of one batch: inside an execution (EXEC) the result is recorded for the execution's single JSON line and
    a short [batch] line is printed; on its own it prints the JSON line (n8n reads the last stdout line)."""
    from engine import news_logs
    try:
        news_logs.write_daily_report(a.date, a.channel)
    except Exception as e:  # a report problem never fails a run
        log("make", "daily-report-failed", error=str(e)[:200])
    res = dict(ok=ok, made=made, verified=verified, needs=needs, cost=round(cost, 4), video_dir=video_dir,
               crashed=bool(error), error=error, **extra)
    if EXEC is not None:
        EXEC["batches"].append(res)
        print(f"[batch] {json.dumps(res, ensure_ascii=False)}", flush=True)
    else:
        print(json.dumps(dict(ok=ok, videos_made=made, verified=verified, needs_review=needs, cost_usd=round(cost, 4),
                              ready_dir=os.path.join(video_dir, "ready") if video_dir else None,
                              report=os.path.join("logs", "daily", f"{a.date}.md"), **({"error": error} if error else {}),
                              **extra), ensure_ascii=False), flush=True)


def run_verify(video_dir, videos=None, use_claude=True):
    """python3 -m engine.news_verify (hard rules, independent check, gate, ready/needs_review sort) -> gate.json"""
    py = os.path.join(PY_BIN_DIR, "python3") if os.path.exists(os.path.join(PY_BIN_DIR, "python3")) else sys.executable
    cmd = [py, "-m", "engine.news_verify", video_dir] + (["--videos", ",".join(videos)] if videos else []) + \
          ([] if use_claude else ["--no-claude"])
    r = subprocess.run(cmd, cwd=ROOT, env=child_env(), capture_output=True, text=True)
    gp = os.path.join(ROOT, video_dir, "review", "gate.json")
    if r.returncode != 0 or not os.path.exists(gp):
        raise RuntimeError(f"verification failed: {(r.stderr or r.stdout).strip()[-400:]}")
    return json.load(open(gp))


def make_news(cfg, a, c, lock, stories_path, data, plan):
    """With the lock: reserve a folder, CREATE (one claude call) -> BUILD -> VERIFY (hard rules + independent check +
    gate) (+ FIX rounds for script-fixable failures, rebuilding ONLY the affected videos) -> record used stories ->
    FINISH (status.json) -> sort ready/ + needs_review/ -> clean media -> logs -> one JSON line. Exit 0 when the run
    finished (even with videos that need review), non-zero only for crashes."""
    from engine import news, news_check as NC, news_logs
    from engine.log import error as log_error
    from engine.news_build import clean_old_rounds
    video_dir = next_video_dir(a.date, a.channel)
    write_lock_holder(lock, video_dir)
    src = os.path.join(ROOT, video_dir, "src"); os.makedirs(src, exist_ok=True)
    shutil.copy(stories_path, os.path.join(src, "stories.json"))       # this run's candidates, frozen with the video
    json.dump(dict(plan, run=data["run"], focus=data["focus"]), open(os.path.join(src, "plan.json"), "w"), indent=1)
    prompt = news_prompt(cfg, c, a, video_dir, os.path.join(video_dir, "src", "stories.json"), data, plan)
    run_log = run_log_path(video_dir)
    open(run_log, "w").write(f"make.py {' '.join(sys.argv[1:])}\nstarted {datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n"
                             f"channel={a.channel} run={data['run']} focus={data['focus']} plan={plan} model={a.model}\n\n")
    print(f"[make] {a.channel} run {data['run']} -> {video_dir} (model: {a.model}, editor: {a.editor})\n"
          f"[make] log:   {os.path.relpath(run_log, ROOT)}", flush=True)
    log("make", "start", channel=a.channel, video=video_dir, model=a.model, kind="news", run=data["run"],
        focus=data["focus"], plan=plan, only=a.only, editor=a.editor)
    t_start, costs, visual = time.time(), [], []
    summary = dict(date=a.date, channel=a.channel, kind=data.get("kind") or "news", run=data["run"], video=video_dir,
                   focus=data["focus"], widened=data["widened"],
                   candidates=len(data["stories"]), fresh=data["fresh_stories"], updates=data["updates"],
                   skipped_repeats=data["skipped_repeats"], planned_videos=plan["videos"])
    total_cost = lambda: sum(x for _, x in costs)

    def write_summary(ok, made, error=None, **more):
        summary.update(ok=ok, videos=made, error=error, cost_usd=round(total_cost(), 4),
                       minutes=round((time.time() - t_start) / 60, 1), time=f"{datetime.datetime.now():%H:%M:%S}", **more)
        log("make", "run-summary", **summary)
        with open(os.path.join(ROOT, "logs", "news_runs.jsonl"), "a") as f:
            f.write(json.dumps(summary, ensure_ascii=False) + "\n")

    def made():
        vd = os.path.join(ROOT, video_dir)
        return int(os.path.exists(os.path.join(vd, "final.mp4"))) + \
            len([p for p in glob.glob(os.path.join(vd, "shorts", "short_*.mp4")) if re.search(r"short_\d+\.mp4$", p)])

    def crashed(err, step):
        log_error(step, err, "run stopped (status.json ok=false); later runs go on", video=video_dir, run=data["run"])
        write_summary(False, made(), err)
        final_line(a, c, False, made(), cost=total_cost(), video_dir=video_dir, error=err[:300] or "crashed")
    try:
        global ALLOWED_TOOLS, DENIED_TOOLS
        ALLOWED_TOOLS, DENIED_TOOLS = NEWS_ALLOWED, NEWS_DENIED
        _, res = claude_phase("CREATE", prompt, NEWS_CREATE_TURNS, a.model, run_log, video_dir, costs)
        visual += reported_issues(res)
        if missing_sources(video_dir):
            st = {"ok": False, "issues": [f"CREATE did not write src/script.json ({res.get('subtype')})"] + visual}
            json.dump(st, open(os.path.join(ROOT, video_dir, "status.json"), "w"))
            log("make", "end", video=video_dir, ok=False, issues=st["issues"], model=a.model,
                cost_usd=round(total_cost(), 4), minutes=round((time.time() - t_start) / 60, 1))
            crashed("CREATE wrote no script", "create")
            sys.exit(1)
        rebuild = a.only.split(",") if a.only else None      # None = every video of the plan
        verify_for, rnd = None, 0
        while True:
            label = str(rnd + 1)
            extra = ["--editor", a.editor] + (["--review-only"] if rebuild == [] else
                                              ["--only", ",".join(rebuild)] if rebuild else [])
            issues, crash = build(video_dir, run_log, label, "engine.news_build", extra)
            if crash and crash_kind(video_dir, crash) == "temporary":
                print(f"[make] build crashed ({crash_error(crash)}): looks temporary, rebuilding once in {RETRY_WAIT} s")
                log_error(f"build round {label}", crash_error(crash), f"rebuilding once in {RETRY_WAIT} s",
                          video=video_dir, run=data["run"])
                time.sleep(RETRY_WAIT)
                issues, crash = build(video_dir, run_log, f"{label}-retry", "engine.news_build", extra)
            if crash:
                try:            # stop_crashed writes status.json and exits 1; the JSON line still comes last
                    stop_crashed(video_dir, crash_error(crash), crash_kind(video_dir, crash), issues + visual, costs,
                                 t_start, a.model)
                finally:
                    crashed(crash_error(crash), f"build round {label}")
            # VERIFY: hard rules + independent check (only the videos built this round get a new check) + gate
            try:
                prev_cost = json.load(open(os.path.join(ROOT, video_dir, "review", "gate.json"))).get("verify_cost_usd", 0) \
                    if os.path.exists(os.path.join(ROOT, video_dir, "review", "gate.json")) else 0.0
                g = run_verify(video_dir, verify_for, use_claude=(rebuild != []))
                costs.append((f"VERIFY{rnd + 1}", max(0.0, g.get("verify_cost_usd", 0) - prev_cost)))
            except RuntimeError as e:
                log_error("verify", str(e), "videos stay unverified (needs_review)", video=video_dir, run=data["run"])
                g = {"videos": {}}
            fixable = list(dict.fromkeys(r for x in g["videos"].values() for r in x.get("fixable", [])))
            for v, x in g["videos"].items():
                print(f"[verify] {v}: {'VERIFIED' if x['verified'] else 'needs review: ' + '; '.join(x['reasons'])[:200]}")
            if not fixable or rnd == FIX_ROUNDS:
                break
            rnd += 1
            sp = os.path.join(ROOT, video_dir, "src", "script.json")
            before = NC.video_hashes(json.load(open(sp)))
            fp = NEWS_FIX_PROMPT.format(video_dir=video_dir, issues="\n".join(f"- {x}" for x in fixable),
                                        stories=os.path.join(video_dir, "src", "stories.json"))
            _, res = claude_phase(f"FIX{rnd}", fp, FIX_TURNS, a.model, run_log, video_dir, costs)
            visual = reported_issues(res) or visual
            rp = NC.rebuild_plan(fixable, before, json.load(open(sp)))
            for v in rp["rebuild"]:
                log("make", "video", video=video_dir, part=v, action="rebuilt", round=rnd + 1, why=rp["why"][v])
                print(f"[make] {v}: rebuilt ({rp['why'][v]})", flush=True)
            for v in rp["kept"]:
                log("make", "video", video=video_dir, part=v, action="unchanged, kept", round=rnd + 1)
                print(f"[make] {v}: unchanged, kept", flush=True)
            rebuild, verify_for = rp["rebuild"], rp["rebuild"]
        # the stories this run used (never remade without new information)
        script = json.load(open(os.path.join(ROOT, video_dir, "src", "script.json")))
        by_id = {s["id"]: s for s in data["stories"]}
        used = [by_id[s["id"]] for s in script.get("stories", []) if s.get("id") in by_id]
        if data.get("kind") == "knowledge":
            if made():
                from engine import football_knowledge as FK
                FK.record(data["topic"], video_dir, a.date, script.get("title"))
        elif used and made():
            news.record_used(a.channel, a.date, used, data["run"], video_dir)
        summary["used"] = len(used)
        st = finish(video_dir, visual)
    except KeyboardInterrupt:
        log("make", "ABORTED", video=video_dir, reason="stopped with Ctrl-C", cost_usd=round(total_cost(), 4))
        log_error("run", "stopped with Ctrl-C", "nothing more", video=video_dir, run=data["run"])
        sys.exit(130)
    s = history._load_script(os.path.join(ROOT, video_dir)) or {}
    if history.record(os.path.join(ROOT, video_dir)):
        log("history", "record", video=video_dir, title=s.get("title"))
    n_made = made()
    want = len(a.only.split(",")) if a.only else plan["videos"]
    freed = 0
    if n_made >= want:                       # the run finished: old build rounds + alpha clips can go
        freed = clean_old_rounds(os.path.join(ROOT, video_dir), c.get("keep_media", False)) + cleanup_media(video_dir, c)
    if freed:
        log("make", "media-cleaned", video=video_dir, freed_mb=round(freed / 1e6))
    gv = st.get("videos", {})
    n_ver = sum(1 for x in gv.values() if x["verified"])
    total = round(total_cost(), 4)
    log("make", "end", video=video_dir, ok=st.get("ok"), verified=st.get("verified"), needs_review=st.get("needs_review"),
        title=s.get("title"), model=a.model, renderers=st.get("renderers"), cost_usd=total,
        cost_by_phase={k: round(v, 4) for k, v in costs}, minutes=round((time.time() - t_start) / 60, 1))
    write_summary(bool(st.get("ok")), n_made, verified=n_ver, needs_review=len(gv) - n_ver, fix_rounds=rnd)
    try:
        news_logs.append_videos_csv(news_logs.video_rows(video_dir, data["run"], total))
    except Exception as e:
        log_error("videos.csv", f"{type(e).__name__}: {e}", "row(s) not written", video=video_dir, run=data["run"])
    print(f"[make] status: {json.dumps(st)}\n[make] videos: {n_made} in {video_dir} ({n_ver} verified -> ready/, "
          f"{len(gv) - n_ver} -> needs_review/){f'; cleaned {freed / 1e9:.1f} GB of media' if freed else ''}\n"
          f"[make] cost:   ${total} ({', '.join(f'{k} ${v:.3f}' for k, v in costs)})")
    final_line(a, c, True, n_made, n_ver, len(gv) - n_ver, total, video_dir)
    sys.exit(0)


def today_report(cfg, channels, date):
    """--today: per channel: videos made, verified (ready/) vs needs review, runs, crashes, cost; then the executions."""
    from engine import news_logs
    rows_all, runs_all, execs = news_logs.day_rows(date), news_logs.day_runs(date), news_logs.day_execs(date)
    print(f"{date}")
    print(f"  {'channel':<16} {'made':>5} {'verified':>9} {'review':>7} {'runs':>5} {'crashed':>8} {'cost':>9}")
    tot = [0, 0, 0, 0, 0, 0.0]
    for ch in channels:
        rows = [r for r in rows_all if r["channel"] == ch]
        runs = [r for r in runs_all if r["channel"] == ch]
        if ch in NEWS_CHANNELS:
            v = videos_today(date, ch)
            made = max(v["total"], len(rows))
        else:
            made = len(rows)
        ver = sum(r["verified"] == "yes" for r in rows)
        cost = sum(r.get("cost_usd", 0) for r in runs)
        crashed = sum(1 for r in runs if r.get("error"))
        for k, x in enumerate((made, ver, len(rows) - ver, len(runs), crashed, cost)):
            tot[k] += x
        print(f"  {ch:<16} {made:>5} {ver:>9} {len(rows) - ver:>7} {len(runs):>5} {crashed:>8} {'$%.2f' % cost:>9}")
    print(f"  {'total':<16} {tot[0]:>5} {tot[1]:>9} {tot[2]:>7} {tot[3]:>5} {tot[4]:>8} {'$%.2f' % tot[5]:>9}")
    for e in execs:
        if e["channel"] in channels:
            print(f"    {e['time']} {e['channel']:<15} --videos {e['requested']}: made {e['videos_made']} ({e['verified']} "
                  f"verified, {e['needs_review']} need review), ${e['cost_usd']:.2f}, {e['minutes']} min -> {e['exec_dir']}"
                  + (f"  [stopped: {e['stop']}]" if e.get("stop") != "done" else ""))
    print(f"  daily report: {news_logs.write_daily_report(date)}")


# ---------------------------------------------------------------- --all
def run_all(cfg, a, active):
    """make.py --all: every active channel in execution_order, its videos_per_execute (or --videos for each), under ONE
    lock, into ONE exec folder. Each channel runs as a child make.py (MAKE_LOCK_HELD=1); a crashed channel is logged
    and the next one starts. Last stdout line: ONE JSON object (per channel + totals)."""
    from engine.log import error as log_error
    order = [ch for ch in cfg.get("execution_order", list(active)) if ch in active]
    order += [ch for ch in active if ch not in order]
    want = {ch: a.videos or active[ch].get("videos_per_execute", 2) for ch in order}
    t0 = time.time()
    if a.simulate:
        print(f"[all] SIMULATION of one --all execution: {sum(want.values())} videos "
              f"({', '.join(f'{ch} {n}' for ch, n in want.items())}); no Claude, no rendering, no lock", flush=True)
    lock = None
    if not a.simulate and not a.dry_run:
        try:
            lock = acquire_queue_lock("all")
        except KeyboardInterrupt:
            sys.exit(130)
    exec_dir = exec_dir_for(a.date)
    results = {}
    try:
        for ch in order:
            if lock:
                write_lock_holder(lock, f"{exec_dir} ({ch})")
            cmd = [sys.executable, os.path.join(ROOT, "make.py"), ch, "--videos", str(want[ch]), "--date", a.date,
                   "--model", a.model, "--editor", a.editor, "--renderer", a.renderer, "--exec-dir", exec_dir]
            cmd += ["--simulate"] if a.simulate else (["--dry-run"] if a.dry_run else [])
            cmd += ["--keep-cache"] if a.keep_cache else []
            print(f"\n[all] ===== {ch}: {want[ch]} video(s) =====", flush=True)
            log("make", "all-channel-start", channel=ch, videos=want[ch], exec_dir=exec_dir, simulate=a.simulate)
            last = None
            try:
                p = subprocess.Popen(cmd, cwd=ROOT, env=dict(os.environ, MAKE_LOCK_HELD="1"), stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True, bufsize=1)
                for line in p.stdout:
                    print(line, end="", flush=True)
                    if line.lstrip().startswith("{") and '"channel"' in line:
                        last = line
                rc = p.wait()
            except KeyboardInterrupt:
                log("make", "ABORTED", channel=ch, reason="stopped with Ctrl-C during --all")
                raise
            except Exception as e:
                rc, last = -1, None
                log_error(f"--all {ch}", f"{type(e).__name__}: {e}", "continuing with the next channel")
            r = None
            if last:
                try:
                    r = json.loads(last)
                except ValueError:
                    r = None
            if r is None:
                r = dict(channel=ch, ok=False, requested=want[ch], videos_made=0, verified=0, needs_review=0, cost_usd=0.0,
                         error=f"channel crashed (exit {rc}) before its result line")
                if not a.simulate and not a.dry_run:
                    log_error(f"--all {ch}", r["error"], "continuing with the next channel")
            results[ch] = r
    except KeyboardInterrupt:
        sys.exit(130)
    finally:
        if lock:
            release_queue_lock(lock)
    from engine import news_logs
    report = news_logs.write_daily_report(a.date)
    tot = dict(requested=sum(r.get("requested", 0) for r in results.values()),
               videos_made=sum(r.get("videos_made", 0) for r in results.values()),
               verified=sum(r.get("verified", 0) for r in results.values()),
               needs_review=sum(r.get("needs_review", 0) for r in results.values()),
               cost_usd=round(sum(r.get("cost_usd", 0) or 0 for r in results.values()), 4))
    mins = round((time.time() - t0) / 60, 1)
    log("make", "all-end", exec_dir=exec_dir, minutes=mins, simulate=a.simulate, **tot,
        channels={ch: dict(made=r.get("videos_made"), verified=r.get("verified"), ok=r.get("ok")) for ch, r in results.items()})
    print(f"\n[all] done in {mins} min: {tot['videos_made']}/{tot['requested']} videos, {tot['verified']} verified, "
          f"{tot['needs_review']} need review, ${tot['cost_usd']:.2f}" + (" (simulated)" if a.simulate else ""), flush=True)
    per = {ch: {k: r.get(k) for k in ("ok", "requested", "videos_made", "verified", "needs_review", "cost_usd", "ready_dir",
                                      "needs_review_dir", "error", "stopped", "planned") if r.get(k) is not None}
           for ch, r in results.items()}
    print(json.dumps(dict(ok=all(r.get("ok") for r in results.values()), simulated=bool(a.simulate), exec_dir=exec_dir,
                          channels=per, total=tot, minutes=mins, report=report), ensure_ascii=False), flush=True)
    sys.exit(0 if any(r.get("videos_made") for r in results.values()) or a.simulate or a.dry_run else 1)


# ---------------------------------------------------------------- main
def main():
    cfg = yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))
    chans = cfg["channels"]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("channel", nargs="?", help=" | ".join(k for k, c in chans.items() if not c.get("retired")))
    ap.add_argument("topic", nargs="?", default=None, help="kids: topic; horror: sub-genre (default: the rotation)")
    ap.add_argument("--all", action="store_true", help="every active channel (execution_order, videos_per_execute)")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"Claude model (default {DEFAULT_MODEL}; e.g. opus)")
    ap.add_argument("--renderer", choices=["auto", "2d", "blender"], default="auto",
                    help="story channels: auto (default) = blender if the host has a 3D model and Blender is installed")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--only", help="news: build only these videos (roundup | short_N, comma-separated)")
    ap.add_argument("--editor", choices=["auto", "premiere", "ffmpeg"], default="auto",
                    help="news/football: auto (default) = Premiere when its bridge answers, else the FFmpeg backup")
    ap.add_argument("--check-premiere", action="store_true", help="test the Premiere bridge with a 5-second sequence")
    ap.add_argument("--install-premiere", action="store_true", help="link the News Bridge panel into Premiere")
    ap.add_argument("--plan", action="store_true", help="kids channels: show the next 10 planned videos (topic plan)")
    ap.add_argument("--dry-run", action="store_true", help="print the CREATE prompt, don't run anything")
    ap.add_argument("--simulate", action="store_true",
                    help="what an execution would make, without Claude or rendering (news: real fetch + pretend picks "
                         "in a separate simulation ledger; story channels: topics/sub-genres + ledger)")
    ap.add_argument("--today", action="store_true", help="today's totals per channel")
    ap.add_argument("--videos", type=int, default=None,
                    help="NEW videos to make in this execution (default channels.yaml videos_per_execute)")
    ap.add_argument("--exec-dir", default=None, help=argparse.SUPPRESS)   # set by --all: the shared exec folder
    ap.add_argument("--keep-cache", action="store_true",
                    help="keep every video's .work/blender frame cache (debugging); default: deleted once a video is ready")
    ap.add_argument("--clean-cache", action="store_true",
                    help="list the frame caches in output/ that the cleanup rules allow deleting, then delete after a yes")
    ap.add_argument("--yes", action="store_true", help=argparse.SUPPRESS)  # --clean-cache without the question
    a = ap.parse_args()
    if a.clean_cache:
        return clean_cache_command(a.yes)
    NEWS_CHANNELS.update(k for k, c in chans.items() if c.get("kind") == "news")
    active = {k: c for k, c in chans.items() if not c.get("retired")}
    if a.install_premiere or a.check_premiere:
        from engine import premiere
        if a.install_premiere:
            premiere.install()
        if a.check_premiere:
            sys.exit(0 if premiere.check() else 1)
        return
    if a.today:
        return today_report(cfg, [a.channel] if a.channel else list(active), a.date)
    if a.plan:
        from engine import topic_plan
        for k in [a.channel] if a.channel else list(topic_plan.load()):
            topic_plan.show(k)
        return
    if a.all:
        return run_all(cfg, a, active)
    if a.list or not a.channel:
        print(f"{'channel':<16} {'name':<22} {'engine':<47} content")
        for k in [x for x in cfg.get("execution_order", []) if x in active] + [x for x in active if x not in cfg.get("execution_order", [])]:
            c = active[k]
            print(f"{k:<16} {c['name']:<22} {c.get('engine', c.get('kind', '')):<47} {c.get('content', '')}"
                  f"  [{c.get('videos_per_execute', 2)}/execution]")
        retired = [k for k, c in chans.items() if c.get("retired")]
        if retired:
            print(f"retired (refused): {', '.join(retired)}")
        return
    if a.channel not in chans:
        sys.exit(f"unknown channel '{a.channel}'. Choose one of: {', '.join(active)}")
    c = chans[a.channel]
    if c.get("retired"):
        sys.exit(f"channel '{a.channel}' is retired. Active channels: {', '.join(active)}. Its code, assets and history are "
                 f"kept; to bring it back, remove `retired: true` from channels.yaml.")
    if c.get("kind") == "news":
        return news_main(cfg, a, c)
    return story_main(cfg, a, c)


# ---------------------------------------------------------------- story channels (kids, horror)
FREED = {"bytes": 0}   # frame-cache bytes deleted in this run (engine/cache_clean.py)


def clean_cache_command(yes=False):
    """python3 make.py --clean-cache: the same rules as the automatic cleanup, for the videos already in output/."""
    from engine import cache_clean
    rows = cache_clean.candidates()
    dele = [r for r in rows if r[1]]
    for vd, ok, why, size in rows:
        print(f"  {'DELETE' if ok else 'keep  '} {size / 1e9:6.2f} GB  {os.path.relpath(vd, ROOT)}/.work/blender  ({why})")
    tot = sum(r[3] for r in dele)
    print(f"\n{len(dele)} frame cache(s) to delete, {tot / 1e9:.2f} GB in total; {len(rows) - len(dele)} kept.")
    if not dele:
        return
    if not yes:
        try:
            ans = input("Delete them? Type yes: ").strip().lower()
        except EOFError:
            ans = ""
        if ans != "yes":
            print("Nothing deleted."); return
    freed = sum(cache_clean.clean(vd, why) for vd, ok, why, size in dele)
    log("make", "clean-cache", videos=[os.path.relpath(r[0], ROOT) for r in dele], freed_bytes=freed)
    print(f"Deleted {len(dele)} frame cache(s): {freed / 1e9:.2f} GB freed.")


STORY = None     # while a story execution runs: {"results": [...]} (make_video records each video there)


def story_main(cfg, a, c):
    """kids-cartoon / kids-education / horror: N NEW videos (--videos N, default videos_per_execute)."""
    host_blend = os.path.join(ROOT, "assets", "blender", f"{c['host']['module']}.blend")
    if a.renderer == "auto":
        a.renderer = c.get("renderer") or ("blender" if os.path.exists(host_blend) and os.path.exists(BLENDER_BIN) else "2d")
    if a.renderer == "blender" and not a.simulate:
        if not os.path.exists(host_blend):
            sys.exit(f"--renderer blender needs a 3D host: {os.path.relpath(host_blend, ROOT)} does not exist")
        if not os.path.exists(BLENDER_BIN):
            sys.exit(f"--renderer blender: Blender not found at {BLENDER_BIN}")
    n = a.videos or c.get("videos_per_execute", 2)
    horror = c.get("format") == "horror"
    if a.simulate:
        return simulate_story(cfg, a, c, n)
    if a.dry_run:  # no lock, no folder: shows what the next run would be asked
        _, prompt, _ = create_prompt(cfg, a, c, peek_video_dir(a.date, a.channel), random.Random(), teaser=horror and n >= 2)
        print(prompt)
        print(f"\n[dry-run] CREATE prompt: {len(prompt)} chars, ~{len(prompt) // 4} tokens", file=sys.stderr)
        return
    try:
        lock = acquire_queue_lock(a.channel)
    except KeyboardInterrupt:
        log("make", "ABORTED", channel=a.channel, reason="stopped with Ctrl-C while waiting for another run")
        sys.exit(130)
    try:
        story_execute(cfg, a, c, lock, n)
    finally:
        release_queue_lock(lock)


def story_units(c, n):
    """[(teaser?, videos)] for n videos: horror = story + teaser (2) while 2+ are left, else the story alone."""
    out, left = [], n
    while left > 0:
        if c.get("format") == "horror" and left >= 2:
            out.append((True, 2)); left -= 2
        else:
            out.append((False, 1)); left -= 1
    return out


def simulate_story(cfg, a, c, n):
    """--simulate for a story channel: the videos one execution would make (topic / sub-genre, renderer, ledger)."""
    rng = random.Random(0)
    units = story_units(c, n)
    used_n = {history.norm(t) for t in history.used_topics(a.channel)}
    from engine import topic_plan
    fresh = [p["topic"] for p in topic_plan.upcoming(a.channel, n)] or \
        [t for t in c.get("topic_ideas", []) if history.norm(t) not in used_n]
    ledger = history.entries(a.channel)
    subs = c.get("sub_genres") or []
    nxt = next_sub_genre(a.channel, c) if subs else None
    print(f"[simulate] {a.channel}: --videos {n} -> {len(units)} CREATE call(s), renderer {a.renderer}, "
          f"ledger {len(ledger)} earlier stories (the prompt gets the last {LEDGER_IN_PROMPT})")
    planned = []
    for k, (teaser, vids) in enumerate(units, 1):
        if c.get("format") == "horror":
            sub = subs[(subs.index(nxt) + k - 1) % len(subs)] if subs else "?"
            what = f"sub-genre '{sub}': 1 landscape story ({c['duration'][0]}-{c['duration'][1]} s, {c['scenes']} scenes)" + \
                   (f" + 1 vertical teaser Short ({c.get('short_duration', [40, 55])[0]}-{c.get('short_duration', [40, 55])[1]} s)"
                    if teaser else " (no teaser: 1 video left)")
        else:
            topic = a.topic or (fresh[k - 1] if k <= len(fresh) else  # like a real run: each video is in the ledger
                                "a NEW topic invented by CREATE (all ideas used)")   # before the next one picks
            same = sum(1 for e in ledger if history.norm(e.get("topic")) == history.norm(topic))
            what = f"topic '{topic}'" + (f" (made {same}x before: needs a new setting, side character and lesson)" if same else " (new topic)") + \
                   f": 1 video ({c['duration'][0]}-{c['duration'][1]} s, {c['scenes']} scenes)"
        planned.append(vids)
        print(f"[simulate]   video {k}: {what}")
    made = sum(planned)
    print(f"[simulate] {made}/{n} videos; checks: ledger (+ Haiku judge, rewrite max {REWRITE_TRIES}x), review, "
          f"{'made-for-kids rules + ' if c.get('made_for_kids') else ''}Haiku safety gate")
    print(json.dumps(dict(channel=a.channel, ok=True, simulated=True, requested=n, videos_made=0, planned=made, verified=0,
                          needs_review=0, cost_usd=0.0), ensure_ascii=False), flush=True)


def story_execute(cfg, a, c, lock, n):
    """One video (kids) or story + teaser (horror) at a time until n videos exist; a crashed one is logged and the
    next starts (2 crashed in a row -> stop). Then the exec folder, logs and ONE JSON line (finish_execution)."""
    global STORY
    from engine.log import error as log_error
    t0 = time.time()
    exec_dir = a.exec_dir or exec_dir_for(a.date)
    STORY = {"results": []}
    made, crashed_in_row, stop = 0, 0, "done"
    units = story_units(c, n)
    print(f"[exec] {a.channel}: {n} new videos in {len(units)} run(s) -> {exec_dir}/ready/{a.channel}", flush=True)
    log("make", "execute-start", channel=a.channel, requested=n, exec_dir=exec_dir, runs=len(units))
    for k, (teaser, _) in enumerate(units, 1):
        before = len(STORY["results"])
        try:
            make_video(cfg, a, c, lock, teaser=teaser)
        except SystemExit:
            pass
        except Exception as e:
            log_error(f"{a.channel} video {k}", f"{type(e).__name__}: {e}", "continuing with the next video")
        if len(STORY["results"]) == before:
            vd = STORY.get("video_dir")
            err = "the run stopped before its result"
            try:
                err = "; ".join(json.load(open(os.path.join(ROOT, vd, "status.json"))).get("issues", []))[:300] or err
            except (OSError, ValueError, TypeError):
                pass
            STORY["results"].append(dict(ok=False, crashed=True, made=0, verified=0, needs=0,
                                         cost=STORY.get("cost", 0.0), video_dir=vd, error=err))
            log_error(f"{a.channel} video {k}", err, "continuing with the next video", video=vd)
        r = STORY["results"][-1]
        if r.get("crashed") and r.get("video_dir"):      # no video came out of this topic plan entry: plan it again
            from engine import topic_plan
            p = topic_plan.of_video(os.path.join(ROOT, r["video_dir"]))
            if p:
                print(f"[plan] {p['id']}: no video made, now {topic_plan.release(a.channel, p['id'])}", flush=True)
        made += r["made"]
        crashed_in_row = crashed_in_row + 1 if r.get("crashed") else 0
        print(f"[exec] {a.channel} run {k}/{len(units)} done: {r['made']} video(s) ({r['verified']} verified); "
              f"{made}/{n} so far", flush=True)
        if crashed_in_row >= 2:
            stop = "2 crashed runs in a row"; break
    results = STORY["results"]
    STORY = None
    finish_execution(a, c, exec_dir, n, made, results, stop, t0)


def make_video(cfg, a, c, lock, teaser=False):
    """With the queue lock held: reserve a folder, CREATE -> SCRIPT STAGE (script_gate; REWRITE max 2x per kind; a
    script that still fails is never rendered) -> STAGING -> BUILD (+ FIX) -> FINISH (status.json) -> VERIFY (story_verify gate, ready/ + needs_review/) -> ledger record,
    videos.csv, run summary. Records its result in STORY (crashes exit through stop_crashed: story_execute catches)."""
    from engine import news_logs, script_gate, story_verify, topic_plan
    from engine.log import error as log_error
    video_dir = next_video_dir(a.date, a.channel)    # this run's own new folder
    STORY["video_dir"], STORY["cost"] = video_dir, 0.0
    write_lock_holder(lock, video_dir)
    horror = c.get("format") == "horror"
    topic, prompt, entry = create_prompt(cfg, a, c, video_dir, random.Random(), teaser=teaser)
    os.makedirs(os.path.join(ROOT, video_dir, "src"), exist_ok=True)
    json.dump(dict(channel=a.channel, topic=topic, teaser=teaser, renderer=a.renderer, plan=entry),
              open(os.path.join(ROOT, video_dir, "src", "plan.json"), "w"), indent=1, ensure_ascii=False)
    if entry:
        topic_plan.mark(a.channel, entry["id"], "used", video_dir)
        print(f"[plan] {topic_plan.describe(entry)}", flush=True)
    run_log = run_log_path(video_dir)
    open(run_log, "w").write(f"make.py {' '.join(sys.argv[1:])}\nstarted {datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n"
                             f"channel={a.channel} topic={topic} renderer={a.renderer} model={a.model}\n\n")
    print(f"[make] {a.channel} -> {video_dir} ({'sub-genre' if horror else 'topic'}: {topic}; renderer: {a.renderer}, "
          f"model: {a.model})\n[make] log:   {os.path.relpath(run_log, ROOT)}", flush=True)
    log("make", "start", channel=a.channel, topic=topic, video=video_dir, renderer=a.renderer, model=a.model,
        run_log=run_log, teaser=teaser, argv=" ".join(sys.argv[1:]))
    t_start, costs, visual = time.time(), [], []
    total_cost = lambda: round(sum(x for _, x in costs), 4)
    vd = os.path.join(ROOT, video_dir)
    os.environ["MAKE_VIDEO_DIR"] = vd          # engine checks (haiku.py) mark waiting_usage_limit + count calls here

    def summary(ok, n_made, error=None, **more):
        row = dict(date=a.date, channel=a.channel, kind="story", run=os.path.basename(video_dir), video=video_dir,
                   focus=topic, widened=[], candidates=None, ok=ok, videos=n_made, error=error, cost_usd=total_cost(),
                   cost_by_phase={k: round(v, 4) for k, v in costs}, minutes=round((time.time() - t_start) / 60, 1),
                   time=f"{datetime.datetime.now():%H:%M:%S}", **more)
        with open(os.path.join(ROOT, "logs", "news_runs.jsonl"), "a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    try:
        subprocess.run([os.path.join(PY_BIN_DIR, "python3") if os.path.exists(PY_BIN_DIR) else sys.executable,
                        "-m", "engine.gen_api"], cwd=ROOT, env=child_env(), capture_output=True, text=True)
        # ---- CREATE
        _, res = claude_phase("CREATE", prompt, CREATE_TURNS, a.model, run_log, video_dir, costs)
        STORY["cost"] = total_cost()
        visual += reported_issues(res)
        missing = missing_sources(video_dir)
        if missing:
            st = {"ok": False, "issues": [f"CREATE did not write {', '.join(missing)} ({res.get('subtype')})"] + visual}
            json.dump(st, open(os.path.join(vd, "status.json"), "w"))
            log("make", "end", video=video_dir, ok=False, issues=st["issues"], model=a.model, cost_usd=total_cost())
            summary(False, 0, st["issues"][0])
            STORY["results"].append(dict(ok=False, crashed=True, made=0, verified=0, needs=0, cost=total_cost(),
                                         video_dir=video_dir, error=st["issues"][0]))
            return
        # ---- SCRIPT STAGE: everything that can be checked from the script alone, before the staging precheck and any
        #      render: repeats + similarity, show rules, description vs scenes, safety (engine/script_gate.py)
        gate_log = []
        ledger_note = lambda: ("\nKeep the topic plan's values too, whatever else changes:\n" + topic_plan.prompt_note(entry)) \
            if entry else ""

        def script_stage(label, tries):
            """Check the script; send it back to Claude with the reason (at most `tries` times per kind of problem).
            -> True when it passes everything. Haiku answers are kept per script, so an unchanged one costs nothing."""
            nonlocal visual
            used = dict.fromkeys(script_gate.KINDS, 0)
            while True:
                r = script_gate.run(vd)
                costs.append(("SCRIPTCHECK", r["cost"]))
                kind = next((k for k in script_gate.KINDS if r["issues"][k]), None)
                found = r["issues"][kind] if kind else []
                sim = r["similarity"] or {}
                gate_log.append(dict(before=label, ok=r["ok"], kind=kind, issues=found[:12], n=len(found),
                                     similarity=sim.get("score"), closest=sim.get("closest"), judge_max=sim.get("judge_max"),
                                     error=r["error"], sent_back=bool(kind and used[kind] < tries)))
                log("verify", "script-stage", video=video_dir, **{k: v for k, v in gate_log[-1].items()}, cost_usd=r["cost"])
                print(f"[script-stage] {'ok' if r['ok'] else (kind or 'check error') + ': ' + ('; '.join(found) or str(r['error']))[:400]}"
                      + (f" | similarity {sim.get('score')}/100 (max {sim.get('max_allowed')}) vs {sim.get('closest')}" if sim else ""),
                      flush=True)
                if r["ok"] or not kind or used[kind] >= tries:
                    return r["ok"]
                used[kind] += 1
                lines = "\n".join(f"- {x}" for x in found[:40])
                if kind == "duplicate":
                    pr = REWRITE_PROMPT.format(video_dir=video_dir, topic=topic, issues=lines, plan=ledger_note(),
                                               ledger=history.summary(a.channel, LEDGER_IN_PROMPT))
                else:
                    pr = {"show": SHOW_PROMPT, "description": DESC_PROMPT, "safety": PRECHECK_PROMPT}[kind].format(
                        video_dir=video_dir, issues=lines)
                name = {"duplicate": "REWRITE", "show": "REWRITE-SHOW", "description": "REWRITE-DESC", "safety": "SCRIPTFIX"}[kind]
                _, res = claude_phase(f"{name}{used[kind]}", pr, FIX_TURNS, a.model, run_log, video_dir, costs)
                visual = reported_issues(res) or visual

        def refuse():
            """The script still fails: nothing is rendered. status.json says why (story_execute frees the plan entry)."""
            r = json.load(open(os.path.join(vd, "review", "script_gate.json")))
            why = [f"{k}: {x}" for k in script_gate.KINDS for x in r["issues"][k]] or [f"script check did not answer: {r['error']}"]
            st = dict(ok=False, state="script_rejected", rendered=False, issues=why, similarity=r["similarity"],
                      script_stage=gate_log, minutes=round((time.time() - t_start) / 60, 1), cost_usd=total_cost())
            json.dump(st, open(os.path.join(vd, "status.json"), "w"), indent=1, ensure_ascii=False)
            log("make", "end", video=video_dir, ok=False, rendered=False, issues=why[:6], model=a.model, cost_usd=total_cost())
            log_error("script stage", "; ".join(why)[:300], "not rendered", video=video_dir)
            print(f"[make] NOT RENDERED: the script failed the script stage ({'; '.join(why)[:300]})\n"
                  f"[make] cost:   ${total_cost()}", flush=True)
            STORY["cost"] = total_cost()
            summary(False, 0, why[0])
            STORY["results"].append(dict(ok=False, crashed=True, made=0, verified=0, needs=0, cost=total_cost(),
                                         video_dir=video_dir, error="script rejected before rendering: " + why[0]))

        if not script_stage("staging", REWRITE_TRIES):
            return refuse()
        # ---- STAGING (kids Shorts in 3D): Blender stages every scene and runs the staging precheck before anything is
        #      rendered; a scene it cannot fix goes back to Claude (REWRITE-STAGE, max STAGE_TRIES), not to the render
        staging_log = []

        def stage_scenes(label):
            """Stage every scene in Blender (nothing rendered); scenes the precheck cannot fix go back to Claude.
            Runs before the first build and again after every FIX (a FIX changes stages; unchanged scenes are
            cached, so a re-stage costs seconds). Each rewrite passes the script stage again first.
            -> False when a rewritten script no longer passes the script stage."""
            nonlocal visual
            if not (c.get("kind") == "story" and c.get("format") != "horror" and a.renderer in ("auto", "blender")):
                return True
            try:
                sj = json.load(open(os.path.join(vd, "src", "script.json")))
                if (sj.get("template") or "").upper() != "STORY_ADVENTURE" or sj.get("renderer", "blender") != "blender":
                    return True
                for attempt in range(STAGE_TRIES + 1):
                    stg = staging_pass(video_dir, run_log)
                    fails = (stg or {}).get("failed") or {}
                    print(f"[staging] {stg.get('checked', 0) if stg else 0} scenes staged, "
                          f"{stg.get('fixed', 0) if stg else 0} fixed by the precheck, "
                          f"{len(fails)} cannot be staged" + (f": scenes {', '.join(map(str, fails))}" if fails else ""),
                          flush=True)
                    staging_log.append(dict(before=label, attempt=attempt + 1, **(stg or {})))
                    if not stg or not fails or attempt == STAGE_TRIES:
                        break
                    sp = STAGE_PROMPT.format(video_dir=video_dir, issues="\n".join(
                        f"- scene {k}: " + "; ".join(v) for k, v in fails.items()))
                    _, res = claude_phase(f"REWRITE-STAGE{len(staging_log)}", sp, FIX_TURNS, a.model, run_log, video_dir, costs)
                    visual = reported_issues(res) or visual
                    if not script_stage("staging again", 1):
                        return False
            except Exception as e:
                log_error("staging", f"{type(e).__name__}: {e}", "skipped (the build still prechecks each scene)",
                          video=video_dir)
            return True

        if not stage_scenes("build 1"):
            return refuse()
        # ---- BUILD (+ FIX rounds, only for content issues; a crash goes to Claude only if it is in this video's
        #      own code; a temporary one is rebuilt once without Claude)
        retried, rnd = False, 0
        while True:
            issues, crash = build(video_dir, run_log, str(rnd + 1))
            if crash and not retried and crash_kind(video_dir, crash) == "temporary":
                retried = True
                log("make", "build-retry", video=video_dir, round=rnd + 1, wait_s=RETRY_WAIT, error=crash_error(crash))
                print(f"[make] build crashed ({crash_error(crash)}): looks temporary, rebuilding once in {RETRY_WAIT} s",
                      flush=True)
                time.sleep(RETRY_WAIT)
                issues, crash = build(video_dir, run_log, f"{rnd + 1}-retry")
            found = "review"
            if crash:
                kind = crash_kind(video_dir, crash)
                if kind != "fixable" or rnd == FIX_ROUNDS:
                    STORY["cost"] = total_cost()
                    summary(False, 0, crash_error(crash))
                    stop_crashed(video_dir, crash_error(crash), kind, issues + visual, costs, t_start, a.model)
                issues = [f"the build crashed in this video's own code ({own_frames(video_dir, crash)[-1]}): "
                          f"{crash_error(crash)}"]
                found = "crash"
            if not issues or rnd == FIX_ROUNDS:
                break
            # the Claude usage limit: the vision check and FIX cannot run, so further builds only waste renders
            lim = next((x for x in issues if re.search(r"hit your .{0,20}limit|usage limit", x, re.I)), None)
            if lim:
                STORY["cost"] = total_cost()
                summary(False, 0, "usage limit reached")
                stop_crashed(video_dir, f"usage limit reached ({lim[-60:]}): rerun this video after the reset",
                             "usage_limit", issues + visual, costs, t_start, a.model)
            why = not_for_claude(video_dir, issues, a.renderer)
            if why:  # a crash, not a FIX
                STORY["cost"] = total_cost()
                summary(False, 0, why)
                stop_crashed(video_dir, why, "fatal", issues + visual, costs, t_start, a.model)
            rnd += 1
            keep = os.path.join(vd, ".work", "src_before_fix")     # the script of the video that exists now
            shutil.rmtree(keep, ignore_errors=True)
            shutil.copytree(os.path.join(vd, "src"), keep)
            add = new_addons(t_start)
            fp = FIX_PROMPT.format(video_dir=video_dir, found=FIX_FOUND[found], issues="\n".join(f"- {x}" for x in issues),
                                   addons=("\nAdd-ons made for this video: " + ", ".join(add)) if add else "")
            _, res = claude_phase(f"FIX{rnd}", fp, FIX_TURNS, a.model, run_log, video_dir, costs)
            visual = reported_issues(res) or visual
            # the FIX changed the script: the script stage and the staging again, before anything is rendered
            if not (script_stage(f"build {rnd + 1}", 1) and stage_scenes(f"build {rnd + 1}")):
                shutil.copytree(keep, os.path.join(vd, "src"), dirs_exist_ok=True)
                script_gate.run(vd)
                print("[make] the fixed script fails the script stage: not rendered again, the last build stays", flush=True)
                if crash:
                    return refuse()
                break
        write_script_txt(video_dir)
        note = ensure_tags(video_dir, c)
        if note:
            log("make", "tags-fallback", video=video_dir, note=note)
        # ---- FINISH + VERIFY
        # Claude's own guesses after a fix ("the review may still not read it") are not findings: the final review
        # re-checks every scene itself, so for kids stories they are kept as notes in status.json, not as failures
        notes = []
        if c.get("kind") == "story" and c.get("format") != "horror":
            spec_re = re.compile(r"\b(may|might|could)\b|not (yet )?(visually )?verified|not (yet )?measured|slightly|"
                                 r"not (been )?(yet )?re-?rendered|unconfirmed|(needs?|has) to confirm|rebuild (needs|will|should)|"
                                 r"until (the )?rebuild|after (the )?rebuild", re.I)
            notes = [x for x in visual if spec_re.search(x)]
            visual = [x for x in visual if not spec_re.search(x)]
        st = finish(video_dir, visual)
        if notes:
            st["fix_notes"] = notes
            json.dump(st, open(os.path.join(vd, "status.json"), "w"), indent=1, ensure_ascii=False)
        try:
            g = story_verify.gate(vd)
            costs.append(("VERIFY", g.get("verify_cost_usd", 0.0)))
            sorted_ = story_verify.sort_outputs(vd, g)
        except Exception as e:
            log_error("verify", f"{type(e).__name__}: {e}", "videos stay unverified (needs_review)", video=video_dir)
            g = {"videos": {"main": dict(verified=False, reasons=[f"verification failed: {e}"], warnings=[])}}
            sorted_ = story_verify.sort_outputs(vd, g)
    except KeyboardInterrupt:
        log("make", "ABORTED", video=video_dir, reason="stopped with Ctrl-C", cost_usd=total_cost())
        sys.exit(130)
    s = history._load_script(vd) or {}
    if not s.get("sub_genre") and horror:
        s["sub_genre"] = topic
        json.dump(s, open(os.path.join(vd, "src", "script.json"), "w"), indent=1, ensure_ascii=False)
    if history.record(vd):
        log("history", "record", video=video_dir, topic=s.get("topic"), title=s.get("title"))
    try:                     # output/history/<channel>.json: locations, mystery type, hook + caption patterns
        from engine import variety
        if os.path.exists(os.path.join(vd, "final.mp4")) and variety.record(vd):
            log("history", "variety-record", video=video_dir)
    except Exception as e:
        log_error("variety history", f"{type(e).__name__}: {e}", "not recorded", video=video_dir)
    gv = g["videos"]
    n_made = sum(1 for v in ("final.mp4", os.path.join("shorts", "teaser.mp4")) if os.path.exists(os.path.join(vd, v)))
    n_ver = sum(1 for x in gv.values() if x["verified"])
    log("make", "end", video=video_dir, ok=st.get("ok"), issues=st.get("issues"), title=s.get("title"), model=a.model,
        verified=n_ver, cost_usd=total_cost(), cost_by_phase={k: round(v, 4) for k, v in costs},
        minutes=round((time.time() - t_start) / 60, 1))
    summary(bool(st.get("ok")), n_made, verified=n_ver, needs_review=n_made - n_ver, title=s.get("title"))
    try:
        news_logs.append_videos_csv(news_logs.story_rows(video_dir, os.path.basename(video_dir), total_cost()))
    except Exception as e:
        log_error("videos.csv", f"{type(e).__name__}: {e}", "row(s) not written", video=video_dir)
    try:                     # status.json: Claude calls + time of this video, cache policy; then the frame-cache cleanup
        from engine import usage_limit, cache_clean
        sp = os.path.join(vd, "status.json")
        stj = json.load(open(sp))
        calls = usage_limit.totals(vd)
        stj.update(state="done", claude_calls=calls.get("calls", 0), claude_calls_by_kind=calls.get("by_kind", {}),
                   claude_seconds=calls.get("seconds", 0.0), usage_limit_waits=calls.get("limit_waits", 0),
                   usage_limit_wait_minutes=calls.get("waited_minutes", 0.0),
                   minutes=round((time.time() - t_start) / 60, 1), cache_policy="auto", keep_cache=bool(a.keep_cache))
        if locals().get("staging_log"):     # the staging pass before the render (scenes the precheck fixed / sent back to REWRITE)
            stj["staging_pass"] = locals()["staging_log"]
        stj["script_stage"] = gate_log          # what the script checks found and sent back before any render
        if entry:
            stj["topic_plan"] = {k: v for k, v in entry.items() if k not in ("status", "tries", "videos")}
        json.dump(stj, open(sp, "w"), indent=1, ensure_ascii=False)
        if a.keep_cache:
            print("[cache] --keep-cache: frame cache kept", flush=True)
        else:
            freed, why = cache_clean.after_video(vd)
            FREED["bytes"] += freed
            print(f"[cache] {'deleted .work/blender: ' + f'{freed / 1e9:.2f} GB freed' if freed else 'frame cache kept'}"
                  f" ({why})", flush=True)
            log("make", "cache-cleanup", video=video_dir, freed_bytes=freed, reason=why)
    except Exception as e:
        log_error("cache cleanup", f"{type(e).__name__}: {e}", "frame cache kept", video=video_dir)
    print(f"[make] status: {json.dumps(st)}\n[make] videos: {n_made} in {video_dir} ({sorted_})\n"
          f"[make] cost:   ${total_cost()} ({', '.join(f'{k} ${v:.3f}' for k, v in costs)})", flush=True)
    STORY["results"].append(dict(ok=bool(st.get("ok")), made=n_made, verified=n_ver, needs=n_made - n_ver,
                                 cost=total_cost(), video_dir=video_dir))


if __name__ == "__main__":
    main()
