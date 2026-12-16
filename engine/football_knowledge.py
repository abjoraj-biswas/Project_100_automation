"""Football KNOWLEDGE videos: evergreen topics with facts from English Wikipedia (Python only, no Claude).

    python3 -m engine.football_knowledge pick            # the next topic (category rotation, never a used topic)
    python3 -m engine.football_knowledge fetch [--topic KEY]   # fetch + cache its Wikipedia text, print a summary
    python3 -m engine.football_knowledge used            # the topic ledger (history/football_knowledge.jsonl)

Topics live in channels.yaml (football.knowledge.topics: key -> [category, title, [Wikipedia pages]]). The plain text
of each page comes from the MediaWiki API at run time (action=query&prop=extracts&explaintext) and is cached in
news/<date>/football/wiki/<page>.json. candidates_for_knowledge() turns it into a stories.json with ONE story (id k1)
whose sources are the Wikipedia pages: the same literal fact check as the news (every number/name must be in that
text) then applies. description.txt lists the pages with the CC BY-SA attribution line (engine/news_build.py).

The ledger history/football_knowledge.jsonl is permanent: a topic is never made twice; categories are rotated
(the next category after the last one used that still has unused topics).
"""
import argparse, datetime, json, os, re, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.log import log  # noqa: E402

API = "https://en.wikipedia.org/w/api.php"
UA = "football-quiz-knowledge/1.0 (automated encyclopedia text fetch; low volume)"   # generic, nothing about the user
LEDGER = os.path.join(ROOT, "history", "football_knowledge.jsonl")
CHANNEL = "football"


def cfg():
    import yaml
    return yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"][CHANNEL]


def topics(c=None):
    """-> {key: dict(key, category, title, pages)} in channels.yaml order."""
    c = c or cfg()
    return {k: dict(key=k, category=v[0], title=v[1], pages=list(v[2])) for k, v in c["knowledge"]["topics"].items()}


# ---------------------------------------------------------------- ledger
def used(path=LEDGER):
    out = []
    if os.path.exists(path):
        for line in open(path):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def record(topic, video_dir, date, title=None, path=LEDGER):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(dict(key=topic["key"], category=topic["category"], topic=topic["title"], pages=topic["pages"],
                                date=date, video_dir=video_dir, title=title), ensure_ascii=False) + "\n")
    log("history", "knowledge-record", topic=topic["key"], video=video_dir)


def pick(c=None, exclude=()):
    """Next topic: rotate categories (after the last one used), never a topic in the ledger (or in exclude)."""
    c = c or cfg()
    tp = topics(c)
    done = {u["key"] for u in used()} | set(exclude)
    cats = c["knowledge"]["categories"]
    last = next((u["category"] for u in reversed(used()) if u.get("category") in cats), None)
    start = (cats.index(last) + 1) % len(cats) if last else 0
    for i in range(len(cats)):
        cat = cats[(start + i) % len(cats)]
        free = [t for t in tp.values() if t["category"] == cat and t["key"] not in done]
        if free:
            return free[0]
    return None


# ---------------------------------------------------------------- Wikipedia
def wiki_dir(date):
    return os.path.join(ROOT, "news", date, CHANNEL, "wiki")


def fetch_page(page, date, max_chars=9000):
    """Plain text of one English Wikipedia page (lead + first sections, max_chars), cached per day.
    -> dict(page, title, url, text, chars, fetched_at)"""
    d = wiki_dir(date); os.makedirs(d, exist_ok=True)
    cp = os.path.join(d, re.sub(r"[^A-Za-z0-9_.-]+", "_", page) + ".json")
    if os.path.exists(cp):
        return json.load(open(cp))
    q = urllib.parse.urlencode(dict(action="query", prop="extracts|info", explaintext=1, exsectionformat="plain",
                                    inprop="url", redirects=1, titles=page, format="json", formatversion=2))
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.load(r)
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))
    pg = data["query"]["pages"][0]
    if pg.get("missing"):
        raise RuntimeError(f"Wikipedia page not found: {page}")
    text = pg.get("extract", "")
    # drop reference-ish tail sections; keep the article body up to max_chars (cut at a sentence end)
    text = re.split(r"\n(?:See also|References|Notes|Citations|Bibliography|Further reading|External links)\n", text)[0]
    text = re.sub(r"\n{2,}", "\n", text).strip()
    if len(text) > max_chars:
        cut = text[:max_chars]
        text = cut[: max(cut.rfind(". "), cut.rfind(".\n")) + 1] or cut
    out = dict(page=page, title=pg.get("title", page), url=pg.get("fullurl") or
               f"https://en.wikipedia.org/wiki/{urllib.parse.quote(page.replace(' ', '_'))}", text=text, chars=len(text),
               fetched_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
               license="CC BY-SA 4.0")
    json.dump(out, open(cp, "w"), indent=1, ensure_ascii=False)
    log("news", "wiki-fetch", page=page, chars=len(text))
    return out


