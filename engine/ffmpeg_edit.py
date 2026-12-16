"""FFmpeg backup editor: builds the SAME video as the Premiere bridge from the same job.json.

    python3 -m engine.ffmpeg_edit <job.json>        # -> job["output"]

Video tracks are stacked in order (BG at the bottom, FX on top): each track's clips (with in/out) are laid on a
transparent timeline (gaps filled with transparent ProRes 4444), then overlaid. Audio tracks: every clip placed at its
start with its volume and summed (the music in job.json is already ducked under the voice). Captions are burned in
because the CAPTIONS video track carries them (job["captions"]). Output: H.264 (yuv420p) + AAC, the job's size and fps.
"""
import json, os, subprocess, sys, time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.log import log  # noqa: E402

SR = 48000


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {r.stderr.strip()[-600:]}")
    return r


def transparent(path, w, h, fps, dur):
    if not os.path.exists(path):
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=black@0.0:s={w}x{h}:r={fps}:d={dur:.4f},format=rgba",
             "-frames:v", str(int(round(dur * fps))), "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
             "-vendor", "apl0", path])
    return path


def track_list(track, job, tmp):
    """concat list for one video track: its clips in order, transparent fillers in the gaps. -> list file or None."""
    fps, w, h = job["fps"], job["width"], job["height"]
    clips = sorted(track["clips"], key=lambda c: c["start"])
    if not clips:
        return None
    lines, t = [], 0.0
    for c in clips:
        st = round(c["start"] * fps) / fps
        if st - t > 0.5 / fps:
            gap = round((st - t) * fps) / fps
            lines.append(f"file '{transparent(os.path.join(tmp, f'gap_{w}x{h}_{int(round(gap * fps))}.mov'), w, h, fps, gap)}'")
            t = st
        lines.append(f"file '{c['file']}'")
        if c.get("in", 0) > 0:
            lines.append(f"inpoint {c['in']:.4f}")
        lines.append(f"outpoint {c['out']:.4f}")
        t = st + (c["out"] - c.get("in", 0.0))
    p = os.path.join(tmp, f"track_{track['name']}.txt")
    open(p, "w").write("\n".join(lines) + "\n")
    return p


def mix_audio(job, path):
    n = int(round(job["duration"] * SR))
    out = np.zeros(n, np.float32)
    import wave
    for tr in job["tracks"]["audio"]:
        for c in tr["clips"]:
            with wave.open(c["file"]) as wf:
                a = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
                if wf.getnchannels() == 2:
                    a = a.reshape(-1, 2).mean(axis=1)
            a = a[int(c.get("in", 0) * SR): int(c["out"] * SR)] * 10 ** (c.get("volume_db", 0.0) / 20)
            k = int(round(c["start"] * SR)); m = min(len(a), n - k)
            if m > 0:
                out[k:k + m] += a[:m]
    peak = np.abs(out).max()
    if peak > 0.98:
        out *= 0.98 / peak
    with wave.open(path, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes())
    return path


def render(job_path):
    t0 = time.time()
    job = json.load(open(job_path))
    tmp = os.path.join(os.path.dirname(job_path), "ffmpeg_tmp"); os.makedirs(tmp, exist_ok=True)
    fps, w, h = job["fps"], job["width"], job["height"]
    inputs, chain = [], []
    vtracks = [t for t in job["tracks"]["video"] if t["clips"]]
    for i, tr in enumerate(vtracks):
        lst = track_list(tr, job, tmp)
        inputs += ["-f", "concat", "-safe", "0", "-i", lst]
    audio = mix_audio(job, os.path.join(tmp, "mix.wav"))
    inputs += ["-i", audio]
    fc = [f"[0:v]fps={fps},format=yuva444p,setpts=PTS-STARTPTS[v0]"]
    last = "v0"
    for i in range(1, len(vtracks)):
        fc.append(f"[{i}:v]fps={fps},setpts=PTS-STARTPTS[o{i}]")
        fc.append(f"[{last}][o{i}]overlay=0:0:eof_action=pass:format=auto[v{i}]")
        last = f"v{i}"
    fc.append(f"[{last}]format=yuv420p[vout]")
    out = job["output"]; os.makedirs(os.path.dirname(out), exist_ok=True)
    part = out + ".part.mp4"
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[vout]",
         "-map", f"{len(vtracks)}:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high",
         "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", f"{job['duration']:.3f}",
         "-movflags", "+faststart", part])
    os.replace(part, out)
    secs = round(time.time() - t0, 1)
    log("ffmpeg", "rendered", job=job.get("id"), output=out, seconds=secs)
    print(json.dumps({"ffmpeg_backup": out, "seconds": secs}), flush=True)
    return out


if __name__ == "__main__":
    render(sys.argv[1])
