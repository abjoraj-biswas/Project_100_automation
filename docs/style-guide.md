# Project 100 style guide (content reference for every channel)

Every scripted video (news-daily, football, kids-cartoon, kids-education, horror) is written from this page.
CREATE reads it first, picks **exactly one** format template below that fits the channel, and records it in
script.json (`"template"`, `"series"`, `"hook_title"`, `"caption"`). The review checks these rules
(`engine/style_check.py`) and writes the result to status.json (`format`, `series`, `scene_count`, `style`).

---

## 1. Universal rules (all channels)

1. **Hook title on screen in the top third within the first second.** `"hook_title"` (≤ 7 words, big bold text) is
   drawn by the engine from frame 0 in the top third of the picture and stays ~2.5 s. It is one of:
   - a **question** ("Where did the red ball go?", "Who ate the last cookie... and why?"),
   - an **A-vs-B split** ("Same rainy day, two choices"),
   - a **one-line story opener** ("There was once a very small boat...").
2. **One concrete number or situation per video**, never abstract motivation. "Bibi's red ball is gone" or
   "5 stepping stones to the treasure", not "believe in yourself".
3. **Simple visuals**: simple 3D (Blender sets + hosts) or simple 2D/stickman style, **one accent colour**
   (`caption_accent`), big bold text, speech bubbles (`"bubble"` on a scene, ≤ 5 words).
4. **End on a reveal or a question** that invites an answer ("Which one are you?", "Where would YOU look?").
5. **Caption** (`"caption"` in script.json, first line of the upload description) = a one-line restatement of the
   video + exactly one emoji + a question to the viewer:
   `Bibi's red ball rolled away, and a tiny friend helped find it 🔴 Where would YOU look first?`
   Made-for-kids channels (kids-cartoon, kids-education): YouTube turns comments off, so the question is asked to
   the child ("Where would YOU look?") and never says "comment", "subscribe", "like", "vote" or "tell us below".
6. **Every video belongs to a named recurring series** (`"series"`), the same name every time (see section 3).
7. **Shorts are vertical.** Every Short (any video of 60 s or less, and every STORY_ADVENTURE video) is 9:16,
   **1080x1920**, in 3D and in the 2D backup; long-form videos stay 16:9 1920x1080. News/football Shorts and the
   horror teaser are vertical too. In a vertical Short:
   - the host is centred and bigger: prefer **close-ups and medium shots**; a `wide` shot becomes a vertical slice
     of the set turned onto the host (keep friends and props within ~0.6 m of the host so they stay in frame);
   - **text safe zone**: x 60-930 px, y 150-1526 px. Nothing important in the **bottom 20 %** (YouTube's title and
     caption) or the **right-hand ~15 %** (like/comment/share buttons). The hook title sits in the upper third
     (y 150-640), captions at ~68-75 % height, speech bubbles at the top of the safe zone; the engine places them,
     and the review fails a Short that is not 1080x1920 or that has any text box outside the safe zone.
8. **Music**: licence-safe original music only (the engine's procedural beds: `pluck`, `bouncy`, `adventure`,
   `lullaby`, `nature`, `horror`). Never a copyrighted song, melody or lyric, not even hummed or quoted.

---

## 2. Format templates

Each template: the scene-by-scene structure, then a short example. `template` in script.json takes the name in
CAPITALS.

### (a) SPLIT_SCREEN
Top = choice A, bottom = choice B, the same setting, labels + numbers, a verdict at the end.
1. Hook title: "Same X, two choices" (both halves visible from frame 0).
2. 3-5 beats: A and B do the same step side by side; each half has a label and a number (time, count, score).
3. Verdict beat: which choice worked and why, in one sentence with the number.
4. Closing question ("Which one are you?").

*Example (kids-cartoon, good habit vs bad habit):* "Same toys, two choices": top, Bibi tidies 5 blocks in 1 minute
and can play the next game; bottom, the blocks stay out and the game can't start. Verdict: "Tidy first, play more!"

### (b) QUESTION_HOOK
A question title, a short story, the answer revealed in the **last 3 seconds**.
1. Hook title = the question. 2. 4-10 story scenes that give fair clues. 3. Last 3 s: the answer, big.
4. Caption repeats the question.