def candidates_for_knowledge(date, topic=None, run=None, sim=False):
    """stories.json for one knowledge video: ONE story (k1) whose sources are the topic's Wikipedia pages.
    -> (data, path)"""
    from engine import news
    c = cfg()
    topic = topic or pick(c)
    if not topic:
        raise RuntimeError("every football knowledge topic in channels.yaml is used: add topics")
    mx = c["knowledge"].get("max_chars_per_page", 9000)
    pages = [fetch_page(p, date, mx) for p in topic["pages"]]
    lead = pages[0]["text"].split("\n")[0]
    india = topic["category"] == "indian_football"
    st = dict(id="k1", headline=topic["title"], summary=lead[:1200], category=topic["category"],
              region="india" if india else "global", outlets=len(pages), first_seen=None, updated=None,
              keys=[], kind="knowledge", topic=topic["key"],
              sources=[dict(outlet=f"Wikipedia ({p['title']})", url=p["url"], time=None, title=p["title"],
                            summary=p["text"], license=p["license"]) for p in pages])
    run = run or news.next_run_number(CHANNEL, date, sim)
    data = dict(date=date, channel=CHANNEL, run=run, simulated=sim, kind="knowledge", focus=f"knowledge: {topic['category']}",
                topic=topic, focus_categories=[topic["category"]], widened=[], feeds=0, feeds_ok=0, feed_errors={},
                items=0, fresh=0, dropped={}, clusters=0, trending=0, in_focus=1, fresh_stories=1, updates=0,
                skipped_repeats=0, repeats=[], used_ledger=len(used()),
                fetched_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), stories=[st])
    d = news.day_dir(CHANNEL, date, sim); os.makedirs(d, exist_ok=True)
    path = os.path.join(d, f"stories_run{run}.json")
    json.dump(data, open(path, "w"), indent=1, ensure_ascii=False)
    log("news", "knowledge-candidates", date=date, run=run, topic=topic["key"], pages=len(pages),
        chars=sum(p["chars"] for p in pages))
    return data, path


def knowledge_share_now(c=None):
    """Share of football videos so far that were knowledge videos (logs/news_runs.jsonl), for the ~1-in-3 mix."""
    c = c or cfg()
    k = n = 0
    p = os.path.join(ROOT, "logs", "news_runs.jsonl")
    if os.path.exists(p):
        for line in open(p):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if "/football/" not in str(r.get("video", "")):
                continue
            v = int(r.get("videos") or 0)
            n += v
            k += v if r.get("kind") == "knowledge" else 0
    return k, n


def summary(data):
    t = data["topic"]
    print(f"knowledge topic: {t['title']}  (key {t['key']}, category {t['category']})")
    for s in data["stories"][0]["sources"]:
        txt = s["summary"]
        nums = sorted(set(re.findall(r"\b(1[89]\d\d|20\d\d)\b", txt)))
        print(f"  {s['outlet']}: {s['url']}")
        print(f"    {len(txt)} chars, {len(txt.split())} words, {txt.count(chr(10)) + 1} paragraphs; "
              f"years mentioned: {', '.join(nums[:14])}{' ...' if len(nums) > 14 else ''}")
        print(f"    lead: {txt.split(chr(10))[0][:420]}{'...' if len(txt.split(chr(10))[0]) > 420 else ''}")
    print(f"  cached in {os.path.relpath(wiki_dir(data['date']), ROOT)}/ ; license CC BY-SA 4.0 (attribution in description.txt)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["pick", "fetch", "used"])
    ap.add_argument("--topic", help="topic key from channels.yaml (default: the next in the rotation)")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    a = ap.parse_args()
    if a.cmd == "used":
        for u in used():
            print(f"{u['date']}  {u['category']:<16} {u['topic']}  ({u.get('video_dir')})")
        return
    if a.topic and a.topic not in topics():
        raise SystemExit(f"unknown topic '{a.topic}'; topics: {', '.join(topics())}")
    t = topics()[a.topic] if a.topic else pick()
    if a.cmd == "pick":
        print(json.dumps(t, ensure_ascii=False))
        return
    from engine import news
    data, path = candidates_for_knowledge(a.date, t, run=news.next_run_number(CHANNEL, a.date, True), sim=True)
    print(f"wrote {os.path.relpath(path, ROOT)} (simulation folder: not counted as a run)")
    summary(data)


if __name__ == "__main__":
    main()
