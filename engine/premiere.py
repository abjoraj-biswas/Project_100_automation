"""Client of the Premiere Pro bridge (premiere/newsbridge, a CEP panel running inside Premiere). No Claude, no MCP.

    python3 -m engine.premiere install     # link the panel into ~/Library/Application Support/Adobe/CEP/extensions
    python3 -m engine.premiere status      # is Premiere running, is the panel alive (heartbeat), what is it doing
    python3 -m engine.premiere check       # 5-second test sequence through Premiere (make.py --check-premiere)

Protocol (files in premiere/jobs/): make.py writes inbox/<id>.json ({id, job_file, ...}); the panel moves it to
running/, edits + exports in Premiere, and writes done/<id>.json or failed/<id>.json. The panel rewrites
heartbeat.json every 2 s; a missing/stale heartbeat means Premiere or the panel is not running -> the caller uses the
FFmpeg backup at once instead of waiting for the timeout.
"""
import json, os, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.log import log  # noqa: E402

JOBS = os.path.join(ROOT, "premiere", "jobs")
PANEL = os.path.join(ROOT, "premiere", "newsbridge")
PANEL_ID = "com.project100.newsbridge"
CEP_USER = os.path.expanduser("~/Library/Application Support/Adobe/CEP/extensions")
APP_GLOB = "/Applications/Adobe Premiere Pro*/Adobe Premiere Pro*.app"


def premiere_app():
    import glob
    apps = sorted(glob.glob(APP_GLOB))
    return apps[-1] if apps else None


def premiere_running():
    r = subprocess.run(["pgrep", "-f", "Adobe Premiere Pro.*/Contents/MacOS/Adobe Premiere Pro"], capture_output=True, text=True)
    return bool(r.stdout.strip())


def heartbeat():
    p = os.path.join(JOBS, "heartbeat.json")
    try:
        hb = json.load(open(p))
        hb["age"] = round(time.time() - float(hb.get("time", 0)), 1)
        return hb
    except (OSError, ValueError):
        return None


def status(hb_max=20):
    """-> dict(ready, why, running, heartbeat)"""
    running = premiere_running()
    hb = heartbeat()
    if not running:
        return dict(ready=False, why="Premiere Pro is not running", running=False, heartbeat=hb)
    if not hb:
        return dict(ready=False, why="the News Bridge panel never started (no heartbeat): run `python3 make.py "
                                     "--install-premiere`, restart Premiere, open Window > Extensions (Legacy) > News Bridge",
                    running=True, heartbeat=None)
    if hb["age"] > hb_max:
        return dict(ready=False, why=f"the News Bridge panel is not answering (heartbeat {hb['age']} s old): open "
                                     f"Window > Extensions (Legacy) > News Bridge in Premiere", running=True, heartbeat=hb)
    return dict(ready=True, why=None, running=True, heartbeat=hb)


