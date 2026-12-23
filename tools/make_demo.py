"""Build skills/seo-gap/demo/ from a real recording.

1. Run the demo commands live with SEO_RESEARCH_HOME pointing at an empty folder; every response lands in
   <home>/cache/<date>/. The commands are listed in COMMANDS below.
2. python tools/make_demo.py <home>

Search responses keep only the fields the engine reads. A page opened by `gap` is never stored: the demo keeps a
digest of it (its headings, its word count, and which of the terms the engine checked it holds), so the demo prints
what the live run printed without republishing anyone's text.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "skills" / "seo-gap" / "scripts"
DEMO = ROOT / "skills" / "seo-gap" / "demo"
sys.path.insert(0, str(ENGINE))
import seo  # noqa: E402

GAP = ["best website analytics tools", "https://www.simpleanalytics.com/web-analytics-tools"]
RANK = ["simpleanalytics.com", "website analytics tool", "best website analytics tools", "google analytics alternative",
        "privacy friendly analytics", "cookie free analytics", "free website analytics"]
PAA = ["website analytics tool"]
CLUSTERS = ["website analytics tool", "best website analytics tools", "web analytics tools", "google analytics alternative",
            "google analytics alternatives", "privacy friendly analytics", "cookie free analytics", "free website analytics"]
COMMANDS = [["gap", *GAP], ["gap", GAP[0], "simpleanalytics.com"], ["rank", *RANK], ["paa", *PAA],
            ["clusters", *CLUSTERS, "--domain", "simpleanalytics.com"]]
FEATURES = ["localResults", "inlineVideos", "shortVideos", "topStories", "inlineImages", "knowledgeGraph", "answerBox",
            "immersiveProducts", "shoppingResults", "ads", "discussionsAndForums"]


def pick(d, keys):
    return {k: d[k] for k in keys if k in d and d[k] is not None}


def trim_ao(ao):
    if not ao:
        return None
    if ao.get("pageToken") and not ao.get("textBlocks"):
        return {"pageToken": ao["pageToken"]}
    # the overview's own words are Google's; the demo keeps that it was shown and what it cites
    return {"textBlocks": [{"type": "paragraph"}] if ao.get("textBlocks") else [],
            "references": [pick(r, ["index", "title", "link", "source"]) for r in ao.get("references") or []]}


def trim_serp(data):
    keep = {"organicResults": [pick(r, ["position", "title", "link"]) for r in data.get("organicResults") or []],
            "relatedQuestions": [pick(r, ["question"]) for r in data.get("relatedQuestions") or []],
            "relatedSearches": [pick(r, ["query"]) for r in data.get("relatedSearches") or []]}
    ao = trim_ao(data.get("aiOverview"))
    if ao:
        keep["aiOverview"] = ao
    for k in FEATURES:
        if data.get(k):
            keep[k] = "shown"
    return keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("home", help="the SEO_RESEARCH_HOME used for the recording")
    ap.add_argument("--day", help="cache day, default the last one")
    args = ap.parse_args()
    home = Path(args.home)
    day = home / "cache" / args.day if args.day else sorted((home / "cache").iterdir())[-1]

    # replay the demo commands on the full recording and note every response they read and every term they check
    used, checked = set(), {}
    real_get, real_fetch, real_mentions = seo.Client.get, seo.fetch_page, seo.page_mentions

    def get(self, kind, params, body=None):
        used.add(seo.sig_file(kind, params))
        return real_get(self, kind, params, body)

    def fetch(client, url):
        page, err = real_fetch(client, url)
        if page is not None:
            page["_url"] = url
        return page, err

    def page_mentions(page, term):
        hit = real_mentions(page, term)
        checked.setdefault(page.get("_url"), {})[term] = hit
        return hit

    seo.Client.get, seo.fetch_page, seo.page_mentions = get, fetch, page_mentions
    seo.HOME = home
    seo.NOW = datetime.strptime(day.name, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    for argv in COMMANDS:
        a = seo.build_parser().parse_args(argv + ["--json"])
        {"gap": seo.cmd_gap, "rank": seo.cmd_rank, "paa": seo.cmd_paa, "clusters": seo.cmd_clusters}[argv[0]](a, seo.Client())
    seo.Client.get, seo.fetch_page, seo.page_mentions = real_get, real_fetch, real_mentions

    out = DEMO / "responses"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.json"):
        old.unlink()
    n = 0
    for name in sorted(used):
        f = day / name
        data = json.loads(f.read_text(encoding="utf-8"))
        kind = name.rsplit("-", 1)[0]
        if kind in ("serp", "light"):
            data = trim_serp(data)
        elif kind == "aioverview":
            data = {"aiOverview": trim_ao(data.get("aiOverview") or data)}
        elif kind == "web":
            md = data.get("text") or data.get("markdown") or ""
            page = seo.page_from_markdown(md)
            url = next((u for u in checked if u and seo.sig_file("web", {"url": u}) == name), None)
            data = {"digest": {"headings": page["headings"], "words": page["words"], "h1": page["h1"],
                               "has": sorted(t for t, hit in (checked.get(url) or {}).items() if hit)}}
        (out / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        n += 1
    recorded = max((day / name).stat().st_mtime for name in used)
    meta = {"recorded_at": datetime.fromtimestamp(recorded, timezone.utc).replace(microsecond=0).isoformat(),
            "gap": GAP, "commands": [" ".join(f'"{x}"' if " " in x else x for x in c) for c in COMMANDS],
            "note": "Real HasData responses, trimmed to the fields the engine reads; pages kept as digests."}
    (DEMO / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    size = sum(p.stat().st_size for p in DEMO.rglob("*.json"))
    print(f"demo: {n} responses from {day.name}, {size // 1024} KB")


if __name__ == "__main__":
    main()
