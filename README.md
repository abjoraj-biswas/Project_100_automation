# Video factory: five YouTube channels in one command

| channel | engine | content | per run (default) |
|---|---|---|---|
| **news-daily** | 2D motion graphics, edited in Adobe Premiere Pro (FFmpeg backup) | trending news from 47 RSS feeds, facts only from the sources | 2 videos |
| **football** | same engine, football theme (pitch green, scoreboard, table bars, formations, timelines; no crests/logos/photos) | ~2/3 football news (BBC, Sky, ESPN FC, Goal, Guardian, Indian football/ISL…), ~1/3 knowledge videos from Wikipedia fetched at run time | 2 videos |
| **kids-cartoon**, **kids-education** | Blender 3D (EEVEE, 8 samples), 2D backup per scene | original AI stories, never repeated (story ledger), made for kids | 2 videos each |
| **horror** (Midnight Tales) | Blender 3D horror sets + host Sam, 2D backup per scene | original 13+ spooky fiction, 2-3 min + a 40-55 s vertical teaser Short | 2 videos (1 story + teaser) |

```bash
python3 make.py --all                        # every channel, in order news-daily, football, kids-cartoon,
                                             # kids-education, horror (videos_per_execute each, default 2 = 10 videos)
python3 make.py --all --simulate             # the whole plan without Claude/TTS/rendering
python3 make.py <channel> [--videos N]       # one channel
python3 make.py --list                       # channels with engine + content (retired ones apart)
python3 make.py --plan kids-education         # the next 10 planned videos (content/topic_plan.json; also kids-cartoon)
python3 make.py --today                      # today's totals per channel (made, ready, needs review, cost)
python3 make.py news-daily --only short_1    # news: build only some videos (roundup | short_N)
python3 make.py news-daily --editor ffmpeg   # news: skip Premiere
python3 make.py --check-premiere             # 5-second test sequence through the Premiere bridge
python3 -m engine.news fetch football             # only fetch candidates (news/<date>/<channel>/stories.json)
python3 -m engine.football_knowledge fetch --topic pele   # fetch + cache one Wikipedia topic
python3 -m engine.history similar kids-cartoon:3 kids-cartoon:6     # ledger: compare two stories
```
Use miniconda's python (`/opt/miniconda3/bin` first on PATH): it has PIL, numpy, PyYAML.

