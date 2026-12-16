/* News Bridge panel (CEP, runs inside Premiere Pro).
 * Every 2 s: writes premiere/jobs/heartbeat.json (so make.py knows the bridge is alive and what the job is doing) and,
 * when idle, takes the oldest premiere/jobs/inbox/<id>.json, moves it to running/, runs NB.run(<job.json>, <progress
 * file>) in host.jsx (ExtendScript), then writes done/<id>.json or failed/<id>.json. host.jsx is re-loaded before every
 * job, so an updated host.jsx works without restarting Premiere. No network, no Claude: only files in this project.
 *
 * Progress + watchdog: host.jsx writes premiere/jobs/progress/<id>.json at each step (start, import n/N, place n,
 * captions, export started/finished, save); during the export this panel also watches the export file grow. The
 * heartbeat carries {step, detail, bytes, pct (estimate), idle_s}. When nothing has changed for WATCHDOG_S (180 s)
 * the panel writes failed/<id>.json ("watchdog: no progress ...") at once, so make.py switches to the FFmpeg backup.
 * (ExtendScript can't be interrupted: Premiere stays busy until its call returns; that late result goes to late/.) */
(function () {
  var fs = require("fs"), path = require("path");
  var here = path.dirname(decodeURIComponent(window.location.pathname));
  var extDir = fs.realpathSync(here);                          // resolves the symlink in Adobe/CEP/extensions
  var jobsDir = path.join(extDir, "..", "jobs");
  var hostJsx = path.join(extDir, "host.jsx");
  var dirs = ["inbox", "running", "done", "failed", "cancelled", "progress", "late"];
  var WATCHDOG_S = 180;
  var busy = null, lines = [], prog = null, abandoned = {};

  function ensureDirs() {
    dirs.forEach(function (d) { var p = path.join(jobsDir, d); if (!fs.existsSync(p)) fs.mkdirSync(p, { recursive: true }); });
  }
  function say(s) {
    var t = new Date().toTimeString().slice(0, 8);
    lines.push(t + " " + s); if (lines.length > 60) lines.shift();
    document.getElementById("log").textContent = lines.slice().reverse().join("\n");
    try { fs.appendFileSync(path.join(jobsDir, "bridge.log"), new Date().toISOString() + " " + s + "\n"); } catch (e) {}
  }
  function state(s, cls) { var el = document.getElementById("state"); el.textContent = s; el.className = cls || ""; }
  function writeJson(p, obj) { var tmp = p + ".tmp"; fs.writeFileSync(tmp, JSON.stringify(obj, null, 1)); fs.renameSync(tmp, p); }
  function evalES(code, cb) { window.__adobe_cep__.evalScript(code, cb || function () {}); }
  function esc(p) { return p.replace(/\\/g, "\\\\").replace(/"/g, '\\"'); }
  function now() { return Date.now() / 1000; }

  // progress of the running job: the step file from host.jsx + the size of the export file
  function updateProgress() {
    if (!busy || !prog) return;
    var step = prog.step, detail = prog.detail, bytes = prog.bytes;
    try { var p = JSON.parse(fs.readFileSync(prog.file, "utf8")); step = p.step; detail = p.detail; } catch (e) {}
    try { bytes = fs.statSync(prog.output).size; } catch (e) {}
    if (step !== prog.step || detail !== prog.detail || bytes !== prog.bytes) {
      prog.step = step; prog.detail = detail; prog.bytes = bytes; prog.changed = now();
    }
    prog.pct = (step === "export" && prog.est_bytes) ? Math.min(99, Math.round(100 * (bytes || 0) / prog.est_bytes)) : null;
    if (now() - prog.changed > WATCHDOG_S && !abandoned[busy]) {   // watchdog
      abandoned[busy] = true;
      var why = "watchdog: no progress for " + WATCHDOG_S + " s at step '" + prog.step + "' (" + prog.detail +
                (prog.step === "export" ? ", " + Math.round((prog.bytes || 0) / 1e6) + " MB written" : "") + ")";
      writeJson(path.join(jobsDir, "failed", busy + ".json"), { id: busy, ok: false, error: why, watchdog: true,
                                                                finished: now(), progress: prog });
      say("FAILED " + busy + ": " + why + " (Premiere stays busy until its call returns)");
      state("stuck: " + why, "bad");
    }
  }

  function heartbeat() {
    updateProgress();
    try {
      writeJson(path.join(jobsDir, "heartbeat.json"), {
        time: now(), busy: busy, abandoned: busy ? !!abandoned[busy] : false,
        progress: prog ? { step: prog.step, detail: prog.detail, bytes: prog.bytes, pct: prog.pct,
                           idle_s: Math.round(now() - prog.changed), watchdog_s: WATCHDOG_S } : null,
        pid: (typeof process !== "undefined") ? process.pid : null, bridge: "1.2.0", app: appInfo, jobs_dir: jobsDir
      });
    } catch (e) { state("cannot write heartbeat: " + e, "bad"); }
  }

  var appInfo = null;

  function finish(id, ok, payload, started) {
    var run = path.join(jobsDir, "running", id + ".json");
    payload.id = id; payload.ok = ok; payload.seconds = Math.round((Date.now() - started) / 100) / 10;
    payload.finished = now();
    if (abandoned[id]) {     // the watchdog already failed it and make.py moved on: keep the late result apart
      writeJson(path.join(jobsDir, "late", id + ".json"), payload);
      say("late result for " + id + " (" + payload.seconds + " s) kept in late/");
    } else {
      writeJson(path.join(jobsDir, ok ? "done" : "failed", id + ".json"), payload);
      say((ok ? "done " : "FAILED ") + id + " (" + payload.seconds + " s)" + (ok ? "" : ": " + (payload.error || "")));
    }
    try { fs.unlinkSync(run); } catch (e) {}
    try { fs.unlinkSync(path.join(jobsDir, "progress", id + ".json")); } catch (e) {}
    state(ok ? "idle (last job ok)" : "idle (last job failed)", ok ? "ok" : "bad");
    if (busy === id) { busy = null; prog = null; }
    heartbeat();
  }

  // host.jsx writes done|failed|late/<id>.json itself: a job whose callback was lost (panel reloaded) still ends
  function resultWritten(id) {
    var ds = ["done", "failed", "late"];
    for (var i = 0; i < ds.length; i++) if (fs.existsSync(path.join(jobsDir, ds[i], id + ".json"))) return ds[i];
    return null;
  }

  // after a reload: a ticket still in running/ is a job ExtendScript may still be working on: watch it, don't redo it
  function adoptRunning() {
    var files = [];
    try { files = fs.readdirSync(path.join(jobsDir, "running")).filter(function (f) { return /\.json$/.test(f); }); } catch (e) {}
    files.forEach(function (f) {
      var id = f.replace(/\.json$/, "");
      if (resultWritten(id)) { try { fs.unlinkSync(path.join(jobsDir, "running", f)); } catch (e) {} return; }
      if (busy) return;
      var ticket = {}, job = {};
      try { ticket = JSON.parse(fs.readFileSync(path.join(jobsDir, "running", f), "utf8"));
            job = ticket.job_file ? JSON.parse(fs.readFileSync(ticket.job_file, "utf8")) : ticket; } catch (e) {}
      busy = id;
      prog = { file: path.join(jobsDir, "progress", id + ".json"), output: job.output_tmp, est_bytes: ticket.est_bytes || null,
               step: "adopted", detail: "panel reloaded during the job", bytes: 0, pct: null, changed: now(), adopted: true };
      say("adopted running job " + id + " after a panel reload");
    });
  }

  function tick() {
    heartbeat();
    if (busy && resultWritten(busy) && !(prog && prog.pendingCallback)) {   // ended without our callback
      say("job " + busy + " ended (" + resultWritten(busy) + "/, written by host.jsx)");
      try { fs.unlinkSync(path.join(jobsDir, "running", busy + ".json")); } catch (e) {}
      busy = null; prog = null; state("idle", "ok"); heartbeat();
    }
    if (busy) return;
    var files;
    try { files = fs.readdirSync(path.join(jobsDir, "inbox")).filter(function (f) { return /\.json$/.test(f); }).sort(); }
    catch (e) { ensureDirs(); return; }
    if (!files.length) return;
    var f = files[0], id = f.replace(/\.json$/, "");
    var running = path.join(jobsDir, "running", f);
    try { fs.renameSync(path.join(jobsDir, "inbox", f), running); } catch (e) { return; }   // make.py cancelled it
    var started = Date.now();
    var ticket, job;
    try {
      ticket = JSON.parse(fs.readFileSync(running, "utf8"));
      job = ticket.job_file ? JSON.parse(fs.readFileSync(ticket.job_file, "utf8")) : ticket;
    } catch (e) { busy = id; finish(id, false, { error: "bad job json: " + e }, started); return; }
    var progFile = path.join(jobsDir, "progress", id + ".json");
    busy = id;
    prog = { file: progFile, output: job.output_tmp, est_bytes: ticket.est_bytes || null, step: "queued", detail: "",
             bytes: 0, pct: null, changed: now(), pendingCallback: true };
    heartbeat();
    say("job " + id + " (" + (job.kind || "?") + " " + job.width + "x" + job.height + ")");
    state("editing " + id + "…");
    evalES('$.evalFile("' + esc(hostJsx) + '")', function () {
      evalES('NB.run("' + esc(ticket.job_file || running) + '", "' + esc(progFile) + '")', function (res) {
        var out;
        try { out = JSON.parse(res); } catch (e) { out = { ok: false, error: "ExtendScript: " + res }; }
        finish(id, !!out.ok, out, started);
      });
    });
  }

  ensureDirs();
  say("bridge 1.2.0 started, jobs: " + jobsDir);
  adoptRunning();
  evalES('$.evalFile("' + esc(hostJsx) + '")', function () {
    evalES("NB.ping()", function (res) {
      try { appInfo = JSON.parse(res); } catch (e) { appInfo = { raw: res }; }
      say("Premiere " + (appInfo.version || "?") + " build " + (appInfo.build || "?"));
      state("idle", "ok"); heartbeat();
    });
  });
  setInterval(tick, 2000);
})();
