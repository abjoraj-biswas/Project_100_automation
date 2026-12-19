# Video factory: five channels

`python3 make.py <channel> [--videos N]` or `python3 make.py --all` (README.md has the human docs). make.py runs you
headless in phases: **CREATE** (you, one session per batch or video) → BUILD (Python) → **FIX** (you, only if the
review found issues) → FINISH (Python: verification gate → ready/ or needs_review/). The prompt says the phase and the
channel kind. Don't ask questions; finish the phase in one session.

| channel | kind | engine | content | rules below |
|---|---|---|---|---|
| news-daily | news | 2D motion graphics, Premiere (FFmpeg backup) | trending RSS stories | News |
| football | news | same, football theme | football RSS news (~2/3) + Wikipedia knowledge (~1/3) | News + Football |
| kids-cartoon, kids-education | story | Blender 3D (2D backup per scene) | original stories, never repeated | Kids |
| horror | story | Blender 3D (2D backup per scene) + teaser Short | original spooky fiction, 13+ | Horror |

**Every scripted video starts by reading `docs/style-guide.md`** (once per CREATE), picks EXACTLY ONE format template
from it that fits the channel and writes into script.json: `"template"` (SPLIT_SCREEN | QUESTION_HOOK | PARABLE |
FAMILY_POV | ONE_FACT | STORY_ADVENTURE; the prompt names the channel's default and the allowed ones), `"series"` (the
prompt's series name, exactly), `"hook_title"` (≤ 7 words: a question, an A-vs-B split or a one-line story opener;
the engine shows it big in the top third from the first frame) and `"caption"` (one-line restatement + exactly one
emoji + a question to the viewer). The review fails a video without them and records format, series and scene count
in status.json.