def run_job(job_path, timeout=600, hb_max=20, poll=1.0):
    """Hand one job.json to Premiere and wait. -> {ok, output, seconds, log} or {ok: False, error}."""
    for d in ("inbox", "running", "done", "failed", "cancelled"):
        os.makedirs(os.path.join(JOBS, d), exist_ok=True)
    st = status(hb_max)
    if not st["ready"]:
        return dict(ok=False, error=st["why"])
    hb0 = st["heartbeat"] or {}
    if hb0.get("busy") and hb0.get("abandoned"):
        return dict(ok=False, error=f"Premiere is still busy with an abandoned job ({hb0['busy']}, stopped by the "
                                    f"watchdog); it can't take a new one until that call returns")
    job = json.load(open(job_path))
    jid = f"{job['id']}_{int(time.time())}"
    ticket = dict(id=jid, job_file=os.path.abspath(job_path), kind=job.get("kind"), width=job["width"], height=job["height"],
                  created=time.time(), est_bytes=int(job.get("duration", 60) * export_rate()))
    tmp = os.path.join(JOBS, f".{jid}.tmp")
    json.dump(ticket, open(tmp, "w")); os.replace(tmp, os.path.join(JOBS, "inbox", f"{jid}.json"))
    log("premiere", "job-sent", job=jid, timeout=timeout)
    print(f"[premiere] job {jid} sent; waiting up to {timeout} s", flush=True)
    t0 = time.time(); last_note = 0
    while time.time() - t0 < timeout:
        for d in ("done", "failed"):
            p = os.path.join(JOBS, d, f"{jid}.json")
            if os.path.exists(p):
                time.sleep(0.2)
                res = json.load(open(p))
                res["wall_seconds"] = round(time.time() - t0, 1)
                if d == "done" and not os.path.exists(job["output_tmp"]):
                    res = dict(ok=False, error="bridge said done but the export file is missing", log=res.get("log"))
                elif d == "done":
                    learn_rate(job["output_tmp"], job.get("duration"))
                log("premiere", "job-" + d, job=jid, seconds=res["wall_seconds"], error=res.get("error"))
                if not res.get("ok"):
                    res["error"] = f"Premiere job failed: {res.get('error')}"
                return res
        hb = heartbeat()
        pr = (hb or {}).get("progress") or {}
        if hb and hb.get("busy") == jid and pr.get("idle_s", 0) > pr.get("watchdog_s", WATCHDOG_S) + 30:
            _cancel(jid)        # safety net: the panel's own watchdog should have failed it already
            return dict(ok=False, error=f"no progress for {pr.get('idle_s')} s at step '{pr.get('step')}' ({pr.get('detail')})")
        if not hb or hb["age"] > max(hb_max, 60):
            _cancel(jid)
            return dict(ok=False, error=f"the bridge stopped answering during the job (heartbeat "
                                        f"{hb['age'] if hb else '?'} s old; Premiere closed or crashed?)")
        if time.time() - last_note > 30:
            last_note = time.time()
            where = "running" if os.path.exists(os.path.join(JOBS, "running", f"{jid}.json")) else "queued"
            step = ""
            if hb and hb.get("busy") == jid and pr:
                step = f": {pr.get('step')} {pr.get('detail') or ''}" + (f" ~{pr['pct']}%" if pr.get("pct") is not None else "")
            print(f"[premiere] {where}, {int(time.time() - t0)} s{step}", flush=True)
        time.sleep(poll)
    _cancel(jid)
    log("premiere", "job-timeout", job=jid, timeout=timeout)
    return dict(ok=False, error=f"no answer from Premiere within {timeout} s")


WATCHDOG_S = 180
RATE_FILE = os.path.join(JOBS, "export_rate.json")


def export_rate():
    """Bytes per second of video in Premiere's exports (learned from the last export; 2.5 MB/s at first)."""
    try:
        return float(json.load(open(RATE_FILE))["bytes_per_s"])
    except (OSError, ValueError, KeyError):
        return 2.5e6


def learn_rate(path, duration):
    try:
        if duration and os.path.getsize(path) > 0:
            json.dump(dict(bytes_per_s=os.path.getsize(path) / float(duration), from_file=os.path.basename(path)),
                      open(RATE_FILE, "w"))
    except OSError:
        pass


def _cancel(jid):
    """Take the job back if Premiere has not started it; else mark it so a late result is ignored."""
    src = os.path.join(JOBS, "inbox", f"{jid}.json")
    try:
        os.replace(src, os.path.join(JOBS, "cancelled", f"{jid}.json"))
    except OSError:
        open(os.path.join(JOBS, "cancelled", f"{jid}.late"), "w").write(str(time.time()))


# ---------------------------------------------------------------- setup
def install():
    os.makedirs(CEP_USER, exist_ok=True)
    link = os.path.join(CEP_USER, PANEL_ID)
    if os.path.islink(link) or os.path.exists(link):
        if os.path.realpath(link) == os.path.realpath(PANEL):
            print(f"panel already linked: {link}")
        else:
            sys.exit(f"{link} exists and points elsewhere; remove it first")
    else:
        os.symlink(PANEL, link)
        print(f"linked {link} -> {PANEL}")
    for v in range(9, 13):    # unsigned panels: CEP debug mode (Premiere 2027 uses CSXS 12)
        subprocess.run(["defaults", "write", f"com.adobe.CSXS.{v}", "PlayerDebugMode", "1"], check=False)
    print("CEP PlayerDebugMode=1 set for CSXS 9-12.\nNow (re)start Premiere Pro, open any project or the Home screen, "
          "and choose Window > Extensions (Legacy) > News Bridge once (Premiere keeps it in the workspace).")


