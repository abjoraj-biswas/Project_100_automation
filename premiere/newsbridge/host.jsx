/* News Bridge, ExtendScript side (Premiere Pro). Called by main.js:  NB.ping()  /  NB.run("<job.json path>")
 * A job (written by engine/news_build.py) says everything: project path, sequence size/fps, every clip with
 * track / start / in / out, the SRT, the export preset and the output path. NB.run:
 *   new project (output/.../premiere/<video>.prproj) -> import media -> sequence from the BG clip (job size, fps)
 *   -> enough video/audio tracks -> overwrite every clip at its start -> captions track from the SRT
 *   -> save -> exportAsMediaDirect (H.264 preset) -> save, close -> JSON result {ok, output, log | error}.
 * ExtendScript is ES3: no JSON object, so results are built with NB.json(). */
var NB = (typeof NB !== "undefined") ? NB : {};

NB.json = function (v) {
    var t = typeof v;
    if (v === null || v === undefined) return "null";
    if (t === "number") return isFinite(v) ? String(v) : "null";
    if (t === "boolean") return v ? "true" : "false";
    if (t === "string") {
        return '"' + v.replace(/\\/g, "\\\\").replace(/"/g, '\\"').replace(/\n/g, "\\n").replace(/\r/g, "\\r")
            .replace(/\t/g, "\\t") + '"';
    }
    if (v instanceof Array) {
        var a = [];
        for (var i = 0; i < v.length; i++) a.push(NB.json(v[i]));
        return "[" + a.join(",") + "]";
    }
    var o = [];
    for (var k in v) if (v.hasOwnProperty(k)) o.push(NB.json(k) + ":" + NB.json(v[k]));
    return "{" + o.join(",") + "}";
};

NB.ping = function () {
    var info = { ok: true, version: app.version, build: app.build };
    try { info.project = app.project ? app.project.path : null; } catch (e) {}
    return NB.json(info);
};

NB.readJson = function (p) {
    var f = new File(p); f.encoding = "UTF-8";
    if (!f.open("r")) throw new Error("cannot open " + p);
    var s = f.read(); f.close();
    return eval("(" + s + ")");   // our own job file, written by engine/news_build.py
};

NB.time = function (sec) { var t = new Time(); t.seconds = sec; return t; };

/* progress file for the panel's watchdog: {step, detail, time}; main.js adds the export file size */
NB.progressFile = null;
NB.progress = function (step, detail) {
    if (!NB.progressFile) return;
    try {
        var f = new File(NB.progressFile); f.encoding = "UTF-8";
        if (f.open("w")) { f.write(NB.json({ step: step, detail: detail || "", time: new Date().getTime() / 1000 })); f.close(); }
    } catch (e) {}
};

/* every OTHER open project closed WITHOUT saving: no stale project (or its cached frames) can touch the job.
 * Called after the job's new project is open, so Premiere never drops to its Home screen (zero projects), which
 * reloads every panel, this one included, in the middle of the job. */
NB.closeOthers = function (keepPath, log) {
    var keep = NB.norm(keepPath), n = 0;
    for (var i = app.projects.numProjects - 1; i >= 0; i--) {
        var pr = app.projects[i];
        if (pr && NB.norm(pr.path) !== keep) {
            try { pr.closeDocument(false, false); n++; } catch (e) { log.push("close project " + i + ": " + e); }
        }
    }
    log.push("closed " + n + " other project(s) without saving");
};

/* the result is written to premiere/jobs/done|failed/<id>.json by ExtendScript itself too, so it survives a panel
 * reload (the panel's evalScript callback dies with the panel). A job the watchdog already failed goes to late/. */
NB.writeResult = function (resultJson, ok) {
    if (!NB.progressFile) return;
    try {
        var pf = new File(NB.progressFile), jobsDir = pf.parent.parent.fsName, id = pf.name.replace(/\.json$/, "");
        var dir = ok ? "done" : "failed";
        if (new File(jobsDir + "/failed/" + id + ".json").exists) dir = "late";
        new Folder(jobsDir + "/" + dir).create();
        var f = new File(jobsDir + "/" + dir + "/" + id + ".json"); f.encoding = "UTF-8";
        if (f.open("w")) { f.write(resultJson); f.close(); }
        var r = new File(jobsDir + "/running/" + id + ".json"); if (r.exists) r.remove();
    } catch (e) {}
};

NB.norm = function (p) { return String(new File(p).fsName).toLowerCase(); };

NB.findItems = function (item, map) {
    if (!item) return map;
    if (item.type === ProjectItemType.BIN || item.type === ProjectItemType.ROOT) {
        for (var i = 0; i < item.children.numItems; i++) NB.findItems(item.children[i], map);
    } else {
        var mp = null;
        try { mp = item.getMediaPath(); } catch (e) {}
        if (mp) map[NB.norm(mp)] = item;
    }
    return map;
};

NB.projectByPath = function (p) {
    var want = NB.norm(p);
    for (var i = 0; i < app.projects.numProjects; i++) {
        var pr = app.projects[i];
        if (pr && NB.norm(pr.path) === want) return pr;
    }
    return null;
};

NB.place = function (track, item, start, log) {
    var err = null;
    try { track.overwriteClip(item, NB.time(start)); return true; } catch (e) { err = e; }
    try { track.overwriteClip(item, start); return true; } catch (e2) { err = e2; }
    try { track.overwriteClip(item, String(Math.round(start * 254016000000))); return true; } catch (e3) { err = e3; }
    log.push("place failed at " + start + ": " + err);
    return false;
};

NB.addTracks = function (seq, needV, needA, log) {
    var haveV = seq.videoTracks.numTracks, haveA = seq.audioTracks.numTracks;
    if (haveV >= needV && haveA >= needA) return true;
    try {
        app.enableQE();
        var q = qe.project.getActiveSequence();
        var addV = Math.max(0, needV - haveV), addA = Math.max(0, needA - haveA);
        // addTracks(numVideo, afterVideoIndex, numAudio, audioType (1 = stereo), afterAudioIndex, numSubmix, submixType)
        q.addTracks(addV, haveV, addA, 1, haveA, 0, 0);
    } catch (e) { log.push("QE addTracks: " + e); }
    log.push("tracks now V" + seq.videoTracks.numTracks + " A" + seq.audioTracks.numTracks + " (need V" + needV + " A" + needA + ")");
    return seq.videoTracks.numTracks >= needV && seq.audioTracks.numTracks >= needA;
};

NB.run = function (jobPath, progressPath) {
    var log = [], t0 = new Date().getTime(), job, P = null;
    NB.progressFile = progressPath || null;
    try {
        job = NB.readJson(jobPath);
        NB.progress("start", job.id);
        app.setSDKEventMessage && app.setSDKEventMessage("News Bridge: " + job.id, "info");
        // 1. project: a fresh one per video and build round (its media folder is new too: never cached before)
        var pf = new File(job.project);
        if (pf.exists) pf.remove();
        new Folder(pf.parent.fsName).create();
        if (!app.newProject(job.project)) throw new Error("app.newProject failed for " + job.project);
        P = NB.projectByPath(job.project) || app.project;
        log.push("project " + P.path);
        NB.closeOthers(job.project, log);

        // 2. import every file once
        var files = [], seen = {}, vt = job.tracks.video, at = job.tracks.audio, i, j, c;
        function want(p) { var k = NB.norm(p); if (!seen[k]) { seen[k] = 1; files.push(p); } }
        for (i = 0; i < vt.length; i++) for (j = 0; j < vt[i].clips.length; j++) want(vt[i].clips[j].file);
        for (i = 0; i < at.length; i++) for (j = 0; j < at[i].clips.length; j++) want(at[i].clips[j].file);
        for (i = 0; i < files.length; i += 12) {          // in batches, so the watchdog sees progress
            if (!P.importFiles(files.slice(i, i + 12), true, P.rootItem, false)) log.push("importFiles returned false at " + i);
            NB.progress("import", Math.min(i + 12, files.length) + "/" + files.length);
        }
        var items = NB.findItems(P.rootItem, {});
        var missing = [], offline = [];
        for (i = 0; i < files.length; i++) {
            var it0 = items[NB.norm(files[i])];
            if (!it0) { missing.push(files[i]); continue; }
            try { if (it0.isOffline && it0.isOffline()) offline.push(files[i]); } catch (e) {}
            if (!new File(files[i]).exists) offline.push(files[i]);
        }
        if (missing.length || offline.length) {
            var bad = missing.concat(offline);
            throw new Error((missing.length ? missing.length + " not imported" : "") + (missing.length && offline.length ? ", " : "") +
                            (offline.length ? offline.length + " offline" : "") + " (not exporting): " +
                            bad.slice(0, 3).join(", ") + (bad.length > 3 ? " ..." : ""));
        }
        log.push("imported " + files.length + " files, none offline");

        // 3. sequence from the background clip (gets the clip's size and fps: the job's)
        var bgItem = items[NB.norm(vt[0].clips[0].file)];
        var seq = P.createNewSequenceFromClips(job.sequence.name, [bgItem], P.rootItem);
        if (!seq) throw new Error("createNewSequenceFromClips failed");
        try { P.activeSequence = seq; } catch (e) { log.push("activeSequence: " + e); }
        log.push("sequence " + seq.frameSizeHorizontal + "x" + seq.frameSizeVertical + " V" + seq.videoTracks.numTracks +
                 " A" + seq.audioTracks.numTracks);
        if (seq.frameSizeHorizontal != job.width || seq.frameSizeVertical != job.height) {
            try {
                var st = seq.getSettings(); st.videoFrameWidth = job.width; st.videoFrameHeight = job.height; seq.setSettings(st);
                log.push("frame size set to " + seq.frameSizeHorizontal + "x" + seq.frameSizeVertical);
            } catch (e) { throw new Error("sequence is " + seq.frameSizeHorizontal + "x" + seq.frameSizeVertical + ", cannot set: " + e); }
        }
        if (!NB.addTracks(seq, vt.length, at.length, log)) throw new Error("not enough tracks (V" + seq.videoTracks.numTracks +
                                                                          " A" + seq.audioTracks.numTracks + ")");
        // the BG clip is already on V1 at 0; remove it if V1 has more than the job's first clip (never: kept simple)
        // 4. clips: every track, every clip, at its start (clips are frame-exact files; in/out set when trimmed)
        var placed = 0;
        for (i = 0; i < vt.length; i++) {
            for (j = 0; j < vt[i].clips.length; j++) {
                if (i === 0 && j === 0) { placed++; continue; }   // placed by createNewSequenceFromClips
                c = vt[i].clips[j];
                var it = items[NB.norm(c.file)];
                if (c["in"] > 0) { it.setInPoint(c["in"], 4); it.setOutPoint(c.out, 4); }
                if (NB.place(seq.videoTracks[i], it, c.start, log)) placed++;
                if (placed % 10 === 0) NB.progress("place", placed + " clips");
            }
        }
        for (i = 0; i < at.length; i++) {
            for (j = 0; j < at[i].clips.length; j++) {
                c = at[i].clips[j];
                if (NB.place(seq.audioTracks[i], items[NB.norm(c.file)], c.start, log)) placed++;
            }
        }
        log.push("placed " + placed + " clips");
        // track names for whoever opens the project (best effort)
        for (i = 0; i < vt.length; i++) { try { seq.videoTracks[i].name = vt[i].name; } catch (e) {} }
        for (i = 0; i < at.length; i++) { try { seq.audioTracks[i].name = at[i].name; } catch (e) {} }

        // 5. captions track from the SRT (editable in Premiere; the burned-in captions are the CAPTIONS video track)
        if (job.captions && job.captions.srt && !job.captions.caption_track && job.captions.srt_in_bin) {
            try { P.importFiles([job.captions.srt], true, P.rootItem, false); log.push("SRT imported to the bin (no caption track)"); }
            catch (e) { log.push("SRT import skipped: " + e); }
        }
        if (job.captions && job.captions.srt && job.captions.caption_track) {
            try {
                P.importFiles([job.captions.srt], true, P.rootItem, false);
                var srtItem = NB.findItems(P.rootItem, {})[NB.norm(job.captions.srt)];
                var fmt = (typeof Sequence !== "undefined" && Sequence.CAPTION_FORMAT_SUBTITLE) ? Sequence.CAPTION_FORMAT_SUBTITLE : 0;
                seq.createCaptionTrack(srtItem, 0, fmt);
                log.push("captions track created from SRT");
            } catch (e) { log.push("captions track skipped: " + e); }
        }
        P.save();

        NB.progress("captions", "done");
        // 6. export H.264 straight from Premiere (no Media Encoder queue); main.js watches the file grow
        var outF = new File(job.output_tmp);
        if (outF.exists) outF.remove();
        var preset = new File(job.export_preset);
        if (!preset.exists) throw new Error("export preset missing: " + job.export_preset);
        NB.progress("export", "started");
        var res = seq.exportAsMediaDirect(outF.fsName, preset.fsName, app.encoder.ENCODE_ENTIRE);
        NB.progress("export", "finished");
        log.push("exportAsMediaDirect: " + res);
        outF = new File(job.output_tmp);
        if (!outF.exists || outF.length < 1000) throw new Error("export produced no file (" + res + ")");
        P.save();
        NB.progress("save", "done");
        // the project stays open (saved) until the next job closes it: Premiere never sits at zero projects
        var okJson = NB.json({ ok: true, output: job.output_tmp, project: job.project, log: log,
                               es_seconds: (new Date().getTime() - t0) / 1000, finished: new Date().getTime() / 1000 });
        NB.writeResult(okJson, true);
        return okJson;
    } catch (err) {
        try { if (P) P.save(); } catch (e) {}
        var badJson = NB.json({ ok: false, error: String(err) + (err && err.line ? " (host.jsx line " + err.line + ")" : ""),
                                log: log, finished: new Date().getTime() / 1000 });
        NB.writeResult(badJson, false);
        return badJson;
    }
};