### `--all` and the output folders
One lock covers the whole execution; each channel runs as its own child process, so a channel that crashes is logged
(errors.log) and the next one still runs. Batch channels shrink their last batch to fit the count and log the choice.
Everything lands in **output/<date>/exec_<HHMM>/ready/<channel>/** and **needs_review/<channel>/** (with
REASONS.txt); the working folders stay in output/<date>/<channel>/. The last line is one JSON for n8n:
`{"ok", "exec_dir", "channels": {"news-daily": {"made", "ready", "needs_review", "cost_usd", ...}, ...},
"total": {...}, "minutes", "report"}` (report = logs/daily/<date>.md, per-channel table).

### Story ledger (kids + horror): never the same story twice
history/<channel>.jsonl keeps title, topic, premise, plot beats, characters + side characters, setting, lesson/twist
and key phrases of every video, forever. Before anything is drawn, `engine/history.py` rejects a new script with the
same title or premise, > 20 % shared 3-word phrases, repeated sentences, or a Haiku similarity ≥ 6/10 against the 5
closest earlier stories. Claude then rewrites (max 2 times), else the video goes to needs_review. A topic may repeat
only with a new story, setting, side character and lesson. CREATE prompts carry a summary of the last 30 premises.

### Style guide (every channel): docs/style-guide.md
Every CREATE reads `docs/style-guide.md`, picks one format template (SPLIT_SCREEN, QUESTION_HOOK, PARABLE, FAMILY_POV,
ONE_FACT, STORY_ADVENTURE) and writes `template`, `series`, `hook_title` and `caption` into script.json. Channel
defaults live in channels.yaml `style:`. `engine/style_check.py` (run by the review) fails a video with no hook title
in the top third within 1 s, no/unknown template, a caption without a question or emoji, or a banned element; for the
kids channels' STORY_ADVENTURE also < 12 or > 20 scenes, < 3 sets, any shot > 5 s, a too-dark frame, flicker, or a
frame flagged by an independent Haiku look at review/frames.png. status.json records `format`, `series`,
`scene_count`, `locations`, `shots`, `hook_title`, `caption` and `style_checks` (pass/fail per check).
Check any built video by hand (read-only): `python3 -m engine.style_check <video_dir>`.

**Shorts are vertical (engine/shorts.py).** Every STORY_ADVENTURE video, and any story video whose duration_range ends
at ≤ 60 s, renders 1080×1920: Blender reframes each shot for 9:16 (zoomed in, host centred and lifted above the
caption band, the group of friends kept in frame) and the 2D backup crops a sharp 9:16 window from its 2× canvas.
Hook title, captions, bubbles and the countdown stay in the safe zone (x 60-930, y 150-1526: clear of YouTube's
buttons and bottom 20 %), recorded in `.work/overlays.json`; the review fails a Short that is not 1080×1920 or has a
text box outside it (`vertical_1080x1920`, `text_safe_zone` in status.json). Kids STORY_ADVENTURE is 45-60 s with
tight pacing, and `output/history/<channel>.json` (engine/variety.py) keeps videos from repeating sets, mystery
types, hook openings and caption questions. Long-form videos (horror main story, news roundups) stay 1920×1080.

### Kids (made for kids)
Both kids channels use STORY_ADVENTURE by default ("Bibi's Little Mysteries", "Hoot's Clue Quest"): 12-20 scenes,
≥ 3 sets (kitchen and park were added: `blender -b --python-expr "import sys; sys.path.insert(0,'assets/blender/scripts');
import build_all; build_all.main('storysets')"` rebuilds only those two), camera cuts inside a scene
(`"camera": [{...}, {"shot": ..., "at": s}]`), quick zooms, over-the-shoulder shots, the `adventure` music bed and
playful SFX (engine/kids_audio.py). No comment/poll/subscribe prompts anywhere and no pinned comment (checked by
regex). After the build ONE Haiku call checks child safety, that the habit is shown correctly, and the facts. Same
review as before (1080p, length, voice, captions, every scene in 3D).

### Football
News: trending = 2+ outlets in 24-36 h, rotation over results / transfers / leagues / Indian / international, used
stories remembered in used.json; unconfirmed transfers are flagged `reported` and must be told as reports (checked).
Knowledge (`knowledge_share` 0.34): a topic from 51 in 10 rotating categories (history/football_knowledge.jsonl, never
repeated), Wikipedia API plain text cached in news/<date>/football/wiki/, facts only from that text, description lists
the pages + CC BY-SA 4.0 attribution; one 2-4 min landscape video + 1 Short. Voices en-GB-RyanNeural (host) /
en-IN-PrabhatNeural (quiz).

### Horror
Original fiction, 13+, no gore/self-harm/real crimes/real people; 8-12 scenes, 2-3 min, rotating sub-genre (8),
interactive moments (a choice, spot-the-clue, theory question) + pinned comment. Blender: 6 low-poly night sets
(assets/blender/sets/: haunted_hallway, abandoned_house_exterior, forest_path, old_bedroom, elevator, basement;
moonlight + one practical light + light volumetric fog) and Sam (assets/blender/horror_host.blend: a friendly young
person in a hoodie with a torch). Actions walk, look_around, hold_torch, open_door, freeze, run, hide, gasp; props
door, candle, torch_beam, old_phone, music_box, mirror, lantern, footprints, flickering_bulb, shadow_figure (faceless
silhouette); camera handheld / reveal / push_in / pan. ~0.5 s per 1080p frame at 8 samples. Audio: deep slow narrator
(en-US-GuyNeural, -20 %, -6 Hz), procedural drone + room tone ducked under the voice, 12 SFX, limited to -1 dB peak.
The teaser Short (1080x1920) is cropped from the same 3D frames and ends on a cliffhanger. Review adds: flicker ≤ 3
flashes/s, peak ≤ -1 dB, teaser format/length; Haiku gate for gore, real people/places, copying, 13+.
Rebuild the assets (never during runs): `blender -b --factory-startup --python-expr "import sys;
sys.path.insert(0,'assets/blender/scripts'); import build_horror_all; build_horror_all.main()"` → also writes
assets/blender/previews/horror_*.png and horror_timing.json.

### Tokens and cost
One Sonnet CREATE per batch (news) or per video (story), max 30 turns, preview capped at 2 per phase; Haiku for the
safety checks and the ledger similarity. Cost is logged per channel (videos.csv, news_runs.jsonl, daily report).

# News channel details (news-daily and football)

## How a run works

| phase | who | what |
|---|---|---|
| FETCH | Python (`engine/news.py`) | 47 free public RSS feeds by category (top, tech, science/health, business, sports, entertainment; India + global; list in channels.yaml). Titles, summaries, links, times only. Fresh every run (~6 s). Last 24 h; drops live/developing blogs, unconfirmed rumours, graphic violence, celebrity gossip (`gossip_words` in the title, `gossip_text_words` anywhere; a cluster that is ≥ 30 % gossip is dropped whole); clusters headlines; "trending" = 2+ outlets; skips stories used today/yesterday; 8-10 candidates, ~2 India : 3 global → news/<date>/news-daily/stories_runN.json |
| CREATE | `claude -p` (sonnet, ≤ 30 turns, ONE call) | reads stories.json + CLAUDE.md only; picks 3-5 stories; writes ONE src/script.json (roundup + Shorts + titles, description, tags, pinned comment, community post, Shorts stickers); history check; `--preview` (Python frames, real voice lengths, fact/structure/timing checks) |
| BUILD | Python (`engine/news_build.py`) | edge-tts per beat (Neerja host / Prabhat quiz voice, retries + fallback), frame-exact timeline, captions (.srt, script text timed by word boundaries), news music bed ducked under the voice + countdown ticks/reveal dings, motion graphics as ProRes 4444 alpha clips (`engine/news_gfx.py`), job.json, EDIT (below), review, extra files |
| VERIFY | Python + one `claude -p --model haiku` | hard rules, independent fact check, gate → ready/ or needs_review/ |
| FIX | `claude -p` (≤ 15 turns, ≤ 2 rounds) | only for script-fixable failures (review, hard rules, independent check); rebuilds only the affected videos; never for Premiere/format problems |
| FINISH | Python | status.json (ok, issues, renderer per video) |

Lock, crash rules and logs are as before: one run at a time (`logs/make.lock`), a temporary crash is rebuilt once,
`logs/project.log` gets one line per step (with cost per Claude phase), `logs/runs/<date>_news-daily_videoN.log`
the full transcript.

## One execution = N new videos (`--videos N`)

```bash
python3 make.py news-daily               # 10 NEW videos (channels.yaml videos_per_execute), every time you run it
python3 make.py news-daily --videos 50   # 50 new videos: 10 batches, takes several hours (~20-30 min per batch)
python3 make.py news-daily --videos 10 --simulate   # the batches it would make, no Claude, no rendering
python3 make.py --today                  # today's executions, videos, verified / needs review, cost
```
There is no daily schedule or limit: every execution makes another N (`daily_target: 0` = off; set it > 0 only if
you want a cap on today's total). One execution takes the lock once and loops **batches** until N new videos exist:
- a batch = `per_run` (1 roundup of 4 stories + 1 Short per story = 5 videos), ONE Claude CREATE call, fresh news,
  the next category focus from `rotation`, its own `output/<date>/news-daily/videoN/` folder; stories used today or
  yesterday are never repeated (used.json is updated after every batch), unless there is new information;
- the last batch shrinks to fit exactly: 4 left → roundup of 3 + 3 Shorts; 3 left → roundup of 2 (shorter length
  range) + 2 Shorts; 2 or 1 left → Shorts only (logged as `plan-fit`);
- a crashed batch is logged (logs/errors.log) and the next one starts; 2 crashed in a row → stop. Fewer fresh stories
  → the pool widens (36 h, then all categories); nothing fresh left → stop cleanly and report how many were made.
  Safety cap: `max_batches_per_run` (12);
- at the end, `output/<date>/news-daily/exec_<HHMM>/ready/<videoN>_<video>/` holds every verified video of the
  execution (hard links: the mp4 + titles, description, tags, stickers...), so all of them are in one place;
- the LAST stdout line is one JSON object for n8n: `{"ok", "requested", "videos_made", "verified", "needs_review",
  "batches", "cost_usd", "folders", "ready_dir", "report"}` (+ `"stopped"` if it stopped early). Exit 0 unless every
  batch crashed. `logs/news_execs.jsonl` gets one line per execution; the daily report lists the executions.
- Claude may run the preview at most 2 times per CREATE and once per FIX: the preview command itself refuses more
  (`max_previews` in channels.yaml). The preview also runs the title / quiz-answer / story-age rules, so those are
  fixed before the build instead of in a FIX round.

Fresh stories: every batch re-fetches (feeds fetched < 10 min ago are reused: `news/_feed_cache/`), skips repeats
(same link, same key words or the same rare names) unless a newer source brings a new number or event (then the
story is an "update" and must say what is new), rotates the focus (top news → tech + science → sports +
entertainment → business + money → world + India) and widens when fewer than 4 are fresh. Disk: `keep_media: false`
deletes a finished batch's ProRes alpha clips and older build rounds.

## Build rounds, the watchdog and Premiere's media cache

- **Every build round writes NEW media**: `premiere/media/<video>_r<N>/` with its own `premiere/<video>_r<N>.prproj`
  (N = 1 for the first build, 2 for the first FIX rebuild...). Premiere never sees a file it cached in an earlier
  round, which is what caused "Error retrieving frame N at time ..." and the export stuck at 96 %. When the run is
  finished, older rounds' media folders and projects are deleted (unless `keep_media: true`).
- **Before every job** the bridge closes every open project in Premiere **without saving**, so don't keep your own
  project open in Premiere while make.py runs. After importing, it fails the job (no export) if any clip is offline
  or missing.
- **Watchdog**: host.jsx writes `premiere/jobs/progress/<job>.json` at each step (start, import n/N in batches of 12,
  place n clips, captions, export started/finished, save) and the panel watches the export file grow; the heartbeat
  shows `{step, detail, bytes, pct (estimate), idle_s}` and make.py prints it every 30 s. No change for **180 s** →
  the panel writes `failed/<job>.json` ("watchdog: no progress ...") and make.py uses the FFmpeg backup at once
  (Python also gives up at 210 s as a safety net). ExtendScript can't be interrupted: Premiere stays busy until its
  call returns (its late result goes to `premiere/jobs/late/`), and until then new jobs go straight to the backup.
  **After updating main.js, restart Premiere** (closing the panel tab does not unload it: it is started in the
  background with Premiere); host.jsx reloads by itself before every job.
- **Clearing Premiere's media cache** for this project's media (do it if old frame errors persist): quit Premiere,
  then either Premiere → Settings → Media Cache → "Delete..." → "Delete all media cache files" (next start re-indexes),
  or delete only the cache entries of this project's clips:
  `~/Library/Application Support/Adobe/Common/Media Cache Files/` and `.../Common/Media Cache/` entries whose names
  start with `gfx_`, `chrome_`, `cap_`, `wipe_`, `bg`, `voice_` or `music` (and `.cfa`/`.pek` files of those).
  With per-round media folders this should not be needed any more.

## FIX rounds rebuild only what changed

Every review/verification issue is mapped to its video (`roundup`, `short_N`; "story B ..." → the videos about B;
title/tag issues → no re-render). After a FIX, the hash of each video's beats is compared with before: the rebuild
set = the flagged videos + the videos whose beats changed (`--only`); everything else is logged "unchanged, kept".
A FIX that changes no beats only rewrites the extra files and re-runs the review (`--review-only`).
A finished video is never overwritten in place: the new build goes to `final.new.mp4` / `short_N.new.mp4`, is checked
(size, 24 fps, H.264/AAC, length), and only then replaces the old file; if the rebuild fails, the old file is kept
(logged, and a line in logs/errors.log). Check a plan by hand:
`python3 -m engine.news_check rebuild-plan <video_dir> --before <script.json before the fix> [--issue "..."]`.

## Verification gate, ready/ and needs_review/

After the review, `engine/news_verify.py` (also `python3 -m engine.news_verify <video_dir>`):
1. **Hard rules** (no Claude): quiz/guess answers match the story's facts and the reveal gives the answer; every URL
   in description.txt / short_N_description.txt is a source in stories.json; titles have no numbers/names that are
   not in the script; no picked story older than 48 h unless it is an update.
2. **Independent fact check**: one `claude -p --model haiku` call (max 3 turns, `--tools ""`, no MCP servers, no
   settings, run from an empty temp folder so it never sees CLAUDE.md) gets ONLY the sources and the final narration +
   on-screen text, and returns `{video, claim, verdict, reason, source, flag, risk}` per claim →
   `review/verification.json` (with its cost). After a FIX only the rebuilt videos are checked again.
3. **Gate**: a video is verified only if its automated checks, the hard rules and the independent check (no
   "contradicted", no high risk) pass → `review/gate.json`, `status.json` (`verified` per video + reasons).
   Script-fixable failures go to FIX (≤ 2 rounds), then verify again.
4. **Sorting** (hard links, no extra disk): `ready/<video>/` = the mp4 + titles, description, tags, stickers, pinned
   comment, community post; `needs_review/<video>/` = the same + `REASONS.txt` (plain English). A failed video is
   never in ready/. needs_review videos still count toward the daily target. An FFmpeg-backup build is a warning
   (NOTES.txt), not a failure.

## Logs

- `logs/videos.csv`: one row per video (date, time, run, video, title, stories, categories, outlets, editor, length,
  verified, main reason, rebuilt rounds, run cost, file).
- `logs/daily/<date>.md`: rewritten after every batch: totals (made, verified, needs review, executions, batches, cost,
  minutes), the executions,
  day's videos, stories covered, failures/backups, warnings (few fresh stories, Premiere fell back, disk < 20 GB).
- `logs/errors.log`: one line per crash/failure: time | run | step | error | next: what happened next.
- `logs/project.log`, `logs/runs/`, `logs/news_runs.jsonl` as before.
- **For n8n**: the LAST stdout line of every execution is one JSON object (see "One execution = N new videos");
  each batch prints a `[batch] {...}` line before it. Exit 0 unless every batch crashed.
- `logs/news_execs.jsonl`: one line per execution (requested, made, verified, needs review, batches, cost, minutes,
  folders, exec_<HHMM> folder, why it stopped).
- `python3 make.py --today`: today's executions and their batches, verified vs needs review, cost, the daily report.

## Editing in Premiere Pro (main) and the FFmpeg backup

Found on this Mac: **Adobe Premiere Pro 2027 (27.0.0, build 88)** + Media Encoder 2027. It supports both CEP
(ExtendScript, CSXS 12) and UXP. The bridge is a **CEP panel + ExtendScript**: it installs with a symlink (no UXP
Developer Tool / signed .ccx needed), unsigned panels are allowed via `PlayerDebugMode`, and ExtendScript has
`exportAsMediaDirect` (export without the Media Encoder queue). There is no AppleScript dictionary, so a panel inside
Premiere is the only way to script it.

**Setup (once)**
1. `python3 make.py --install-premiere`: links `premiere/newsbridge` into
   `~/Library/Application Support/Adobe/CEP/extensions/com.project100.newsbridge` and sets
   `defaults write com.adobe.CSXS.12 PlayerDebugMode 1` (also 9-11).
2. Quit and restart Premiere Pro (it only scans for panels at launch).
3. In Premiere: **Window → Extensions (Legacy) → News Bridge**. The panel says "idle". Dock it anywhere; Premiere
   reopens it with the workspace next time.
4. `python3 make.py --check-premiere`: a 5-second test sequence must come back as `premiere/check/check.mp4`.

**During runs Premiere must be open with the panel loaded** (the Home screen is fine). Don't work in Premiere
while a job runs (the bridge creates/closes projects and exports). No Claude and no MCP tools touch Premiere.

**How a job runs**: news_build writes `premiere/media/<video>/job.json` (sequence size/fps, every clip with
track/start/in/out, a voice wav per beat, the ducked music bed, the .srt, transitions, export preset) and drops a
ticket in `premiere/jobs/inbox/`. The panel (`main.js`, polls every 2 s, writes `premiere/jobs/heartbeat.json`)
runs `host.jsx`: new project `output/.../premiere/<video>.prproj` → import → sequence from the background clip
(1920×1080 or 1080×1920, 24 fps) → tracks V1 BG, V2 GFX, V3 CHROME (brand, story progress, score, source line),
V4 CAPTIONS (styled, burned in), V5 FX (story wipes), A1 VOICE, A2 MUSIC → the SRT goes into the bin (Premiere's
export preset burns in any caption track, so none is placed: drag the SRT onto the timeline for editable captions and
switch V4 off) → save →
H.264 export (preset `00 - Match Source - High bitrate.epr`) → `done/` or `failed/` file. The .prproj stays: open it
to tweak by hand. `host.jsx` is reloaded before each job, so edits to it need no Premiere restart.
The panel logs to `premiere/jobs/bridge.log`.

**Automatic backup**: if Premiere is not running, the panel's heartbeat is stale (> 20 s), the job fails, or no
answer comes within the timeout (channels.yaml `premiere.timeout_roundup` / `timeout_short`), the same job.json is
rendered by `engine/ffmpeg_edit.py` (same tracks overlaid, same audio, captions burned in). The log says
`premiere failed -> ffmpeg backup`, status.json lists the issue (`built by the FFmpeg BACKUP ...`) and the review
marks the renderer per video. A video is always produced.

## Facts and fairness

- Scripts may only use facts in that story's stories.json text. `engine/news_check.py` checks every number and
  proper name (narration, headlines, questions, answers, visuals) against the story's sources, and quotes word for
  word; the preview and the review flag anything else. Decoy quiz options are exempt (only the answer is a fact).
- Own words, neutral; polls ask predictions/preferences, never "who is right"; no hot takes on politics/religion.
- Visuals are icons, maps, numbers and text only: no photos, logos or likenesses.
- Map: Natural Earth 1:10m countries, **India point of view** (public domain), simplified into
  `assets/news/countries.json` by `assets/news/make_map.py`; licence in `assets/news/NATURAL_EARTH_LICENSE.md`.
- Feed terms: Google News' and some publishers' RSS notices say "personal, non-commercial use". The factory only
  takes facts (titles/summaries) and links the sources, but check the terms before monetising.

## Review (`engine/news_review.py` → review/auto_review.json, status.json)

Per video: 1920×1080 (roundup) / 1080×1920 (Shorts) at 24 fps, H.264/AAC (ffprobe); length in range; audio level;
captions present; fact check; hook in the first seconds; a participation beat at least every 25 s (roundup);
Shorts reveal by ~70 %; every guess/quiz has a reveal; 3 recap questions + score + cta; **which renderer built it**.
`issues` (content, go to FIX) and `notes` (renderer/format, reported only). review/frames.png: one frame per beat.

## Output of one run

```
news/<date>/news-daily/stories_runN.json   each run's candidates; used.json = stories used that day
output/<date>/news-daily/videoN/
  src/script.json                          Claude's script (Python adds each story's sources)
  src/stories.json src/plan.json           the run's candidates and plan (stories, roundup yes/no, focus)
  final.mp4  captions.srt                  16:9 roundup
  shorts/short_N.mp4  short_N.srt  short_N_stickers.txt   9:16 Shorts + the poll/quiz sticker text for the app
  titles.txt description.txt tags.txt pinned_comment.txt community_post.txt    copy-paste ready
  premiere/<video>_r<N>.prproj             Premiere project of build round N (open and tweak)
  premiere/media/<video>_r<N>/             its clips, voice, music, job.json
  ready/<video>/  needs_review/<video>/    the sorted upload packages (REASONS.txt for needs_review)
  review/ preview.png frames.png auto_review.json verification.json gate.json     status.json
```
Disk: the alpha clips are ProRes 4444 (~2 GB per roundup); delete old `premiere/media` folders when done with them.

## Layout

```
channels.yaml            news-daily (feeds, filters, voices, palette, lengths, region mix, story count, Premiere
                         timeouts + export preset) and the retired kids channels
make.py                  the single command (news flow + retired kids flow)
CLAUDE.md                rules for the headless Claude runs (news schema); docs/kids_CLAUDE.md = retired kids rules
engine/news.py           RSS fetch, filters, clustering -> stories.json
engine/news_check.py     fact / structure / timing checks
engine/news_gfx.py       motion-graphics templates (16:9 + 9:16), map, icons, captions, wipes, ProRes encoding
engine/news_build.py     voice, timeline, captions, music, clips, job.json, edit, extras; --preview
engine/premiere.py       bridge client: install, status, run_job (timeout/heartbeat), check
engine/ffmpeg_edit.py    FFmpeg backup editor (same job.json)
engine/news_review.py    automated review + frames sheet; status
premiere/newsbridge/     the CEP panel (manifest, main.js, host.jsx);  premiere/jobs/ its job folders
engine/build.py, review.py, kit.py, blender_render.py, ...   kids engine (retired; build.py's TTS/caption code is reused)
backup/*.news.bak        copies of every file changed for the news factory
```

## Gotchas

- `edge-tts` needs network. `en-IN-PrabhatNeural` sometimes returns no audio: each line is tried 3 times, then
  falls back to the host voice (logged as `tts voice-fallback`).
- FFmpeg (Homebrew) has no libass/drawtext: every caption and text is drawn by Python.
- Reuters and AP have no public RSS any more, so they are not in the feed list.
- Costs: `grep "make  *| end" logs/project.log`.
