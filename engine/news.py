"""News fetch for the news channels (Python only: no Claude, no tokens).

    python3 -m engine.news fetch [news-daily] [--focus N]   # fresh candidates now (-> stories_latest.json, no run used)
    python3 -m engine.news show  [news-daily] [--file stories_run2.json]
    python3 -m engine.news used  [news-daily]               # stories used today + yesterday

Reads the public RSS feeds listed in channels.yaml (titles, summaries, links, publish times only), keeps items of the
last `max_age_hours`, clusters them by headline similarity, and keeps a cluster as "trending" when 2+ different
outlets covered it. Drops graphic violence, celebrity gossip, live/developing blogs and unconfirmed rumours (channels.yaml `filters`).
Newest first; 8-10 candidates with a mix of India and global stories.

Many runs a day: every run re-fetches (~3 s) and writes news/<date>/<channel>/stories_runN.json. Stories used today
or yesterday (news/<date>/<channel>/used.json) are left out, unless a newer source brings a new number or a new event
(then the candidate is marked "update" with "new_info"). Run N focuses on rotation[(N-1) % len] categories
(channels.yaml); with fewer than `min_fresh` fresh stories the pool widens (36 h, then all categories), logged.
"""
import argparse, datetime, email.utils, html, json, math, os, re, sys, time, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.log import log  # noqa: E402

UA = "Mozilla/5.0 (compatible; news-rss-reader/1.0)"   # generic client name, nothing about the user
STOP = set("""a an the and or but of to in on at for from by with as is are was were be been being has have had it its
this that these those after before over under into about amid against than then up down out off new says said say
will would could should may might can not no yes how why what who when where which while more most less least just
also all any each other some such only own same so too very s t don now via per vs his her their our your my we they
he she you i me us them him live latest news update updates report reports today day week year""".split())

INDIA_WORDS = set("""india indian indians delhi mumbai bengaluru bangalore chennai kolkata hyderabad pune ahmedabad
jaipur lucknow kerala karnataka tamil nadu maharashtra gujarat punjab haryana bihar bengal odisha assam telangana andhra
rajasthan uttar pradesh madhya jharkhand chhattisgarh goa kashmir jammu ladakh manipur meghalaya mizoram nagaland
tripura sikkim arunachal himachal uttarakhand modi bjp congress lok sabha rajya parliament rbi sebi isro bcci rupee
sensex nifty aap tmc dmk""".split())

CATEGORIES = [  # first match wins
    ("sports", "cricket tournament league olympic olympics football fifa ipl odi t20 medal tennis hockey "
               "chess athlete athletes wicket wickets batter bowler cup"),
    ("science", "space isro nasa rocket launch satellite moon mars planet asteroid scientists study research telescope"),
    ("tech", "ai artificial intelligence chip chips nvidia apple google microsoft openai software app smartphone cyber "
             "internet startup semiconductor tech technology robot data"),
    ("business", "economy gdp inflation market markets stock stocks shares sensex nifty rupee dollar bank rbi trade "
                 "tariff tariffs company firm profit revenue ipo investment budget tax prices oil fuel jobs"),
    ("climate", "climate weather rain monsoon flood floods heatwave cyclone storm pollution emissions forest wildlife "
                "air quality aqi temperature snow"),
    ("health", "health hospital vaccine virus disease doctors medical medicine covid outbreak cancer"),
    ("politics", "election elections vote voting poll polls minister government parliament bill law court supreme "
                 "president prime party opposition senate congress assembly policy diplomatic summit talks treaty"),
    ("entertainment", "film films movie movies actor actress music singer album festival award awards oscar box office "
                      "bollywood hollywood series season episode streaming ott netflix prime trailer song celebrity book art"),
]

CATEGORY_KEYS = [c for c, _ in CATEGORIES] + ["world"]
DEFAULT_CATEGORIES, DEFAULT_INDIA = list(CATEGORIES), set(INDIA_WORDS)

CONFIRMED = re.compile(r"\b(confirm|confirms|confirmed|completes|completed|official|officially|announce|announces|"
                       r"announced|unveil|unveils|unveiled|seals|sealed|signs|signed)\b", re.I)