*Example (football):* "Why do keepers wear different colours?" → 4 clues → "So the referee can tell them apart!"

### (c) PARABLE
"There was once..." opener, 3 beats, a one-line lesson.
1. "There was once..." 2. Beat 1: the want. 3. Beat 2: the mistake or test. 4. Beat 3: the turn.
5. One-line lesson + question.

*Example:* "There was once a squirrel who hid every nut..." → forgot where → shared with a friend who remembered →
"Sharing is remembering together. Who do you share with?"

### (d) FAMILY_POV
Recurring family characters, a relatable situation, a punchline.
1. Hook: the situation in one line ("When it's bath time but the duck says no"). 2. 3-6 scenes of the family's
point of view. 3. Punchline. 4. Question ("Who does this at your house?").

*Example (kids-cartoon):* Bibi's bath time from the rubber duck's point of view; punchline: the duck wanted bubbles too.
Note: the 3D engine has no family models yet; family members stay off-screen (a voice, a hand-drawn card) or are
played by the recurring friends.

### (e) ONE_FACT
One question, one answer, **under 30 s**.
1. Hook title = the question. 2. One scene of build-up. 3. The answer with its one number. 4. Question to the viewer.

*Example (kids-education):* "How many legs does a spider have?" → "Eight! 8 legs." → "Can you count 8 on your fingers?"

### (f) STORY_ADVENTURE (main format for kids-cartoon and kids-education)
Built like the horror/mystery videos, but fully kid-safe.

**A STORY_ADVENTURE video is a vertical Short (1080x1920): 45-60 seconds (hard maximum 60 s), 12-20 scenes (~14 is the sweet spot,
3.5-4 s each).**

| part | scenes | what happens |
|---|---|---|
| Mystery / goal | 1 | In the first 2 seconds (scene 1 ≤ 5 words, no "Oh!" first): "Bibi's red ball is GONE!" Hook title = the question. |
| Search, round 1 | 3-5 | Location 1. Look, ask, first clue. |
| Surprise #1 | 1 | Something unexpected: a clue, a surprise friend, a wrong guess. |
| Search, round 2 | 3-5 | Location 2. Follow the clue; curiosity rises. |
| Surprise #2 | 1 | Another surprise (a wrong guess is funny, never sad). |
| Search, round 3 | 2-4 | Location 3. The last clue clicks. |
| Reveal | 1-2 | Happy, satisfying reveal of the payoff: the ball was with the puppy, who wanted to play. |
| Lesson + question | 1 | One-line lesson + a question to the viewer: "Where would YOU look?", spoken over the payoff picture: the Short ends on it, held ~1 s, no fade-out (it loops). |

Rules:
- **45-60 s** (measured on the finished file; the review fails anything outside, never more than 60 s).
- **Tight pacing**: the mystery is said within the first 2 seconds; **no pause longer than 1 second** anywhere (the
  engine uses ~0.45 s between scenes and caps holds, so there is no quiz countdown in this format); establishing
  (wide/full) shots last **≤ 3 s**, then cut closer. Narration 4-7 words per scene.
- **12-20 scenes**, a **new shot every 2-4 seconds** (never > 5 s; a scene longer than 4 s gets a camera cut
  inside it: `"camera": [{"shot": "wide"}, {"shot": "close", "at": 2.2}]`).
- **At least 3 different locations** (3D sets: garden, kitchen, park, bedroom, bathroom, classroom (school), pond,
  beach, farm, rainy_street, bakery, library).
- **Camera changes**: close-up, medium, full, wide, quick zoom (`"move": "quick_zoom"`), plus push-ins.
- **2-3 surprise beats** where something unexpected appears. The parts in the table are for planning only: the
  narrator never says a format label ("What happens next?", "Search round 2", "The reveal", "Lesson time").

**Show, don't tell (kids stories; the script is checked before the build, the finished frames after it):**
- Every character, object, shape and action a scene's narration names is visibly on screen in that scene (stage +
  `"shows"` list; engine/API.md). Only things from the asset catalogue; a read note is shown, a found key is held up,
  an opened box shows what is inside. No character on screen that the script does not name.