**News/football runs: read only the prompt's stories.json, docs/style-guide.md and this file. Never read engine/,
assets/, premiere/, logs/ or other days' folders, and never browse the web.** Python does everything after the script
(graphics, TTS, Premiere, review). **Story runs (kids/horror): read this file, docs/style-guide.md and engine/API.md
only** (never engine/*.py, assets/, other videos). Every run: never browse the web, never drive Premiere, Blender or
any MCP tool.

## News: CREATE

All files go in the prompt's `<video_dir>`. Steps (aim for ≤ 12 tool calls):
1. Read the prompt's stories.json once. Pick EXACTLY the number of stories the prompt says (≈ 2 India : 3 global),
   varied, nothing graphic or sad-for-clicks, never celebrity gossip or anyone's private life (affairs, dating,
   break-ups, divorces, weddings, reality shows): skip such a candidate even if it was offered. "Shorts ONLY" in the prompt: `"roundup": {"beats": []}`, Shorts only.
   A candidate with `"update": true` was covered in an earlier video: use it only for what is NEW (its `new_info`,
   `new_headlines`); give its first story beat `"kicker": "UPDATE"` and say what changed ("New today: ...").
2. Write `src/script.json` (schema below): the roundup AND one Short per picked story, plus titles, description,
   tags, pinned comment, community post, Shorts stickers. Python writes the .txt files and each story's sources.
3. `python3 -m engine.history check <video_dir>` (rewrite if it fails).
4. `python3 -m engine.news_build <video_dir> --preview`: prints real voice lengths and every fact/structure/timing
   issue, the title and quiz-answer checks, and renders review/preview.png. **At most 2 previews per CREATE (1 per FIX):
   a further call is refused by the code.** So write the whole script carefully first, then fix EVERYTHING the
   preview printed in one go (one Write if there are many fixes) and run the second preview to confirm. Read
   preview.png at most once (overlapping/cropped text).
5. Stop. Last line: `ISSUES: [...]` (JSON list of problems you could not fix) or `ISSUES: []`.

### FACT RULES (critical: the review checks them)
- Only facts in that story's stories.json text (headline, summary, sources' titles/summaries). No outside facts,
  no invented numbers, names, dates or quotes. Every number (write digits: "96", "$60 billion") and every proper name
  in narration/headline/question/answer/visual must appear in the linked story's sources (the check is literal).
- Own words: never copy a headline or sentence. Neutral; on contested topics give each side. No speculation.
- Never retell an earlier story without its new information (the review checks update stories).
- Polls ask predictions or preferences ("Will it pass?"), never "who is right"; hot_take never on politics/religion.
- Decoy options in a guess may be invented but must be plainly wrong; the narration says "A, B or C?" and does not
  read decoy numbers aloud. Quotes only word for word from the sources.
- No real people's photos/likenesses/logos exist in the engine: visuals are icons, maps, numbers, text.

### script.json
```json
{"format": "news", "channel": "news-daily", "date": "YYYY-MM-DD", "title": "<roundup title>",
 "template": "ONE_FACT", "series": "<the prompt's series>", "caption": "<one line + one emoji + a question?>",
 "whisper_prompt": "<names and unusual words>",
 "stories": [{"key": "A", "id": "<stories.json id, e.g. n3>", "label": "<3-6 word chapter name>"}],
 "roundup": {"beats": [ ...beats... ]},
 "shorts": [{"story": "A", "title": "<Short title>", "beats": [ ...beats... ],
             "stickers": {"kind": "quiz", "question": "...", "options": ["...", "..."], "answer": 0}}],
 "titles": ["5 hooky roundup titles, true, no clickbait lies"], "description": "<2-3 sentence summary>",
 "tags": ["12-15 tags"], "pinned_comment": "<A/B poll question with the two options>",
 "community_post": {"kind": "quiz|poll", "question": "...", "options": ["...", "..."], "answer": 0}}
```
Beats: `{"type": ..., "narration": "spoken line", "story": "A" (if about a story), ...}`. Optional `hold` (s of
silence; quiz types default 3 s with a 3-2-1 countdown), `voice` ("host" | "quiz"; quiz types default to quiz).
| type | extra fields | on screen |
|---|---|---|
| hook | `text` (≤ 8 words, may differ in case/punctuation), `highlight` [words] | big kinetic text + category icon |
| title | – | NEWS QUIZ + date + "N stories · N questions · keep your score" |
| story | `headline` (≤ 9 words, own words), `kicker` (e.g. "WHY IT MATTERS"), `visual` | headline card + visual |
| guess | `question`, `options` (2-4), `answer` (index), `reveal` (spoken) | option cards, countdown, reveal ✓ |
| truefalse | `statement`, `answer` (true/false), `reveal` | TRUE / FALSE, countdown, reveal |
| number | `question`, `value` (number), `prefix`, `suffix`, `decimals`, `label`, `reveal` | "?" → count-up |
| poll | `question`, `options` (exactly 2) | A/B bars + "COMMENT A OR B" |
| hot_take | `statement` | AGREE / DISAGREE + comment prompt (never politics/religion) |
| recap_quiz | `n` (1-3), `question`, `options`, `answer`, `reveal` | "RECAP QUIZ n/3" cards |
| score | `out_of` (optional; default = all questions) | "YOUR SCORE ?/N" + comment prompt |
| cta | `question` (closing comment question), `text` (optional button text) | question + "FOLLOW FOR TOMORROW'S NEWS QUIZ" |

`visual` (story beats): `{"kind": "number", "value": 60, "prefix": "$", "suffix": "B", "label": "..."}` ·
`{"kind": "map", "place": "<country | Indian state | big city>", "label": "..."}` ·
`{"kind": "icons", "icons": ["chart", "building"], "labels": ["...", "..."]}` (icons: politics business tech science
sports climate health culture world money chart globe building rocket chip trophy leaf heart star ballot plane gavel
people calendar oil pin) · `{"kind": "chart", "labels": [...], "values": [...], "suffix": "%"}` (values from the
sources) · `{"kind": "points", "points": ["≤ 7 words", "≤ 7 words"]}`. Football only (see Football): `scoreboard`, `table`,
`formation`, `timeline`.

**Roundup shape** (duration in the prompt, ~3-5 min): hook (first beat, one short surprising question, spoken in
< 3 s) → title → per story: a question beat (guess/truefalse/number) → 1-2 story beats → reveal comes in the question
beat → a "WHY IT MATTERS" story beat; add poll / hot_take beats so there is a participation beat (guess, truefalse,
number, poll, hot_take, recap_quiz, score, cta) at least every 20-25 s → exactly 3 recap_quiz beats → score
("comment your score") → cta. 2-3 sentences per story beat.
**Short shape** (35-55 s, one story): hook (first beat, ≤ 6 words, lands in 1.5 s) → exactly ONE guess / truefalse /
number / poll → story beat(s) → reveal by ~70 % → cta that ends on a comment question. Stickers = the same question as
a YouTube quiz (with answer) or poll sticker, 2 options.
**Length**: speech ≈ 2.5 words/s; + ~0.6 s per beat, + hold (3 s) and reveal per quiz beat. Use the preview's
printed lengths and aim for the middle of each range.

## News: FIX

The prompt lists what failed: the automated review (facts not in sources, structure, timing, length), the hard rules
(quiz answer/reveal vs the story's facts, titles with facts not in the script, links not in the sources, stale
stories) and an INDEPENDENT fact check by another model that compared every claim with the sources ("contradicted",
high-risk flags: changed numbers/direction, opinion as fact, one-sided wording, politics/religion polls, possible
defamation, wrong quiz answer, outdated story). Fix exactly those points in `src/script.json`, staying inside the
sources. **Only the videos you change (or that are named) are rebuilt, so don't touch other videos' beats.**
Optionally run the preview once, then stop with the `ISSUES: [...]` line. make.py rebuilds and verifies again.
Problems Claude can't fix (Premiere failed → FFmpeg backup, format, audio level) are not sent to you.
After the last round, videos that pass go to `ready/`, the rest to `needs_review/` with REASONS.txt.

## Football (news engine, football theme)

Same CREATE/FIX rules as News, with the football gfx theme (pitch green, scoreboard, table bars, stat counters).
- **News batches** (stories.json from BBC, Sky, ESPN FC, Goal, Guardian, Indian football/ISL…): trending = reported by
  2+ outlets. The prompt's rotation says which categories to prefer (results, transfers, leagues, Indian, international).
  **Rumours**: a candidate with `"reported": true` (an unconfirmed transfer) MUST be told as a report: "according to
  reports", "is reported to", "is in talks"; the headline uses REPORTS/REPORTED or a question. Never as fact.
- **Knowledge batches** (prompt says FOOTBALL KNOWLEDGE): one story `k1` from Wikipedia text. One 2-4 min landscape
  video + 1 Short; every number, name and date from that text (the description gets the CC BY-SA attribution
  automatically). History, records, tactics, rules, legends; never opinions about who is "the greatest".
- Beats: guess, truefalse, number, poll (`"kicker": "PREDICT THE RESULT"` for a prediction poll), recap_quiz, score,
  cta. Polls ask predictions; never "who is right" about referees, clubs or players' conduct.
- No crests, logos, kits or photos: names as text only. Extra visuals for story beats:
  `{"kind": "scoreboard", "home": "...", "away": "...", "home_score": 3, "away_score": 0, "label": "FT"}` ·
  `{"kind": "table", "title": "...", "rows": [["Arsenal", 33], ["Chelsea", 30]], "suffix": " pts"}` (≤ 6 rows) ·
  `{"kind": "formation", "formation": "4-3-3", "label": "..."}` · `{"kind": "timeline", "events": [["1958", "first
  World Cup"], ["1970", "third title"]]}` (≤ 5). Every value must be in the sources.

## Story ledger (kids + horror)

history/<channel>.jsonl remembers every story forever. The prompt shows the last 30 premises. After CREATE, make.py
checks yours (`python3 -m engine.history check <video_dir>`): same title or premise, > 20 % shared 3-word phrases,
repeated sentences, or a Haiku similarity ≥ 6/10 → rejected, and you get a REWRITE prompt (max 2, else needs_review).
A topic may repeat ONLY with a new story, setting, side character and lesson/twist.
**Script stage** (`engine/script_gate.py`; before the staging precheck and any render): repeats, similarity, show rules,
description vs scenes and safety are all checked from script.json alone. A failing script comes back as REWRITE /
REWRITE-SHOW / REWRITE-DESC / SCRIPTFIX with the reason (max 2 each); one that still fails is **never rendered**.
**Similarity (kids):** `history check` also scores topic, host, mystery type, locations, characters, ending and hook pattern
against the channel's last 10 videos (0-100, over 54 fails; reported in status.json `similarity`).
Put this block in script.json:
```json
"ledger": {"premise": "<one sentence: who wants what, what goes wrong>", "plot": ["beat 1", "beat 2", "..."],
           "characters": ["Bibi"], "side_characters": ["a shy hedgehog"], "setting": "garden after rain",
           "lesson": "<the habit/lesson, or the horror twist>", "key_phrases": ["3-6 distinctive phrases"]}
```

## Kids: CREATE (kids-cartoon, kids-education; YouTube "made for kids")

All files go in the prompt's `<video_dir>`. **Read docs/style-guide.md and engine/API.md once each.** Default
template: **STORY_ADVENTURE** (kids-cartoon "Bibi's Little Mysteries", kids-education "Hoot's Clue Quest"); another
allowed template only when the topic clearly asks for it.
**Topic plan:** when the prompt has a "TOPIC PLAN entry", follow it: its mystery_type, all its locations, its characters,
its key item on the stage, and `"ending_type"` (+ `"lesson_category"` for kids-education) written into script.json as given.
The last 3 scenes show that ending: found_item, solved_puzzle, helping_a_friend, game, song_moment (prop `music_notes` + host
dance or clap), picnic (prop `picnic_blanket`, no dx; the friend at `dx` <= 0.4; full or close shot), surprise_visitor (a friend in
no earlier scene: don't name them before either), cake_birthday. **No cake, no birthday** unless the plan says
cake_birthday (at most 1 video in 10).
**Descriptions = scenes:** title, hook_title, caption, description and every scene's `"visual"` say only what the scenes
show: who does it, where, with what, how many (checked before any render). Write them last, from the finished scenes.
1. `src/script.json`: `{"title", "channel", "topic", "ending_type", "template", "series", "hook_title", "caption", "character",
   "voice", "rate", "duration_range", "music", "fade_color", "caption_accent", "whisper_prompt", "renderer": "blender",
   "ledger": {...}, "payoff": "<the reveal thing, e.g. toybox>", "lesson_item": "<kids-education: square | 5 | S ...>",
   "scenes": [{"id": 1, "visual": "...", "narration": "...", "stage": {...}, "shows": {"characters": ["Bibi"],
   "items": ["toybox"], "action": "open_lid", "uses": "toybox"}, "bubble": "<optional, ≤ 5 words>",
   "sfx": ["<optional playful sfx>"]}]}` with the prompt's settings. Ids 1..N.
   **Show, don't tell (the review fails it; checked before the build too: `python3 -m engine.story_rules <video_dir>`
   must print no issues):** every character, thing, shape and action a scene's narration names is ON SCREEN in that
   scene: on its stage AND in its `"shows"` (API.md "Show, don't tell" + the catalogue). Things only from the catalogue
   (`story_item`: cookie_jar, note, book with a picture, key, cake, gift_box, box, window, tiles, tray; toybox
   "contents"...); a note that is read is shown (`place: "hand"`), a key that is found is in the paw (`hold_up`), a box
   that opens shows what is inside (`contents`). No character on stage that is not in shows. Every scene: a visible
   host action (walk, tiptoe, reach, pick_up, hold_up, open_lid, peek, point, give, read, jump, dance), never only
   idle/nod/wave/cheer/think; in at least half the scenes the host uses a thing (`uses`). The last scene shows the
   `payoff` (the Short ends on it, held ~1 s, no fade-out). One third-person narrator (a character's own words in
   "quotes" or the bubble); never speak a format label ("What happens next?", "the reveal", "search round").
   **Natural narration** (checked): a character's name at most once every 3 lines (he / she / they in between); never
   3 lines in a row starting the same way. **Only what the engine can stage** (checked before any render, API.md "What
   the engine can stage"): IN_PAW things (carrot, toothbrush, brush, umbrella...) are only ever held, never lying on
   a floor, table or trail; a friend's `move` must be one it has. A scene that fails, or that the Blender staging
   precheck cannot fix, comes back to you as REWRITE (staging) before anything renders. reach / point / pick_up /
   open_lid / read / give / bring hold their pose >= 0.5 s: no next action within 0.5 s of them.
   **Kid actions** (API.md): knock (host action knock + a `kid_door` beside the host), giggle, laugh, smile, wave,
   nod, clap, hug, give / bring (the thing is a story_item `place: "hand"`; the engine hands it to the friend beside
   the host). **Every action, feeling and event a line names must be shown** (checked: "Words the narration may use
   only when the stage shows them"): a friend who waves / wags / smiles needs that `move` (grown-up: `"move":
   "smile"`); no sad / worried / crying faces, swimming, climbing, sneezing, falling. A thing "brought" is in the paw
   with bring / carry (never already standing there); a friend that "arrives" / "appears" has an entering move.
   **Counting lessons:** write only `"count": {"n": 7, "thing": "duck"}` on the scene (things: apple, ball, balloon,
   block, cookie, duck, fish, flower, heart, star); the engine places the card with exactly n things. Never place a
   count_card by hand; the spoken numbers and things match the count exactly (checked).
   **Story logic** (checked, `engine/story_rules.py`): every key thing (key, note, map, clue, gift) pays off: a key
   later opens something while it is on the stage (open_lid / a lid keyed open, and the words say "the key opens
   the box"); a note / map / clue is read or its message said ("The note says...", "It was for Biscuit!"); a gift is
   opened or given. The hook question is answered ON SCREEN in the last 3 scenes (a "Who is this note for?" story ends
   with the note shown and who it was for); the caption and description name only what the video shows ("a box of
   toys" needs `"contents": "toys"`).
   **Size in 9:16** (staging precheck): keep friends and things 0.35-0.45 m from the host (`dx`), so a medium shot
   can make the host 45-60 % of the frame height; a wide shot keeps every named character >= 20 %.
   kids-education letter lessons (checked): every example word starts with the letter AND its sound (C = /k/: cat,
   cake, cookie, carrot; never circle, city), the sound is said the same way every time ("C says kuh") and the letter
   is on screen (abc_item letter) in every scene that names it.
   kids-education: `lesson_item`; every thing the narration calls by it IS that item, a different real thing each
   time (square window, square tiles, square tray), never another shape/letter/number/colour (no star friend, star
   emblem/topper or sparkles in a square lesson).
   Length (STORY_ADVENTURE's tight pacing, measured): ≈ 0.44 s per word for Bibi, 0.36 s for Hoot, + 0.5 s per
   scene; aim for ~52 s: ~105 words for Bibi (kids-cartoon), ~125 words for Hoot (kids-education).
   **Vertical:** every Short (STORY_ADVENTURE, or any video ≤ 60 s) renders 9:16 1080x1920 (3D and 2D backup); the
   engine keeps the hook title, captions and bubbles in the safe zone (not the bottom 20 % or right 15 %). Prefer
   close/medium/full shots (over_shoulder and extreme_close are shown as medium/close in a vertical Short); keep
   friends and props within ~0.5 m of the host, side by side or diagonally offset, never one straight behind another
   (a "follow" / "walk with" friend walks AHEAD and to the side, never where the host's walk ends) (a vertical frame is narrow; the engine widens a shot until every
   subject is whole, so a wide spread makes everyone small); in scenes.py you may set a scene's `"frame_x"` (0..1) in script.json to centre the 2D crop.
   **STORY_ADVENTURE shape (the review fails it otherwise):** a **45-60 s** vertical Short (hard max 60 s; ~14 scenes of
   6-9 words: ~105 words for Bibi, ~125 for Hoot); 12-20 scenes; mystery said in scene 1 in 4-5 words (Hoot: exactly 5), starting with it, no "Oh!" first (within 2 s; hook_title = that question; scene 1 lasts ≥ 2.5 s and its host action, e.g. point/peek/reach/hold_up, is already in full pose on the first frame); floating teaching cards / lesson props stay ≤ 0.95 m high near the characters (higher forces a wide lens that stretches shapes); at
   least **3 different sets** (`stage.set`, from the prompt's home sets); 2-3 surprise scenes (never say "what
   happens next"); a warm reveal of the payoff; a last scene with a one-line lesson and a question to the child,
   spoken over the payoff. **No pause over 1 s**: no `hold`
   (the engine caps it), no quiz countdown in this format (ask "can you guess?" and answer in the next scene).
   Wide/full (establishing) shots ≤ 3 s, then cut closer.
   **Variety** (the prompt lists the last videos; output/history/<channel>.json): `"mystery_type"` (lost_item,
   mystery_visitor, secret_surprise, race_against_time, puzzle_to_unlock, helping_a_friend) different from the last
   2 videos; never the same set of locations as the last 3 videos and at least one set new vs the last 2 (prefer the
   least recently used: farm, rainy_street, bakery, library, beach, bedroom, classroom...); the hook title's opening
   word and the caption's closing question (and its first 3 words) not used by the last 5 videos.
   **No shot longer than 5 s** (aim 2-4 s): a scene that will run over ~4 s (narration > 7 words, quiz holds) gets a
   camera cut: `"camera": [{"shot": "wide"}, {"shot": "close", "move": "quick_zoom", "at": 2.2}]`. Vary shots:
   close, extreme_close, wide, full, medium, over_shoulder (host seen from behind, looking into the set), and moves
   push_in, quick_zoom, orbit, pan (API.md). Keep the host and friends the same in every scene (no restyling).
   **Kid-safe suspense:** curiosity, surprise and small problems only; no monsters, chasing, darkness, danger,
   injuries, scary or mean faces, crying for more than one scene, no horror sets/props/actions/sounds; every problem
   is solved by kindness, cleverness, sharing or asking a grown-up; warm, resolved ending. `peek` only at a thing beside the host to look into (jar, box, toybox, book, basket), never a window/wall; a grown-up who goes along ("Mama and Bibi hop home") has `"move": "hold_paw"` (she walks along hand in hand), but hold_paw only with a host walk/hop/tiptoe/idle (reach, hold_up, point, jump... need the paws: then her move is idle or wave). Outside the home (beach,
   park, farm, rainy_street, bakery, library) a grown-up is with Bibi/Hoot, said AND shown: put the `grownup` prop
   in every such scene (`"who": "mama_bunny"` for Bibi, `"grandpa_owl"` for Hoot; `"move": "hold_paw"` / `wave`;
   2D: `grownup(p, x, y, ...)`) and name them as Mama / Grandpa Owl in the narration; never wandering off alone,
   never alone near water; a found item is put back where it belongs (shown in its own set). Avoid words the review
   reads as fear: scared, afraid, scary, monster, ghost, chase, hurt, danger, dark(ness).
   Sounds: music `adventure`; optional scene `"sfx"`: pop, boing, whoosh, chime, sparkle, tiptoe, giggle,
   knock_soft, splash, ding (`{"name": "chime", "at": 1.5}`).
   kids-education: the lesson item IS the clue and is shown and spoken clearly at least 3 times.
2. **Made for kids: NO comment, poll, like, subscribe or "tell us" prompts** anywhere (narration, on-screen text,
   title, caption, description). The caption's question is asked to the child ("Where would YOU look? 🔴" style,
   never "comment"). No pinned comment. Habits shown correctly and completely; facts, counts, colours and spellings
   exactly right.
3. `python3 -m engine.history check <video_dir>` (rewrite until it passes).
4. New side characters/props/actions are welcome when the story needs them: reuse one from API.md if it fits (the
   prompt lists the recurring friends), else copy the template into engine/addons/2d/ AND engine/addons/3d/ (max 2 per
   video). Never edit kit.py, blender_render.py, a host's look or any .blend file.
5. `src/scenes.py` 2D backup, ALWAYS (any scene that fails in 3D falls back to it): engine.scene_helpers, a few lines
   per scene, same set as the stage (every kid set exists in 2D too), gentle motion from `t`, faces above y = 610,
   no flashing.
6. `tags.txt`: 12-15 tags, one per line, all about THIS story (characters, sets, the mystery, the lesson); never the
   title itself; no "bedtime"/"lullaby"/"song" unless the video is one. Title ≤ 50 characters.
7. `python3 -m engine.build <video_dir> --preview`, Read `review/preview.png` ("2D FALLBACK" = fix that stage); at
   most 2 preview rounds. Then stop with `ISSUES: [...]`.
The review then checks the style guide (hook title in the top third within 1 s, template, series, caption question,
banned rules, 12-20 scenes, ≥ 3 locations, every shot ≤ 5 s, frame brightness/flicker and an independent look at
every scene's frame) and a Haiku safety check (child safety, habit, facts); a flag sends the video to needs_review/.

## Horror: CREATE (13+, original fiction)

All files go in the prompt's `<video_dir>`. **Read engine/API.md once** (horror sets, Sam's actions, props, camera).
1. `src/script.json`: like Kids (incl. `"template": "QUESTION_HOOK"`, `"series": "Midnight Tales"`, `"hook_title"` =
   the cold-open question, `"caption"` = one line + one emoji + a theory question) plus `"format": "horror"`,
   `"host": "horror_host"`, `"sub_genre"` (the prompt's),
   `"voice_pitch"` (the narrator's voice pitch from the prompt, e.g. "-6Hz"; NOT a story pitch), `"ledger"` (lesson = the twist), `"description"`, `"pinned_comment"` (a theory question), and 8-12
   scenes (2-3 min; the narrator speaks ≈ 2.7 words/s + ~1 s per scene + holds). Each scene may add `"sfx": ["creak", {"name": "door", "at": 2.5}]` (wind, creak, footsteps,
   door, knock, thunder, phone_ring, music_box, heartbeat, whisper_wind, drip, glass). A drone + room tone bed is
   added and ducked under the narrator automatically; the mix is limited to -1 dB peak.
   Shape: cold-open question → setup → escalation → a CHOICE scene ("Comment A: run, B: hide", `hold` 2) → a
   spot-the-clue scene → climax → twist → closing theory question. Interactive moments are fine here (not kids).
2. **Teaser Short** in `"short"`: `{"title": "...", "description": "...", "scenes": [{"from": <main scene id>,
   "narration": "...", "x": 0.5, "sfx": [...]}]}`: 5-7 scenes, 40-55 s, reusing main scenes' 3D frames (x = where to
   crop the 9:16 window, 0..1), ending on a cliffhanger that sends viewers to the full story.
3. Safety: suspense, shadows, sound and what is NOT shown. No gore, blood, injury detail, self-harm, suicide, abuse,
   harm to children/animals; no real crimes, people, tragedies or named real places told as true. The shadow figure
   is a faceless silhouette. Light flicker ≤ 3 per second (flickering_bulb `rate` ≤ 3; no strobing).
4. History check, `src/scenes.py` 2D backup (engine.horror_scenes: dark backgrounds, `shadow_figure`, `moon`, `fog`,
   `torch_beam`, `flicker(t, rate)` + `dim`), tags.txt, preview (max 2) and `ISSUES: [...]` exactly as in Kids.
The review checks 1080p, length, audio peak ≤ -1 dB, flicker ≤ 3/s, the teaser's 1080x1920 format; then a Haiku
check (gore, real people/places, copying, 13+).

## Story: FIX (kids + horror)

The prompt lists the failures. Read `review/frames.png` at most twice, fix only those scenes in `src/` (narration,
`stage`, `sfx`, scenes.py, add-on), optionally preview once, then stop with `ISSUES: [...]`. Typical: `scene N
rendered in 2D` → unknown action/prop/spot in its stage; `length outside` → shorten/lengthen narration (rerun the
history check); `peak`/`flicker` → fewer/quieter sfx, lower flicker rate; `shot longer than 5 s` → add a camera cut
(`"camera": [..., {"shot": ..., "at": <s>}]`) in that scene; `no hook title` / `caption` / `template` / `series` →
add the script.json field (docs/style-guide.md); `variety:` → change only what it names (mystery_type, a set, the
hook's first word, the caption question); `pause of` / `establishing shot` / `mystery takes` → drop the hold, cut
the wide shot earlier, shorten scene 1; `banned (kids)` → reword or swap the set/prop/sfx; `not 1080x1920` / `safe zone` → shorten the hook title or bubble
(the engine places text; a long caption cue shrinks), rebuild; `the narration says 'X' but no X is shown` / `scene
vision: ... not visible` → put X on that scene's stage + `shows` (or change the words; a far/small thing: move it
nearer, `dx` ≤ 0.5, `place: "table"`/`"hand"`); `unscripted character` → name it or remove the prop; `picture
contradicts the narration` → change the prop's shape/picture/contents (never another shape for the lesson item);
`framing:` → move friends/things nearer the host (`dx` ≤ 0.5) or use a wider shot; `staging precheck failed: X only N%
visible (covered by Y)` (Blender measured it before rendering and could not fix it) → put X beside Y, not behind it
(another `dx`, or shorten the host's walk `to`); `the T is N m from the ... paw` → put T within ~0.3 m (`dx`), camera side (`dy` ≤ 0); `scene vision: ... the action
'X' is not visible` → put the thing the action is about first in props, beside the host (`dx` 0.4-0.5) so peek /
reach / point / open_lid aim at it, or pick a bigger action (open_lid, hold_up with a thing in the paw; jump only in a scene that does not `use` a thing: at least half the scenes must keep `uses`, count them after every change); never narrate what the stage cannot show (growing, melting...): say what is on screen; a dripping / raining cloud is `cloud_friend` with `"drips": true`, a cloud friend floating up is its `"move": "rise"`;
`give` / `bring` need the thing in the paw (`place: "hand"`) and the friend beside the host; `the narration says
'X' (...) but the stage does not show it` → add the action / move that shows it (API.md "Words the narration may use
only when the stage shows them") or change the words; `the narration counts` / `the card shows` → fix the scene's
`"count"` or the numbers in the narration; `the number N on the counting card is too small` → fewer things beside
the host or a closer shot; a friend's action in the
narration ("Dot waves", "Dot hugs the ball") needs that friend's `move` (or change the words); "follow X" / "lead" needs X moving (its `move`, e.g. trot_in / waddle) ahead of the host; `visible action` → a real action
with a thing; `ending:` → the last scene shows the payoff; `template phrase` / `narrator says` → reword; `title is` /
`tag` → fix title.txt-source title / tags.txt; `story logic: the X ... never pays off` → add the scene that uses /
explains it (or drop X); `hook: ...` → answer the hook in the last 3 scenes with the thing shown; `caption/description
... says 'X' but no X is shown` → describe what is on screen; `shot N (medium): host is only N% of the frame height`
→ friends / things nearer the host (`dx` 0.35-0.45) or a closer shot; `the host is cut by the ... frame edge` → a
wider shot or the thing on the other side; `STORY_ADVENTURE
needs ...` → add/split scenes or move scenes to another set; `kid-safe frame` → change that scene's stage.

## Tools

- One plain command at a time from the project folder: never cd, export, &&, ;, |, heredocs or shell variables.
- Use Read/Write/Edit for files. `python3` is already the right one.
- Videos are made only by make.py. Never drive Premiere, Blender or any MCP tool: Premiere is edited by the bridge,
  Blender by engine/blender_render.py. Never modify assets/blender/*.blend or re-run assets/blender/scripts/.
