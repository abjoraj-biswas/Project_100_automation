"""One loudness for every channel: -14 LUFS integrated, true peak at most -1 dBTP (YouTube's reference level, so no
channel plays quieter or louder than another). Two-pass FFmpeg loudnorm on the finished file's audio; the video
stream is copied untouched.

    from engine import loudness
    loudness.normalize("final.mp4")      # in place -> {"lufs": -14.0, "true_peak": -1.6, ...}
    loudness.measure("final.mp4")        # -> {"lufs", "true_peak", "lra"}
    python3 -m engine.loudness <file>    # prints the measurement
"""
import json, os, re, subprocess, sys

TARGET_LUFS, MAX_TRUE_PEAK, TOLERANCE = -14.0, -1.0, 1.0
_TP_AIM = -1.5            # aim a little under the limit: the AAC encoder adds a few tenths of a dB of overshoot


def measure(path):
    """EBU R128 integrated loudness (LUFS), true peak (dBTP) and loudness range of a file's audio."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = r[r.rfind("Summary:"):] if "Summary:" in r else r
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", tail); lra = re.search(r"LRA:\s+(-?[\d.]+) LU", tail)
    tp = re.search(r"True peak:\s+Peak:\s+(-?[\d.]+|-inf) dBFS", tail, re.S)
    f = lambda m: (float(m.group(1)) if m and m.group(1) != "-inf" else None)
    return dict(lufs=f(i), true_peak=f(tp), lra=f(lra))


def _loudnorm_stats(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af",
                        f"loudnorm=I={TARGET_LUFS}:TP={_TP_AIM}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return json.loads(r[r.rfind("{"):r.rfind("}") + 1])


def _rewrite_audio(path, af):
    tmp = path[:-4] + ".loud.mp4"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-map", "0:v?", "-map", "0:a", "-c:v", "copy", "-af", af,
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", tmp], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(tmp):
        raise RuntimeError(f"loudness: ffmpeg failed: {r.stderr[-300:]}")
    os.replace(tmp, path)


def normalize(path):
    """Two-pass loudnorm to -14 LUFS / -1.5 dBTP, then a small gain fix if the result is off by > 0.5 LU or the true
    peak is over -1 dBTP. -> the final measurement (+ "passes")."""
    st = _loudnorm_stats(path)
    af = (f"loudnorm=I={TARGET_LUFS}:TP={_TP_AIM}:LRA=11:measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
          f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true,"
          f"aresample=48000")
    _rewrite_audio(path, af)
    m = measure(path); passes = 1
    for _ in range(2):
        if m["lufs"] is None or m["true_peak"] is None:
            break
        off = TARGET_LUFS - m["lufs"]
        over = m["true_peak"] - (MAX_TRUE_PEAK - 0.3)
        if abs(off) <= 0.5 and over <= 0:
            break
        if off > 0 and m["true_peak"] + off > MAX_TRUE_PEAK - 0.3:   # louder but peaks too high: limit, then raise
            # 4x oversampled: the limiter then catches the inter-sample (true) peaks too, not only sample peaks
            _rewrite_audio(path, f"volume={off:.2f}dB,aresample=192000,alimiter=limit={10 ** ((MAX_TRUE_PEAK - 0.8) / 20):.4f}:"
                                 f"level=false:attack=1:release=60,aresample=48000")
        else:
            _rewrite_audio(path, f"volume={min(off, -over) if over > 0 else off:.2f}dB")
        m = measure(path); passes += 1
    # the true-peak limit wins over the last few tenths of loudness (the loudness check allows +-1 LU)
    for _ in range(2):
        if m["true_peak"] is None or m["true_peak"] <= MAX_TRUE_PEAK - 0.1:
            break
        _rewrite_audio(path, f"volume={-(m['true_peak'] - (MAX_TRUE_PEAK - 0.4)):.2f}dB")
        m = measure(path); passes += 1
    m["passes"] = passes
    return m


def check(path):
    """-> list of problems (empty when the file is at -14 +- 1 LUFS and the true peak is <= -1 dBTP)."""
    m = measure(path)
    out = []
    if m["lufs"] is None:
        return [f"loudness: could not measure {os.path.basename(path)}"], m
    if abs(m["lufs"] - TARGET_LUFS) > TOLERANCE:
        out.append(f"loudness {m['lufs']} LUFS (all channels: {TARGET_LUFS:g} +- {TOLERANCE:g} LUFS)")
    if m["true_peak"] is not None and m["true_peak"] > MAX_TRUE_PEAK:
        out.append(f"true peak {m['true_peak']} dBTP (max {MAX_TRUE_PEAK:g} dBTP)")
    return out, m


if __name__ == "__main__":
    print(json.dumps(measure(sys.argv[1])))