- kids-education: the lesson item is shown correctly every time it is named, each time a different real thing (a
  square window, square tiles, a square tray); no other shape, letter, number or colour stands in for it.
- Every scene has a visible action (walk, reach, open, point, jump, find...); in at least half of them the host
  handles a thing.
- One third-person narrator (characters speak only in "quotes" or a bubble).
- **Natural narration**: say a character's name at most about once every 3 lines and use he / she / they in between
  (the picture already shows who it is: "Grandpa Owl smiles. He points at the box."), and never start more than 2
  lines in a row the same way ("Hoot... Hoot... Hoot..." or "Look!... Look!... Look!...").
- **Letters and sounds** (kids-education letter lessons): every example word truly starts with the lesson letter AND
  its sound: hard C as /k/ is cat, cake, cookie, carrot, cup; never a soft-C word (circle, city, cereal) or a word
  that only contains the letter. The sound is said the same way every time ("C says kuh"), and the letter itself is
  on screen, whole and the right way round (abc_item letter), in every scene that names it.
- **Only what the engine can stage**: engine/API.md "What the engine can stage" lists the actions, the things that
  can lie on the floor or a table, the things that are only ever held (a carrot or a toothbrush is always in the paw:
  never a trail of carrots on the floor), the things that open, the floating cards and the characters' moves. A scene
  that asks for anything else goes back to REWRITE before any render, and so does a scene the staging precheck
  (Blender, before the render) cannot fix.
- **Readable actions**: reach, point, pick_up, open_lid, read, give and bring hold their key pose >= 0.5 s (measured
  in the staging precheck): start the action early in the scene and do not schedule the next action within 0.5 s of it.
- **Kid actions are shown, not just said**: knock (host action knock beside a `kid_door`: three taps with a soft
  knock sound, the door shakes; `open_at` opens it for a visitor), giggle / laugh (body bounce, happy face, giggle
  sound), smile (a closed mouth turns into a big grin; a grown-up's move `smile`), wave, nod, clap, hug (steps into
  the friend beside the host), give / bring (the thing in the host's paw, a story_item `place: hand`, visibly moves
  over to the friend beside the host; bring walks it over first). Every action, feeling and event a line names must
  be one the stage shows (engine/API.md "Words the narration may use only when the stage shows them"): no sad,
  worried or crying faces, no swimming, climbing, sneezing or falling. Logic: a thing that is "brought" is in the
  paw and arrives with bring / carry, never already standing there; a friend that "arrives" enters in that scene.
  The script check sends any such line back to REWRITE before anything renders.
- **Counting is built by code** (kids-education number lessons): a counting scene writes only
  `"count": {"n": 7, "thing": "duck"}` (n 1-20; things: apple, ball, balloon, block, cookie, duck, fish, flower,
  heart, star). The engine places the card: the big number and exactly n things in even rows, on a white card beside
  the host, sized so the number (two digits too) reads on a phone (checked in the staging precheck). The spoken
  numbers and things match it exactly ("seven ducks"; counting aloud ends on 7), checked before anything renders;
  never place a count_card by hand and never say a number of things the stage does not show.
- **Story logic**: every important thing pays off: a key opens something on screen, a note / map / clue is read or
  explained, a gift is opened or given; the hook question is answered on screen in the last 3 scenes; the caption
  and description promise only what is shown.
- **Size (9:16)**: in a medium shot the host fills about 45-60 % of the frame height (little empty floor); in a wide
  shot every named character is at least ~20 % of the frame height; friends and things stand 0.35-0.45 m from the host.
- **Read and walk**: a read note / book is held up at chest height facing the camera, its picture big; a walk visibly
  travels across the set (the camera follows, or the host crosses the frame), and a walking shot lasts <= 3 s.
- **Framing (9:16)**: main characters fully inside the frame (no cut by the side edges except a deliberate close-up),
  heads never cropped at the top, every shot shows the subject of its narration, no eyes-only close-ups; captions and
  bubbles never cover a face.
- **Captions**: 2-6 word phrases broken at natural phrase boundaries, never one word alone and never after a small
  word ("the", "a", "is", "named"); one caption size all through the video.