def configure(nc):
    """Per-channel keyword tables (channels.yaml news.categories / news.india_words), e.g. football's
    results/transfers/leagues/india/international. Defaults: the general news lists above."""
    global CATEGORIES, INDIA_WORDS
    CATEGORIES = [tuple(x) for x in nc["categories"]] if nc.get("categories") else list(DEFAULT_CATEGORIES)
    global INDIA_PHRASES
    extra = [str(x).lower() for x in nc.get("india_words", [])]
    INDIA_WORDS = set(DEFAULT_INDIA) | {x for x in extra if " " not in x and "-" not in x}
    INDIA_PHRASES = [x for x in extra if " " in x or "-" in x]     # "east bengal": matched as a phrase, not "east"


INDIA_PHRASES = []


def reported(story):
    """A transfer story no outlet calls done (no 'confirmed/signed/official...' in any title) is a REPORT."""
    if story.get("category") != "transfers":
        return False
    return not any(CONFIRMED.search(s["title"]) for s in story["sources"])


def load_cfg(channel):
    import yaml
    cfg = yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"]
    if channel not in cfg:
        sys.exit(f"unknown channel {channel}")
    return cfg[channel]


# ---------------------------------------------------------------- fetch + parse
def fetch(url, timeout=8):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, */*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    if raw[:2] == b"\x1f\x8b":                    # some feeds (The Independent) are served gzipped
        import gzip
        raw = gzip.decompress(raw)
    return raw


def strip_html(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return " ".join(html.unescape(s).split())


def parse_time(s):
    if not s:
        return None
    try:
        d = email.utils.parsedate_to_datetime(s.strip())
    except (TypeError, ValueError):
        try:
            d = datetime.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=datetime.timezone.utc)
    return d.astimezone(datetime.timezone.utc)


def _local(tag):
    return tag.rsplit("}", 1)[-1].lower()


def parse_feed(raw, feed):
    """RSS 2.0 / RDF / Atom -> [{title, summary, url, outlet, time, region_hint, feed}]."""
    items = []
    root = ET.fromstring(raw)
    for el in root.iter():
        if _local(el.tag) not in ("item", "entry"):
            continue
        f = {}
        for ch in el:
            name = _local(ch.tag)
            if name == "link" and ch.get("href"):
                f.setdefault("link", ch.get("href"))
            elif name == "source":
                f["source"] = (ch.text or "").strip()
            elif name in ("title", "link", "description", "summary", "pubdate", "date", "published", "updated"):
                f.setdefault(name, (ch.text or "").strip())
        title = strip_html(f.get("title", ""))
        if not title:
            continue
        outlet = feed["outlet"]
        if feed.get("aggregator"):   # Google News: "Headline - Outlet" and <source>Outlet</source>
            outlet = f.get("source") or (title.rsplit(" - ", 1)[1] if " - " in title else "Google News")
            if title.endswith(" - " + outlet):
                title = title[: -len(" - " + outlet)]
        summary = strip_html(f.get("description") or f.get("summary") or "")
        if feed.get("aggregator") or summary.lower().startswith(title.lower()[:40]):
            summary = "" if feed.get("aggregator") else summary   # Google's description only repeats the links
        t = parse_time(f.get("pubdate") or f.get("published") or f.get("date") or f.get("updated"))
        items.append(dict(title=title, summary=summary[:600], url=f.get("link", ""), outlet=outlet.strip(),
                          time=t.isoformat() if t else None, region_hint=feed.get("region", "global"),
                          cat_hint=feed.get("category"), feed=feed["name"]))
    return items


FEED_CACHE = os.path.join(ROOT, "news", "_feed_cache")
REFETCH_MIN, STALE_MAX = 10, 6 * 60     # minutes: reuse a feed this fresh; on errors use a copy up to this old


def fetch_all(feeds):
    """All feeds in parallel. A feed fetched < REFETCH_MIN minutes ago is reused (frequent triggers don't hammer the
    sites, e.g. Google News answers HTTP 429); a feed that fails falls back to its last copy (< STALE_MAX min old)."""
    os.makedirs(FEED_CACHE, exist_ok=True)

    def one(feed):
        cp = os.path.join(FEED_CACHE, re.sub(r"[^a-z0-9_-]", "_", feed["name"].lower()) + ".xml")
        age = (time.time() - os.path.getmtime(cp)) / 60 if os.path.exists(cp) else None
        try:
            if age is not None and age < REFETCH_MIN:
                raw = open(cp, "rb").read()
                if raw[:2] == b"\x1f\x8b":
                    import gzip
                    raw = gzip.decompress(raw)
            else:
                raw = fetch(feed["url"])
                tmp = cp + ".tmp"; open(tmp, "wb").write(raw); os.replace(tmp, cp)
            return feed, parse_feed(raw, feed), None
        except Exception as e:  # one dead feed never stops the run
            err = f"{type(e).__name__}: {e}"[:200]
            if age is not None and age < STALE_MAX:
                try:
                    return feed, parse_feed(open(cp, "rb").read(), feed), None
                except Exception:
                    pass
            return feed, [], err
    out, errors = [], {}
    with ThreadPoolExecutor(max_workers=24) as pool:
        for feed, items, err in pool.map(one, feeds):
            if err:
                errors[feed["name"]] = err
            out += items
    return out, errors


# ---------------------------------------------------------------- filter, cluster, rank
def words(s):
    return [w for w in re.findall(r"[a-z0-9]+", (s or "").lower().replace("'s", ""))]


def stem(w):
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def keyset(title):
    return {stem(w) for w in words(title) if w not in STOP and len(w) > 2}


def blocked(item, flt):
    """-> reason string if the item must be dropped (filters from channels.yaml), else None."""
    text = f" {item['title']} {item['summary']} ".lower()
    title = f" {item['title'].lower()} "
    hit = lambda w, t: re.search(r"(?<![a-z0-9])" + re.escape(w.lower().strip()) + (r"(?![a-z])" if w.endswith(" ") else ""), t)
    for kind, key, where in (("live/developing", "live_words", title), ("unconfirmed", "rumour_words", text),
                             ("violence", "violence_words", text), ("gossip", "gossip_words", title),
                             ("gossip", "gossip_text_words", text), ("skip", "skip_words", text)):
        for w in flt.get(key, []):
            if hit(w, where):
                return f"{kind}: {w.strip()}"
    return None


GOSSIP_SHARE = 0.3   # a story whose headlines are this gossipy is celebrity gossip, even if some headlines avoid the words


def drop_gossip(groups, gossip, dropped):
    """Clusters were made WITH the gossip-flagged items, so a gossip story can't survive just because two outlets' headlines
    avoid the keywords: a cluster with >= GOSSIP_SHARE gossip items is dropped whole; from the rest the gossip items go."""
    ids = {id(it) for it in gossip}
    out = []
    for g in groups:
        n = sum(id(it) in ids for it in g)
        if n and n / len(g) >= GOSSIP_SHARE:
            dropped["gossip story (whole cluster)"] = dropped.get("gossip story (whole cluster)", 0) + 1; continue
        g = [it for it in g if id(it) not in ids]
        if g:
            out.append(g)
    return out


def similar(a, b):
    """Overlap coefficient of two headline key sets; needs 3 shared key words (2 if they are most of the shorter)."""
    if not a or not b:
        return 0.0
    inter = len(a & b)
    score = inter / min(len(a), len(b))
    return score if inter >= 3 or (inter == 2 and score >= 0.67) else 0.0


def cluster(items, threshold):
    """Greedy clustering on headline key words. An item joins the cluster whose FIRST THREE members it matches best
    on average (no chaining through one loose member). -> list of clusters (lists of items)."""
    clusters = []   # [[keysets of the first members], [items]]
    for it in sorted(items, key=lambda x: x["time"] or "", reverse=True):
        k = keyset(it["title"])
        best, score = None, 0.0
        for c in clusters:
            s = sum(similar(k, o) for o in c[0]) / len(c[0])
            if s > score:
                best, score = c, s
        if best is not None and score >= threshold:
            best[1].append(it)
            if len(best[0]) < 3:
                best[0].append(k)
        else:
            clusters.append([[k], [it]])
    return merge_related([c[1] for c in clusters], items)


def merge_related(groups, items, threshold=0.4):
    """Second pass: merge clusters about the same event worded differently ("Buffett dies" / "Buffett tributes").
    Pooled headline key words weighted by rarity (idf over all of today's items): rare shared words (names, events)
    count, common ones (india, government) hardly do."""
    import math
    df = {}
    for it in items:
        for w in keyset(it["title"]):
            df[w] = df.get(w, 0) + 1
    n = max(1, len(items))
    idf = lambda w: math.log(n / df.get(w, 1))
    pool = [set().union(*(keyset(i["title"]) for i in g)) for g in groups]
    merged = True
    while merged:
        merged = False
        for a in range(len(groups)):
            for b in range(a + 1, len(groups)):
                shared = pool[a] & pool[b]
                rare = [w for w in shared if df.get(w, 1) <= max(3, n * 0.02)]
                if len(rare) < 2 and not (len(rare) == 1 and len(shared) >= 3):
                    continue
                score = sum(idf(w) for w in shared) / min(sum(idf(w) for w in pool[a]), sum(idf(w) for w in pool[b]))
                if score >= threshold:
                    groups[a] += groups.pop(b); pool[a] |= pool.pop(b); merged = True
                    break
            if merged:
                break
    return groups


def region_of(group):
    hits = 0
    for it in group:
        text = it["title"] + " " + it["summary"]
        w = set(words(text))
        if w & INDIA_WORDS or any(ph in text.lower() for ph in INDIA_PHRASES):
            hits += 1
    india_feeds = sum(it["region_hint"] == "india" for it in group)
    return "india" if hits >= max(1, len(group) / 2) or (hits and india_feeds == len(group)) else "global"


def category_of(group):
    """Category with the most keyword hits (headline words 3x, plus the feeds' own topic); "world" if none."""
    score = {}
    for it in group:
        for weight, text in ((3, it["title"]), (1, it["summary"])):
            ws = [stem(w) for w in words(text)]
            for cat, keys in CATEGORIES:
                ks = {stem(k) for k in keys.split()}
                score[cat] = score.get(cat, 0) + weight * sum(w in ks for w in ws)
        if it.get("cat_hint"):
            score[it["cat_hint"]] = score.get(it["cat_hint"], 0) + 4
    best = max(score.items(), key=lambda kv: kv[1], default=("world", 0))
    return best[0] if best[1] >= 3 else "world"


def story_numbers(text):
    from engine.news_check import numbers
    return sorted(set(numbers(text)))


def make_story(group, idx):
    outlets = {}
    for it in sorted(group, key=lambda x: x["time"] or ""):
        outlets.setdefault(it["outlet"], it)        # one source line per outlet (its earliest item)
    sources = [dict(outlet=o, url=it["url"], time=it["time"], title=it["title"], summary=it["summary"])
               for o, it in outlets.items()]
    # headline: the longest title among the 2 newest outlets
    newest = sorted(sources, key=lambda s: s["time"] or "", reverse=True)
    headline = max(newest[:2], key=lambda s: len(s["title"]))["title"]
    seen, parts = set(), []
    for s in newest:                                  # merged summary: distinct sentences, newest outlet first
        for sent in re.split(r"(?<=[.!?])\s+", s["summary"]):
            key = " ".join(words(sent))[:80]
            if len(sent) > 25 and key not in seen:
                seen.add(key); parts.append(sent)
    times = [s["time"] for s in sources if s["time"]]
    keys = sorted(set().union(*(keyset(it["title"]) for it in group)))
    return dict(id=f"n{idx}", headline=headline, summary=" ".join(parts)[:1200], category=category_of(group),
                region=region_of(group), outlets=len(sources), first_seen=min(times) if times else None,
                updated=max(times) if times else None, keys=keys, sources=sources)


def pick(stories, cfg, n=None):
    """n candidates (default channels.yaml candidates), with the region mix (india : global); updates last."""
    n = n or cfg.get("candidates", 10)
    mix = cfg.get("region_mix", {"india": 2, "global": 3})
    want_india = round(n * mix["india"] / (mix["india"] + mix["global"]))
    ranked = sorted(stories, key=lambda s: (not s.get("update"), s["outlets"] >= 3, s["updated"] or ""), reverse=True)
    india = [s for s in ranked if s["region"] == "india"]
    glob_ = [s for s in ranked if s["region"] == "global"]
    take = india[:want_india] + glob_[: n - want_india]
    if len(take) < n:   # not enough of one region: fill from the other
        rest = [s for s in ranked if s not in take]
        take += rest[: n - len(take)]
    return sorted(take, key=lambda s: (bool(s.get("update")), -(datetime.datetime.fromisoformat(s["updated"]).timestamp()
                                                                 if s.get("updated") else 0)))


# ---------------------------------------------------------------- the used-stories ledger (today + yesterday)
def day_dir(channel, date, sim=False):
    d = os.path.join(ROOT, "news", date, channel)
    return os.path.join(d, "sim") if sim else d


def _story_text(st):
    return " ".join([st.get("headline", ""), st.get("summary", "")] +
                    [f"{x.get('title', '')} {x.get('summary', '')}" for x in st.get("sources", [])])


def _entry(st, date, run, video_dir, sim=False):
    return dict(date=date, run=run, video_dir=video_dir, story_id=st["id"], headline=st["headline"],
                category=st.get("category"), region=st.get("region"), keys=st.get("keys") or sorted(keyset(st["headline"])),
                urls=[x["url"] for x in st.get("sources", []) if x.get("url")],
                numbers=story_numbers(_story_text(st)),
                used_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                **({"simulated": True} if sim else {}))


def bootstrap_used(channel, date):
    """used.json for a day that has none yet: rebuilt from that day's finished scripts in output/."""
    import glob
    out = []
    for sp in sorted(glob.glob(os.path.join(ROOT, "output", date, channel, "video*", "src", "script.json"))):
        vd = os.path.dirname(os.path.dirname(sp))
        try:
            script = json.load(open(sp))
        except ValueError:
            continue
        cand = [os.path.join(vd, "src", "stories.json"), script.get("stories_file") or "",
                os.path.join(ROOT, "news", date, channel, "stories.json")]
        sf = next((c if os.path.isabs(c) else os.path.join(ROOT, c) for c in cand
                   if c and os.path.exists(c if os.path.isabs(c) else os.path.join(ROOT, c))), None)
        if not sf:
            continue
        by_id = {s["id"]: s for s in json.load(open(sf))["stories"]}
        for s in script.get("stories", []):
            if s.get("id") in by_id:
                e = _entry(dict(by_id[s["id"]], keys=by_id[s["id"]].get("keys") or
                                sorted(set().union(*(keyset(x["title"]) for x in by_id[s["id"]]["sources"])))),
                           date, None, os.path.relpath(vd, ROOT))
                e["used_at"] = by_id[s["id"]].get("updated") or e["used_at"]
                out.append(e)
    return out


def load_used(channel, date, days=2, sim=False):
    """Every story used on `date` and the days before (days=2: today + yesterday). A simulation sees the real ledger
    plus its own (news/<date>/<channel>/sim/used.json)."""
    out = []
    d0 = datetime.date.fromisoformat(date)
    for k in range(days):
        day = (d0 - datetime.timedelta(days=k)).isoformat()
        p = os.path.join(day_dir(channel, day), "used.json")
        if os.path.exists(p):
            out += json.load(open(p))
        else:
            out += bootstrap_used(channel, day)
    if sim:
        p = os.path.join(day_dir(channel, date, True), "used.json")
        if os.path.exists(p):
            out += json.load(open(p))
    return out


def record_used(channel, date, stories, run, video_dir, sim=False):
    """Add the stories a run used to news/<date>/<channel>/used.json (sim: sim/used.json)."""
    d = day_dir(channel, date, sim); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "used.json")
    cur = json.load(open(p)) if os.path.exists(p) else ([] if sim else bootstrap_used(channel, date))
    cur = [e for e in cur if e.get("video_dir") != video_dir]      # a folder's entries are replaced, never doubled
    cur += [_entry(st, date, run, video_dir, sim) for st in stories]
    tmp = p + ".tmp"; json.dump(cur, open(tmp, "w"), indent=1, ensure_ascii=False); os.replace(tmp, p)
    return p


def classify(st, used, df=None, n_items=1):
    """-> ("fresh" | "update" | "repeat", info). Same story = a shared link, or 3+ shared headline key words that are
    45 %+ of the smaller key set. An update needs a source NEWER than the earlier use that brings a new number, or
    new key words reported by 2+ newer sources (a new event); anything else is a repeat."""
    keys, urls = set(st["keys"]), {x["url"] for x in st["sources"]}
    df = df or {}
    idf = lambda w: math.log(max(2, n_items) / df.get(w, 1))
    rare = lambda w: df.get(w, 1) <= max(3, n_items * 0.01)
    best, best_score = None, 0.0
    for u in used:
        uk = set(u["keys"])
        shared = keys & uk
        score = len(shared) / max(1, min(len(keys), len(uk)))
        wscore = (sum(idf(w) for w in shared) / max(1e-6, min(sum(idf(w) for w in keys), sum(idf(w) for w in uk)))
                  if shared else 0.0)
        if urls & set(u["urls"]):
            score = max(score, 1.0)
        elif not ((len(shared) >= 3 and (score >= 0.45 or wscore >= 0.35))
                  or sum(rare(w) for w in shared) >= 2):      # e.g. the same person's full name
            continue
        score = max(score, wscore)
        if score > best_score:
            best, best_score = u, score
    if not best:
        return "fresh", None
    newer = [x for x in st["sources"] if x.get("time") and x["time"] > best["used_at"]]
    info = dict(previous=best["headline"], previous_date=best["date"], previous_video=best.get("video_dir"))
    if not newer:
        return "repeat", info
    old_nums, old_keys = set(best["numbers"]), set(best["keys"])
    new_nums = [n for n in story_numbers(" ".join(f"{x['title']} {x['summary']}" for x in newer))
                if n not in old_nums and not (len(n) == 4 and n.startswith("20"))]
    counts = {}
    for x in newer:
        for w in keyset(x["title"]) - old_keys:
            counts[w] = counts.get(w, 0) + 1
    new_words = sorted(w for w, c in counts.items() if c >= 2)
    if new_nums or len(new_words) >= 2:
        info.update(new_info=new_nums[:5] + new_words[:6], new_headlines=[x["title"] for x in newer][:3])
        return "update", info
    return "repeat", info


# ---------------------------------------------------------------- one run's candidates
def next_run_number(channel, date, sim=False):
    import glob
    ns = [int(m.group(1)) for f in glob.glob(os.path.join(day_dir(channel, date, sim), "stories_run*.json"))
          if (m := re.search(r"stories_run(\d+)\.json$", f))]
    return max(ns, default=0) + 1


def candidates_for_run(channel, date, run=None, sim=False, focus_index=None, write_as=None):
    """Fresh fetch -> candidates for run `run` (default: the next run number of the day).
    -> (data, path). data: stories (with "update"/"new_info" where relevant), focus, widened, counts."""
    cfg = load_cfg(channel)
    nc = cfg["news"]
    configure(nc)
    t0 = time.time()
    run = run or next_run_number(channel, date, sim)
    rot = cfg.get("rotation") or [{"name": "top news", "categories": ["all"]}]
    focus = rot[((focus_index or run) - 1) % len(rot)]
    cats = set(focus["categories"])
    items, errors = fetch_all(nc["feeds"])
    now = datetime.datetime.now(datetime.timezone.utc)
    used = load_used(channel, date, nc.get("used_days", 2), sim)
    min_fresh = nc.get("min_fresh", 4)
    stages = [(nc.get("max_age_hours", 24), cats, None),
              (nc.get("widen_hours", 36), cats, f"widened to {nc.get('widen_hours', 36)} h"),
              (nc.get("widen_hours", 36), {"all"}, "widened to all categories")]
    dropped, widened, result = {}, [], None
    for hours, cs, note in stages:
        if note and "all" in cats and cs == {"all"}:
            continue                       # focus was already "all"
        if note:
            widened.append(note)
            log("news", "widen", channel=channel, date=date, run=run, focus=focus["name"], to=note,
                fresh_before=len(result["fresh"]) if result else 0)
        max_age = datetime.timedelta(hours=hours)
        recent, dropped, gossip = [], {}, []
        for it in items:
            if not it["time"] or now - datetime.datetime.fromisoformat(it["time"]) > max_age:
                continue
            why = blocked(it, nc.get("filters", {}))
            if why and why.startswith("gossip"):
                dropped[why] = dropped.get(why, 0) + 1; gossip.append(it); continue   # kept for the cluster test below
            if why:
                dropped[why] = dropped.get(why, 0) + 1; continue
            recent.append(it)
        groups = drop_gossip(cluster(recent + gossip, nc.get("cluster_threshold", 0.5)), gossip, dropped)
        trending = [g for g in groups if len({i["outlet"] for i in g}) >= nc.get("min_outlets", 2)]
        stories = [make_story(g, k + 1) for k, g in enumerate(trending)]
        in_focus = [s for s in stories if "all" in cs or s["category"] in cs]
        fresh, updates, repeats = [], [], []
        df = {}
        for it in recent:
            for w in keyset(it["title"]):
                df[w] = df.get(w, 0) + 1
        for s in in_focus:
            kind, info = classify(s, used, df, len(recent))
            if kind == "fresh":
                fresh.append(s)
            elif kind == "update":
                updates.append(dict(s, update=True, **info))
            else:
                repeats.append(dict(id=s["id"], headline=s["headline"], previous=info["previous"],
                                    previous_date=info["previous_date"]))
        result = dict(hours=hours, cats=sorted(cs), items_recent=len(recent), clusters=len(groups),
                      trending=len(trending), in_focus=len(in_focus), fresh=fresh, updates=updates, repeats=repeats)
        if len(fresh) + len(updates) >= min_fresh:
            break
    chosen = pick(result["fresh"] + result["updates"], nc)
    for k, s in enumerate(chosen, 1):
        s["id"] = f"n{k}"
        if nc.get("reported_label") and reported(s):
            s["reported"] = True          # say "reportedly" / "according to reports": never a done deal
    if len(chosen) < min_fresh:
        log("news", "too-few-fresh", channel=channel, date=date, run=run, fresh=len(chosen), min_fresh=min_fresh)
    data = dict(date=date, channel=channel, run=run, simulated=sim, focus=focus["name"], focus_categories=sorted(cats),
                widened=widened, window_hours=result["hours"], categories_used=result["cats"],
                fetched_at=now.isoformat(timespec="seconds"), feeds=len(nc["feeds"]),
                feeds_ok=len(nc["feeds"]) - len(errors), feed_errors=errors, items=len(items),
                fresh=result["items_recent"], dropped=dropped, clusters=result["clusters"], trending=result["trending"],
                in_focus=result["in_focus"], fresh_stories=len(result["fresh"]), updates=len(result["updates"]),
                skipped_repeats=len(result["repeats"]), repeats=result["repeats"], used_ledger=len(used), stories=chosen)
    d = day_dir(channel, date, sim); os.makedirs(d, exist_ok=True)
    path = os.path.join(d, write_as or f"stories_run{run}.json")
    json.dump(data, open(path, "w"), indent=1, ensure_ascii=False)
    log("news", "fetch", channel=channel, date=date, run=run, simulated=sim, focus=focus["name"], widened=widened,
        items=len(items), trending=result["trending"], in_focus=result["in_focus"], fresh=len(result["fresh"]),
        updates=len(result["updates"]), skipped_repeats=len(result["repeats"]), candidates=len(chosen),
        feed_errors=list(errors), seconds=round(time.time() - t0, 1))
    return data, path


def build_stories(channel, date, force=False):
    """Old single-file API (one cached stories.json per day): kept for scripts that still call it."""
    path = os.path.join(day_dir(channel, date), "stories.json")
    if os.path.exists(path) and not force:
        return json.load(open(path)), path, True
    data, _ = candidates_for_run(channel, date, run=1, write_as="stories.json")
    return data, path, False


def show(data):
    print(f"{data['date']} {data['channel']} run {data.get('run', '?')}{' (simulated)' if data.get('simulated') else ''}: "
          f"focus '{data.get('focus', 'all')}', {len(data['stories'])} candidates "
          f"(items {data['items']}, recent {data['fresh']}, trending {data['trending']}, in focus {data.get('in_focus')}, "
          f"fresh {data.get('fresh_stories')}, updates {data.get('updates')}, repeats skipped {data.get('skipped_repeats')}"
          f"{', ' + '; '.join(data['widened']) if data.get('widened') else ''})")
    if data.get("feed_errors"):
        print("feed errors:", data["feed_errors"])
    for s in data["stories"]:
        tag = (" UPDATE" if s.get("update") else "") + (" REPORTED" if s.get("reported") else "")
        print(f"  {s['id']:>3}  {s['region']:<6} {s['category']:<13} {s['outlets']:>2} outlets{tag}  {s['headline'][:90]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["fetch", "show", "used"])
    ap.add_argument("channel", nargs="?", default="news-daily")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--focus", type=int, help="rotation entry (1-based) for fetch; default: the next run's")
    ap.add_argument("--file", default="stories_latest.json")
    a = ap.parse_args()
    if a.cmd == "show":
        show(json.load(open(os.path.join(day_dir(a.channel, a.date), a.file))))
    elif a.cmd == "used":
        for u in load_used(a.channel, a.date):
            print(f"{u['date']} run {u.get('run')}  {u.get('category', ''):<13} {u['headline'][:90]}")
    else:
        data, path = candidates_for_run(a.channel, a.date, run=next_run_number(a.channel, a.date),
                                        focus_index=a.focus, write_as="stories_latest.json")
        print(f"wrote {os.path.relpath(path, ROOT)} (not counted as a run)")
        show(data)


if __name__ == "__main__":
    main()