def check(timeout=240):
    """5-second test sequence: background + alpha overlay + voice tone + captions -> Premiere export -> ffprobe."""
    import numpy as np
    from engine import news_gfx as G
    from engine.build import write_wav, write_srt
    d = os.path.join(ROOT, "premiere", "check"); media = os.path.join(d, "media")
    shutil.rmtree(d, ignore_errors=True); os.makedirs(media)
    W, H, fps, dur = 1920, 1080, 24, 5.0
    L = G.Layout(W, H); pal = dict(G.DEFAULT_PALETTE)
    G.bg_still(L, pal, "tech").crop((0, 0, W, H)).save(os.path.join(media, "bg.png"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(fps), "-i", os.path.join(media, "bg.png"),
                    "-frames:v", str(int(dur * fps)), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
                    os.path.join(media, "bg.mp4")], check=True)
    vctx = dict(id="check", stories={}, story_order=[], reveals=[], n_questions=0, brand="NEWS QUIZ",
                date_label="BRIDGE CHECK", date_short="CHECK")
    beat = dict(id="check_b1", type="hook", narration="Premiere bridge check: does this work?",
                _t=dict(dur=dur, q0=0.2, q1=2.5), _start=0.0, _story_index=None, _after_stories=False)
    C = G.Ctx(vctx, beat, L, pal)
    G.encode_alpha(os.path.join(media, "gfx.mov"), W, H, fps, (G.gfx_frame(C, i / fps) for i in range(int(dur * fps))),
                   int(dur * fps))
    t = np.arange(int(dur * 48000)) / 48000
    write_wav(os.path.join(media, "voice.wav"), (0.3 * np.sin(2 * np.pi * 440 * t) * (t < 4.5)).astype(np.float32))
    write_srt(os.path.join(media, "captions.srt"), [(0.3, 2.4, [(0.3, 1, "Premiere"), (1, 2, "bridge"), (2, 2.4, "check")])])
    import yaml
    preset = yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"]["news-daily"]["premiere"]["export_preset"]
    job = dict(id="bridge_check", name="bridge check", kind="check", width=W, height=H, fps=fps, duration=dur,
               project=os.path.join(d, "check.prproj"), output=os.path.join(d, "check.mp4"),
               output_tmp=os.path.join(media, "premiere_export.mp4"), export_preset=preset,
               sequence=dict(width=W, height=H, fps=fps, audio_rate=48000, name="bridge check"),
               tracks=dict(video=[dict(name="BG", clips=[dict(file=os.path.join(media, "bg.mp4"), start=0.0, out=dur)]),
                                  dict(name="GFX", clips=[dict(file=os.path.join(media, "gfx.mov"), start=0.0, out=dur)])],
                           audio=[dict(name="VOICE", clips=[dict(file=os.path.join(media, "voice.wav"), start=0.0, out=dur)])]),
               captions=dict(srt=os.path.join(media, "captions.srt"), caption_track=True), transitions=[])
    jp = os.path.join(media, "job.json"); json.dump(job, open(jp, "w"), indent=1)
    st = status()
    print(f"[check] Premiere running: {st['running']}; bridge: {'ready' if st['ready'] else st['why']}")
    t0 = time.time()
    res = run_job(jp, timeout=timeout)
    if not res.get("ok"):
        print(f"[check] FAILED: {res.get('error')}")
        for line in res.get("log") or []:
            print("   ", line)
        log("premiere", "check", ok=False, error=res.get("error"))
        return False
    shutil.move(job["output_tmp"], job["output"])
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate",
                            "-show_entries", "format=duration", "-of", "json", job["output"]], capture_output=True, text=True).stdout
    info = json.loads(probe or "{}")
    print(f"[check] OK in {time.time() - t0:.1f} s -> {os.path.relpath(job['output'], ROOT)} "
          f"(project {os.path.relpath(job['project'], ROOT)})")
    for s in info.get("streams", []):
        print(f"   {s.get('codec_type')}: {s.get('codec_name')} {s.get('width', '')}x{s.get('height', '')} {s.get('r_frame_rate', '')}")
    print(f"   duration {info.get('format', {}).get('duration')} s")
    for line in res.get("log") or []:
        print("   bridge:", line)
    log("premiere", "check", ok=True, seconds=round(time.time() - t0, 1))
    return True


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "install":
        install()
    elif cmd == "check":
        sys.exit(0 if check() else 1)
    else:
        print(json.dumps(dict(app=premiere_app(), **status()), indent=1))