- **No transitions in the first 3 s**: straight cuts while the hook title is on screen.
- **Sound**: every video (all channels) is normalised to -14 LUFS integrated, true peak ≤ -1 dBTP.
- **Metadata**: title ≤ 50 characters; tags about this story only, never a copy of the title, no unrelated genre tags
  ("bedtime story", "lullaby", "song").
- Rising curiosity, then a warm reveal, a one-line lesson and a question to the viewer.
- Sound: the `adventure` music bed (curious, playful, exciting) and playful SFX (`pop`, `boing`, `whoosh`, `chime`,
  `sparkle`, `tiptoe`, `giggle`, `knock_soft`). Never creepy: no drones, thunder, heartbeats or whispers.

**Variety rules (no repetitive videos; `output/history/<channel>.json` remembers every video's locations, mystery
type, hook title and caption ending; checked when the script is written AND by the review):**
- **Locations**: never the same set of locations as any of the last 3 videos, and at least one location the
  previous 2 videos did not use; rotate through the least recently used sets.
- **Mystery type** (`"mystery_type"` in script.json), different from each of the last 2 videos: `lost_item`,
  `mystery_visitor`, `secret_surprise`, `race_against_time`, `puzzle_to_unlock`, `helping_a_friend`.
- **Hook title pattern**: its opening word ("Where ...?", "Whose ...?", "Who ...?", "Can ...?", "What ...?") is
  not used by any of the last 5 videos.
- **Caption ending**: the closing question, and its first three words ("Where would you ..."), are not used by any
  of the last 5 videos.

- **Ending type** (`"ending_type"`): found_item, solved_puzzle, helping_a_friend, game, song_moment, picnic,
  surprise_visitor; cake_birthday at most once in 10 videos. Given by the topic plan (content/topic_plan.json).
- **Similarity**: topic, host, mystery type, locations, characters, ending and hook pattern are scored against the last
  10 videos of the channel (0-100); over 54 the script goes back to REWRITE and is never rendered as it is.

**Descriptions match the scenes:** the title, hook title, caption, description and each scene's "visual" line promise only
what the scenes show (who, where, with what, how many). Checked from the script, before any render.

**Kid-safe suspense rules (STORY_ADVENTURE, ages 3-7):**
- Away from home (beach, park, farm, street, bakery, library) a grown-up is along, said and shown (the `grownup`
  prop: Mama Bunny with Bibi, Grandpa Owl with Hoot); never wandering
  off alone or alone near water; a found item is put back in its own place, shown there.
- Tension comes only from **curiosity, surprise and small problems**: a lost toy, a missing cookie, a locked box,
  a race against the rain.
- Never fear: no monsters chasing, no darkness as a threat, no injuries, no character in danger, no crying for
  more than one scene, no mean or scary faces.
- Every problem is solved by **kindness, cleverness, sharing or asking a grown-up**.
- The ending is always warm and resolved.

*Example (kids-cartoon, "Bibi's Little Mysteries"):* Hook "Where did the red ball go?" → garden: the ball is gone,
a pawprint (clue) → kitchen: a wrong guess, it's a red apple! → park: Biscuit the puppy pops out from the slide with
the ball (surprise friend) → they play together → "When we look carefully and ask nicely, lost things come home.
Where would YOU look?"

---

## 3. Channel mapping

| channel | default template | also allowed | series |
|---|---|---|---|
| kids-cartoon | STORY_ADVENTURE | FAMILY_POV, SPLIT_SCREEN (good habit vs bad habit, kid-safe) | **Bibi's Little Mysteries** |
| kids-education | STORY_ADVENTURE (the lesson IS the adventure) | ONE_FACT (very short lessons) | **Hoot's Clue Quest** (daily slot 16:00) |
| football | SPLIT_SCREEN (tactics/stats), QUESTION_HOOK | ONE_FACT | **Football Quiz Daily** |
| horror | QUESTION_HOOK (mystery / riddle) | — | **Midnight Tales** |
| news-daily | ONE_FACT (one headline number per story / Short) | — | **The Daily News Quiz** |

- **kids-cartoon**: STORY_ADVENTURE by default with Bibi and her recurring friends (Dot the duckling, Biscuit the
  puppy, Hazel the hedgehog, Button the toy robot) as "Bibi's Little Mysteries". FAMILY_POV and kid-safe
  SPLIT_SCREEN (good habit vs bad habit) for occasional variety. Bibi always looks the same: her 3D model is never
  restyled.
- **kids-education**: STORY_ADVENTURE where the lesson IS the adventure: the letter, number, colour, shape or fact is
  the clue that solves the mystery ("Follow the number 5 to find the treasure!"). The lesson item is **shown and
  spoken clearly at least 3 times**. Series "Hoot's Clue Quest", a fixed daily slot. ONE_FACT allowed for very short
  lessons. Friends: Buzzy the bee, Olive the owlet, Ribby the frog, Momo the turtle.
- **football**: SPLIT_SCREEN tactics/stats + QUESTION_HOOK. Original animated players and pitch graphics only: no
  real logos, crests, kits, likenesses or footage.
- **horror**: QUESTION_HOOK mystery/riddle ("4 suspects, 1 clue: who did it?"), many scenes, non-graphic; the full
  answer may be held for a follow-up video (the teaser Short and the closing theory question point to it). Never
  mixed into the kids channels (no shared sets, props, music or SFX).
- **news-daily**: ONE_FACT with one headline number per story, neutral tone; every fact is checked against a named
  source that is logged in the video folder (stories.json + the sources in the review).

---

## 4. Banned (every channel)

- Copyrighted music, melodies or lyrics.
- Abstract motivational quotes with no story ("Believe in yourself!" over stock pictures).
- AI stock-photo slideshows.
- Real people's likenesses, photos, logos, crests or footage.
- **Any horror, fear or creepy element in a kids channel**: horror sets (haunted_hallway, basement, ...), the shadow
  figure, torch beams, flickering bulbs, monsters, ghosts, chases, darkness as a threat, scary faces, the horror
  music bed or horror SFX.

---

## 5. What the review checks (status.json)

A video **fails** when:
- there is no hook title drawn in the top third within the first second;
- no format template is recorded (or it is not allowed for the channel);
- the caption has no question for the viewer (or no emoji);
- it breaks a banned rule above;
- its length could not be measured (a video never passes without a measured length);
- a Short (≤ 60 s, or STORY_ADVENTURE) is not 1080x1920 vertical, or any on-screen text box (hook title, caption,
  speech bubble, countdown) leaves the 9:16 safe zone (x 60-930, y 150-1526) or the hook leaves the upper third;
- kids channels using STORY_ADVENTURE: a length outside 45-60 s, fewer than 12 (or more than 20) scenes, fewer than
  3 locations, any shot longer than 5 seconds, a wide/full shot longer than 3 s, a pause over 1 s in the voice, the
  mystery not said within ~2 s, a broken variety rule, or any frame that breaks the kid-safe suspense rules (frame
  brightness, flicker and an independent look at every scene's frame);
- kids STORY_ADVENTURE also: a thing, character or action the narration names is not on the stage (script check) or
  not visible in that scene's frames (per-scene vision check, `review/scene_vision.json`), an unscripted character,
  a picture that contradicts the words (star vs square), a subject cut by the frame edge or a head cropped
  (`.work/framing.json`, measured in Blender), a caption/bubble over a face, a caption chunk of 1 or > 6 words, a
  scene without a visible action (or fewer than half with a thing used), a template phrase or first-person narrator,
  an ending that fades instead of holding the payoff, a title over 50 characters, a tag copying the title or off-topic,
  a name said in more than 1 of 3 lines or 3 lines in a row with the same opener, a letter-lesson example word that
  does not start with the lesson letter and sound, a scene the engine cannot stage (capability list or staging
  precheck), an action pose held < 0.5 s;
- any channel: loudness not -14 ± 1 LUFS integrated or true peak above -1 dBTP.

status.json then records `length_s`, `resolution`, `format`, `series`, `scene_count`, `mystery_type` (and `locations`, `shots`,
`hook_title`, `caption`, `style_checks`).
