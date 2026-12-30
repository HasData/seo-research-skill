#!/usr/bin/env python3
"""SEO Research: why the pages above yours rank, on live Google. Rankings, People Also Ask, AI Overview citations and
the competing pages themselves, all through HasData APIs.

Python 3.9+, standard library only. Reads the key from HASDATA_API_KEY and never prints or stores it.

    python seo.py gap "best website analytics tools" https://www.simpleanalytics.com/
    python seo.py rank simpleanalytics.com "website analytics" "privacy friendly analytics" "google analytics alternative"
    python seo.py paa "website analytics tool"
    python seo.py clusters "website analytics" "web analytics tools" "google analytics alternative"

Add --demo to run on recorded responses without a key, --json for machine-readable output.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

VERSION = "0.1.0"
API = "https://api.hasdata.com"
HERE = Path(__file__).resolve().parent
DEMO_DIR = HERE.parent / "demo"
HOME = Path(os.environ.get("SEO_RESEARCH_HOME") or (Path.home() / ".seo-research"))
NOW = datetime.now(timezone.utc)

CREDITS = {"serp": 10, "light": 5, "aioverview": 10, "web": 1}
PATHS = {"serp": "/scrape/google/serp", "light": "/scrape/google-light/serp", "aioverview": "/scrape/google/ai-overview",
         "web": "/scrape/web"}

STOP = set("""a an the and or of for to in on at by with from as is are was were be been it its this that these those
your you we our my i me what which who how why when where do does did can could should would will vs versus not no
than then so if into about over more most best top new free all any each per via get your their there here also
between using without within across after before during through under really need use used know make like just one
two three four five six seven eight nine ten quick glance actually ever really much many way ways should vs
""".split())
# headings every page has, which say nothing about the subject
GENERIC = set("""introduction intro conclusion summary overview faq faqs frequently asked questions table contents
final thoughts verdict related posts articles share comments comment author about subscribe newsletter resources
read next more learn sign started getting key takeaways takeaway tldr tl dr bottom line wrapping up wrap
experience expert review reviews breakdown pros cons pricing plans feature features difference choose choosing
benefits tips works matters important consider considerations factors things ready final""".split())
# kept even though GENERIC holds them alone: they are real subjects when two words say so ("free plan", "pricing plans")
FORMAT_RULES = [
    ("forum", lambda t, u, d: d.endswith(("reddit.com", "quora.com", "stackexchange.com", "stackoverflow.com")) or "/forum" in u),
    ("video", lambda t, u, d: d.endswith(("youtube.com", "vimeo.com", "tiktok.com"))),
    ("comparison", lambda t, u, d: bool(re.search(r"\bvs\.?\b|\bversus\b|\balternatives?\b|\bcompared\b|\bcomparison\b", t))),
    ("list", lambda t, u, d: bool(re.search(r"^\s*(the\s+)?\d+\s|\b(best|top)\s+\d+|\b\d+\s+(best|top)\b|\b(best|top)\b"
                                            r"|\b\d+\b(\s+[a-z-]+){0,3}\s+(tools|apps|ways|tips|examples|software|platforms|"
                                            r"services|sites|ideas|alternatives|options|plugins|extensions|products)\b", t))),
    ("guide", lambda t, u, d: bool(re.search(r"\bhow to\b|\bguide\b|\btutorial\b|\bwhat (is|are)\b|\bexplained\b|\bbeginner", t))),
    ("home page", lambda t, u, d: urllib.parse.urlsplit(u).path.strip("/") in ("", "en", "en-us", "us")),
    ("product page", lambda t, u, d: bool(re.search(r"/(pricing|features?|product|products|solutions?|platform|tools?)(/|$)", u.lower()))),
]


class SeoError(Exception):
    pass


# --------------------------------------------------------------------------- storage

def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "site"


def sig_file(kind: str, params: dict) -> str:
    sig = kind + "?" + urllib.parse.urlencode(sorted((k, str(v)) for k, v in params.items()))
    return f"{kind}-{hashlib.sha1(sig.encode()).hexdigest()[:12]}.json"


# --------------------------------------------------------------------------- HTTP

class Client:
    """One request at a time, cached for the day, so a second run on the same day costs nothing."""

    def __init__(self, demo: bool = False):
        self.demo = demo
        self.key = os.environ.get("HASDATA_API_KEY", "").strip()
        self.calls, self.credits, self.cached = 0, 0, 0

    def need_key(self):
        if not self.demo and not self.key:
            raise SeoError("HASDATA_API_KEY is not set.\n"
                           "Get a key at https://app.hasdata.com/sign-up (the free plan gives 1,000 credits a month, no card),\n"
                           "then: export HASDATA_API_KEY=\"your-key\"\nOr try the recorded demo first: add --demo.")

    def get(self, kind: str, params: dict, body: dict | None = None):
        """(data, error)"""
        name = sig_file(kind, params)
        if self.demo:
            data = load_json(DEMO_DIR / "responses" / name, None)
            if data is None:
                raise SeoError(demo_scope())
            self.cached += 1
            return data, None
        path = HOME / "cache" / NOW.strftime("%Y-%m-%d") / name
        data = load_json(path, None)
        if data is not None:
            self.cached += 1
            return data, None
        self.need_key()
        data, err = self._request(PATHS[kind], params, body)
        if err is None:
            self.calls += 1
            self.credits += CREDITS[kind]
            save_json(path, data)
        return data, err

    def _request(self, path, params, body):
        if body is not None:
            req = urllib.request.Request(API + path, data=json.dumps(body).encode(), method="POST",
                                         headers={"x-api-key": self.key, "Content-Type": "application/json"})
        else:
            req = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(params),
                                         headers={"x-api-key": self.key, "User-Agent": f"seo-research-skill/{VERSION}"})
        last = ""
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    raw = r.read() or b"{}"
                    try:
                        return json.loads(raw), None
                    except ValueError:      # the Web Scraping API answers a single text format as plain text
                        return {"text": raw.decode("utf-8", "replace")}, None
            except urllib.error.HTTPError as e:
                detail = re.sub(r"\s+", " ", e.read()[:200].decode("utf-8", "replace"))
                if e.code == 401:
                    return None, "HTTP 401: the API key was rejected"
                last = f"HTTP {e.code}: {detail}"
                if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(4 * (attempt + 1))
                    continue
                return None, last
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                last = f"network error: {getattr(e, 'reason', e)}"
                if attempt < 2:
                    time.sleep(4)
                    continue
        return None, last


def demo_scope() -> str:
    meta = load_json(DEMO_DIR / "meta.json", {})
    lines = ["The demo recording covers:"] + [f"  {c}" for c in meta.get("commands", [])]
    return "\n".join(lines + ["This run asks for something else. Set HASDATA_API_KEY and drop --demo for live results."])


# --------------------------------------------------------------------------- parsing

def domain_of(url: str) -> str:
    host = urllib.parse.urlsplit(url if "//" in (url or "") else "//" + (url or "")).netloc.lower()
    return re.sub(r"^(www\d?|m)\.", "", host.split(":")[0])


def same_site(url: str, domain: str) -> bool:
    d = domain_of(url)
    return bool(domain) and (d == domain or d.endswith("." + domain))


def norm_url(url: str) -> str:
    p = urllib.parse.urlsplit(url or "")
    return (domain_of(url) + p.path.rstrip("/")).lower()


def tokens(text: str) -> list:
    return re.findall(r"[a-z0-9][a-z0-9'+-]*", (text or "").lower())


def content_words(text: str, drop=()) -> list:
    return [t for t in tokens(text) if t not in STOP and t not in drop and len(t) > 2 and not t.isdigit()]


def page_from_markdown(md: str) -> dict:
    """Headings, the text from the first heading on, and its word count."""
    md = html.unescape(md or "")
    md = re.sub(r"```.*?```", " ", md, flags=re.S)
    target = r"\((?:[^()]|\([^()]*\))*\)"                               # a link target, one level of brackets inside
    md = re.sub(r"!\[[^\]]*\]" + target, " ", md)                        # images
    md = re.sub(r"\[([^\]]*)\]" + target, r"\1", md)                     # links keep their text
    lines = md.splitlines()
    first = next((i for i, l in enumerate(lines) if re.match(r"#{1,3}\s", l)), 0)
    body = lines[first:]
    heads = []
    for l in body:
        m = re.match(r"(#{1,6})\s+(.+?)\s*#*\s*$", l)
        if m:
            heads.append({"level": len(m.group(1)), "text": re.sub(r"[*_`]|[\s\"')\]]+$", "", m.group(2)).strip()})
    text = re.sub(r"[#*_>`|]", " ", "\n".join(body))
    return {"headings": heads, "text": text, "words": len(re.findall(r"[A-Za-z0-9]+(?:'[a-z]+)?", text)),
            "h1": next((h["text"] for h in heads if h["level"] == 1), "")}


def page_format(title: str, url: str) -> str:
    t, d = (title or "").lower(), domain_of(url)
    for name, rule in FORMAT_RULES:
        if rule(t, url, d):
            return name
    return "article"


def mentions(text: str, term: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + r"\s+".join(map(re.escape, term.split())) + r"(?![a-z0-9])", text.lower()) is not None


def heading_terms(heading: str, drop: set) -> set:
    clean = re.sub(r"^\s*(\d+[.)]|#\d+|step \d+:?|part \d+:?)\s*", "", heading.lower())
    words = [w for w in tokens(clean) if not w.isdigit()]
    terms = set()
    for a, b in zip(words, words[1:]):
        if a not in STOP and b not in STOP and a not in drop and b not in drop and not (a in GENERIC and b in GENERIC):
            terms.add(f"{a} {b}")
    for w in words:
        if w not in STOP and w not in drop and w not in GENERIC and len(w) > 3:
            terms.add(w)
    return terms


def shared_topics(pages: list, keyword: str) -> list:
    """Terms in the H2-H4 headings of at least two of the given pages: [{term, pages, example}]"""
    drop = set(content_words(keyword)) | {w.rstrip("s") for w in content_words(keyword)} | {w + "s" for w in content_words(keyword)}
    seen = {}
    for i, p in enumerate(pages):
        for h in p["headings"]:
            if h["level"] < 2 or h["level"] > 4:
                continue
            for term in heading_terms(h["text"], drop):
                e = seen.setdefault(term, {"term": term, "pages": set(), "example": h["text"]})
                e["pages"].add(i)
    need = 2 if len(pages) >= 2 else 1
    out = [dict(e, pages=len(e["pages"])) for e in seen.values() if len(e["pages"]) >= need]
    # a word that only ever appears inside a shared two-word term is shown as the two-word term
    pairs = [e["term"] for e in out if " " in e["term"]]
    out = [e for e in out if " " in e["term"] or not any(e["term"] in p.split() for p in pairs)]
    return sorted(out, key=lambda e: (-e["pages"], -len(e["term"].split()), e["term"]))


def page_mentions(page: dict, term: str) -> bool:
    if "has" in page:                       # a recorded digest knows only the terms that were checked
        return term in page["has"]
    return mentions(page["text"], term)


def answers(page: dict, question: str, keyword: str) -> bool:
    """Does the page carry the question's own words (all but one of them, beyond the keyword's)?"""
    words = list(dict.fromkeys(content_words(question, drop=set(content_words(keyword)))))
    if not words:
        return True
    hit = sum(1 for w in words if page_mentions(page, w) or page_mentions(page, w.rstrip("s")))
    return hit >= max(1, len(words) - 1)


def serp_features(data: dict) -> list:
    keys = {"aiOverview": "AI Overview", "relatedQuestions": "People also ask", "localResults": "local pack",
            "inlineVideos": "videos", "shortVideos": "short videos", "topStories": "top stories", "inlineImages": "images",
            "knowledgeGraph": "knowledge panel", "answerBox": "answer box", "immersiveProducts": "products",
            "shoppingResults": "products", "ads": "ads", "discussionsAndForums": "forums"}
    out = []
    for k, name in keys.items():
        if (data or {}).get(k) and name not in out:
            out.append(name)
    return out


def ai_overview(client, data: dict):
    """(shown, [cited urls]) for a SERP response; fetches the overview when Google loads it separately (10 credits)."""
    ao = (data or {}).get("aiOverview") or {}
    if ao.get("pageToken") and not ao.get("textBlocks"):
        extra, err = client.get("aioverview", {"pageToken": ao["pageToken"]})
        if err or not extra:
            return True, []
        ao = extra.get("aiOverview") or extra
    refs = [r.get("link") or "" for r in ao.get("references") or [] if r.get("link")]
    return bool(ao.get("textBlocks") or refs), refs


# --------------------------------------------------------------------------- commands

def settings(args):
    p = {"gl": (args.country or "us").lower(), "hl": (args.language or "en").lower()}
    if getattr(args, "location", None):
        p["location"] = args.location
    if getattr(args, "device", None) and args.device != "desktop":
        p["deviceType"] = args.device
    return p


def find_rank(client, keyword, domain, base, depth):
    """Your first result for keyword within `depth` pages: (position, url, page-1 data, requests used)."""
    first, err = client.get("serp", dict(base, q=keyword))
    if err:
        raise SeoError(f"Google search failed: {err}")
    for r in first.get("organicResults") or []:
        if same_site(r.get("link") or "", domain):
            return r.get("position"), r.get("link"), first
    seen = len(first.get("organicResults") or [])
    for page in range(1, depth):
        data, err = client.get("light", dict(base, q=keyword, start=page * 10))
        if err:
            break
        for r in data.get("organicResults") or []:
            if same_site(r.get("link") or "", domain):
                return seen + (r.get("position") or 0), r.get("link"), first
        seen += len(data.get("organicResults") or [])
    return None, None, first


def fetch_page(client, url):
    data, err = client.get("web", {"url": url}, body={"url": url, "outputFormat": ["markdown"], "jsRendering": False,
                                                       "proxyType": "datacenter"})
    if err:
        return None, "the site refused the request" if err.startswith("HTTP 4") else err.split(":")[0]
    if (data or {}).get("digest"):
        d = data["digest"]
        return {"headings": d["headings"], "text": "", "words": d["words"], "h1": d.get("h1", ""), "has": set(d["has"])}, None
    md = (data or {}).get("text") or (data or {}).get("markdown") or ""
    if len(md) < 200:
        return None, "the page came back empty (it may need JavaScript)"
    return page_from_markdown(md), None


def cmd_gap(args, client):
    base = settings(args)
    if client.demo and not args.keyword:
        meta = load_json(DEMO_DIR / "meta.json", {})
        args.keyword, args.target = meta.get("gap", ["", ""])
    if not args.keyword or not args.target:
        raise SeoError('Give a keyword and your page: gap "best website analytics tools" https://site.com/page')
    keyword = args.keyword.strip()
    target = args.target.strip()
    domain = domain_of(target)
    if not domain or "." not in domain:
        raise SeoError(f'"{target}" is not a site. Give your page (https://site.com/page) or your domain (site.com).')
    is_page = bool(urllib.parse.urlsplit(target if "//" in target else "//" + target).path.strip("/"))
    pos, rank_url, first = find_rank(client, keyword, domain, base, args.depth)
    organic = first.get("organicResults") or []
    ao_shown, ao_refs = ai_overview(client, first)
    ao_domains = {domain_of(u) for u in ao_refs}
    your_url = target if (is_page or not rank_url) else rank_url
    if "//" not in your_url:
        your_url = "https://" + your_url
    others = [r for r in organic if not same_site(r.get("link") or "", domain)]
    if pos:
        others = [r for r in others if (r.get("position") or 0) < pos] or others
    pages = []
    for r in others:
        if sum(1 for x in pages if x["page"]) >= args.pages or len(pages) >= args.pages + 3:
            break
        fmt = page_format(r.get("title") or "", r["link"])
        entry = {"position": r.get("position"), "url": r["link"], "title": r.get("title") or "", "page": None, "error": None,
                 "format": fmt, "in_ai_overview": domain_of(r["link"]) in ao_domains}
        if fmt in ("forum", "video"):
            entry["error"] = f"a {'forum thread' if fmt == 'forum' else 'video'}, not compared"
        else:
            entry["page"], entry["error"] = fetch_page(client, r["link"])
        pages.append(entry)
    mine, mine_err = fetch_page(client, your_url)
    fmt_all = [page_format(r.get("title") or "", r.get("link") or "") for r in organic]
    lead = max(set(fmt_all), key=fmt_all.count) if fmt_all else None
    read = [p["page"] for p in pages if p["page"]]
    topics = shared_topics(read, keyword) if len(read) >= 2 else []
    if mine:
        for t in topics:
            t["yours"] = page_mentions(mine, t["term"])
    paa = [q.get("question") for q in first.get("relatedQuestions") or [] if q.get("question")]
    paa_check = [{"question": q, "yours": answers(mine, q, keyword) if mine else None} for q in paa]
    your_title = next((r.get("title") for r in organic if same_site(r.get("link") or "", domain)), None) or (mine or {}).get("h1") or ""
    result = {
        "keyword": keyword, "domain": domain, "your_url": your_url, "position": pos, "ranking_url": rank_url,
        "depth": args.depth * 10, "country": base["gl"], "language": base["hl"], "location": base.get("location"),
        "device": base.get("deviceType", "desktop"), "at": NOW.isoformat(timespec="seconds"),
        "lead_format": lead, "formats": fmt_all, "your_format": page_format(your_title, your_url),
        "ai_overview": {"shown": ao_shown, "cited": ao_refs, "cites_you": domain in ao_domains},
        "features": serp_features(first),
        "top": [{k: v for k, v in p.items() if k != "page"} | ({"words": p["page"]["words"]} if p["page"] else {}) for p in pages],
        "yours": {"words": mine["words"], "title": your_title} if mine else {"error": mine_err, "title": your_title},
        "topics": topics, "paa": paa_check,
        "titles": {"top": [p["title"] for p in pages], "yours": your_title},
        "organic": [{"position": r.get("position"), "url": r.get("link"), "title": r.get("title")} for r in organic],
    }
    if args.json:
        return json.dumps(result, ensure_ascii=False, indent=1)
    return render_gap(client, result)


def title_signals(title: str, keyword: str) -> dict:
    t = (title or "").lower()
    kw = content_words(keyword)
    return {"number": bool(re.search(r"\b\d+\b", re.sub(r"\b(19|20)\d\d\b", "", t))), "year": bool(re.search(r"\b20\d\d\b", t)),
            "keyword": all(mentions(t, w) or mentions(t, w.rstrip("s")) for w in kw)}


def render_gap(client, r):
    kw, dom = r["keyword"], r["domain"]
    where = r["location"] or r["country"].upper()
    out = demo_note(client) + [f"# Why the pages above you rank · \"{kw}\"",
                               f"{where} · {r['language']} · {r['device']} · {fmt_date(NOW)} · {cost_line(client)}", ""]
    pos = f"**You rank #{r['position']}** with {short(r['ranking_url'])}" if r["position"] else \
        f"**{dom} is not in Google's top {r['depth']}** for this search"
    lead = r["lead_format"]
    n_lead = r["formats"].count(lead) if lead else 0
    out.append(pos + (f" · Google favors **{plural(lead)}** here ({n_lead} of the top {len(r['formats'])})" if lead else "")
               + (f", yours is a **{r['your_format']}**" if r["your_format"] != lead else ", like yours"))
    ao = r["ai_overview"]
    if ao["shown"]:
        out.append(f"AI Overview cites {len(ao['cited'])} page{'s' if len(ao['cited']) != 1 else ''}"
                   + (", yours among them." if ao["cites_you"] else ", none of them yours."))
    else:
        out.append("No AI Overview on this search.")
    if r["features"]:
        out.append("On the page: " + ", ".join(r["features"]))
    out += ["", f"| # | Page | Format | Words | In AI Overview |", "|---|---|---|---|---|"]
    for p in r["top"]:
        words = f"{p['words']:,}" if p.get("words") else (p.get("error") or "could not open")
        out.append(f"| {p['position']} | {short(p['url'])} · {cut(p['title'], 48)} | {p['format']} | {words} | "
                   f"{'yes' if p['in_ai_overview'] else 'no'} |")
    y = r["yours"]
    yw = f"{y['words']:,}" if y.get("words") else (y.get("error") or "could not open")
    out.append(f"| {('#' + str(r['position'])) if r['position'] else '—'} | **yours** {short(r['your_url'])} | {r['your_format']} | "
               f"{yw} | {'yes' if ao['cites_you'] else 'no'} |")
    topics = r["topics"]
    missing = [t for t in topics if t.get("yours") is False]
    n_read = sum(1 for p in r["top"] if p.get("words"))
    lens = sorted(p["words"] for p in r["top"] if p.get("words"))
    if lens and y.get("words"):
        span = f"the one page opened runs {lens[0]:,} words" if len(lens) == 1 else \
            f"the {len(lens)} pages opened run {lens[0]:,} to {lens[-1]:,} words"
        ratio = (sum(lens) / len(lens)) / max(1, y["words"])
        out += ["", f"**Length:** {span}; yours {y['words']:,}"
                + (f", about {ratio:.0f}x shorter than their average." if ratio >= 1.5 else
                   (f", about {1 / ratio:.0f}x longer than their average." if ratio <= 0.67 else ", about the same."))]
    out += ["", f"## What the pages above you cover and yours doesn't mention", ""]
    if n_read < 2:
        out.append("Fewer than two of the pages above you could be opened, so there is nothing shared to compare. "
                   "Try `--pages 5`.")
    elif not y.get("words"):
        out.append("Your page could not be opened, so it can't be compared. Topics the pages above you share:")
        missing = topics
    elif topics:
        out.append(f"Of {len(topics)} topics at least two of them share in their headings, your page mentions "
                   f"{len(topics) - len(missing)}.")
    if not topics and n_read >= 2:
        out.append("The pages above you share no headings worth comparing.")
    for t in missing[: args_limit()]:
        out.append(f"- **{t['term']}** · {t['pages']} of {n_read} · e.g. \"{cut(t['example'], 70)}\"")
    if r["paa"]:
        done = [q for q in r["paa"] if q["yours"]]
        out += ["", "## People also ask", ""]
        if y.get("words"):
            out.append(f"Your page carries the words of {len(done)} of {len(r['paa'])} questions Google shows:")
        for q in r["paa"]:
            mark = "" if q["yours"] is None else ("✓ " if q["yours"] else "✗ ")
            out.append(f"- {mark}{q['question']}")
    sig = [title_signals(t, kw) for t in r["titles"]["top"]]
    ys = title_signals(r["titles"]["yours"], kw)
    if sig:
        out += ["", "## Titles", ""]
        bits = []
        for k, label in (("number", "a number"), ("year", "the year"), ("keyword", "every word of the search")):
            n = sum(1 for s in sig if s[k])
            bits.append(f"{n} of {len(sig)} {'has' if n == 1 else 'have'} {label}" + (" (yours has)" if ys[k] else " (yours doesn't)"))
        out.append("Above you: " + "; ".join(bits) + ".")
        if r["titles"]["yours"]:
            out.append(f"Yours: \"{cut(r['titles']['yours'], 90)}\"")
    out += ["", "---", "Rankings are one search from one place on one day. Next: `rank-check` to track your keywords, "
            "`paa-tree` for the questions to answer."]
    return "\n".join(out)


def cmd_rank(args, client):
    base = settings(args)
    domain = domain_of(args.domain)
    keywords = [k.strip() for k in args.keywords if k.strip()][: args.max]
    if not keywords:
        raise SeoError("Give at least one keyword.")
    rows = []
    for kw in keywords:
        first, err = client.get("serp", dict(base, q=kw))
        if err:
            rows.append({"keyword": kw, "error": err})
            continue
        organic = list(first.get("organicResults") or [])
        pos = url = None
        for r in organic:
            if same_site(r.get("link") or "", domain):
                pos, url = r.get("position"), r.get("link")
                break
        seen = len(organic)
        for page in range(1, args.depth):
            if pos:
                break
            data, err2 = client.get("light", dict(base, q=kw, start=page * 10))
            if err2:
                break
            for r in data.get("organicResults") or []:
                if same_site(r.get("link") or "", domain):
                    pos, url = seen + (r.get("position") or 0), r.get("link")
                    break
            seen += len(data.get("organicResults") or [])
        shown, refs = ai_overview(client, first) if args.overview else (bool(first.get("aiOverview")), [])
        mine_twice = [r.get("link") for r in organic if same_site(r.get("link") or "", domain)]
        rows.append({"keyword": kw, "position": pos, "url": url, "top": (organic[0].get("link") if organic else None),
                     "ai_overview": shown, "ai_cites_you": any(same_site(u, domain) for u in refs) if refs else None,
                     "features": serp_features(first), "your_urls_on_page_1": mine_twice})
    run = {"domain": domain, "at": NOW.isoformat(timespec="seconds"), "country": base["gl"], "language": base["hl"],
           "location": base.get("location"), "device": base.get("deviceType", "desktop"), "depth": args.depth * 10, "rows": rows}
    prev = previous_rank_run(client, domain, run)
    if not client.demo:
        save_json(HOME / "ranks" / slug(domain) / f"{NOW:%Y%m%dT%H%M%S}.json", run)
    if args.json:
        return json.dumps(dict(run, previous=prev and prev["at"]), ensure_ascii=False, indent=1)
    return render_rank(client, run, prev)


def previous_rank_run(client, domain, run):
    if client.demo:
        runs = [load_json(p, None) for p in sorted((DEMO_DIR / "ranks").glob("*.json"))]
    else:
        runs = [load_json(p, None) for p in sorted((HOME / "ranks" / slug(domain)).glob("*.json"))]
    runs = [x for x in runs if x and x.get("domain") == domain and x["at"][:10] < run["at"][:10]
            and (x.get("country"), x.get("location"), x.get("device")) == (run["country"], run["location"], run["device"])]
    return runs[-1] if runs else None


def render_rank(client, run, prev):
    before = {r["keyword"]: r.get("position") for r in (prev or {}).get("rows") or []}
    where = run["location"] or run["country"].upper()
    out = demo_note(client) + [f"# Google rankings · {run['domain']}",
                               f"{where} · {run['language']} · {run['device']} · top {run['depth']} · {fmt_date(NOW)} · {cost_line(client)}", ""]
    found = [r for r in run["rows"] if r.get("position")]
    out.append(f"**In the top {run['depth']} for {len(found)} of {len(run['rows'])} keywords**"
               + (f" · compared with {prev['at'][:10]}" if prev else ""))
    out += ["", "| Keyword | Position | " + ("Change | " if prev else "") + "Your page | #1 | AI Overview |",
            "|---|---|" + ("---|" if prev else "") + "---|---|---|"]
    for r in run["rows"]:
        if r.get("error"):
            out.append(f"| {r['keyword']} | failed ({r['error'][:50]}) |" + (" |" if prev else "") + " | | |")
            continue
        p = r.get("position")
        ch = ""
        if prev and r["keyword"] in before:
            b = before[r["keyword"]]
            ch = "new" if p and not b else ("lost" if b and not p else ("" if not p else ("=" if p == b else (f"▲{b - p}" if p < b else f"▼{p - b}"))))
        ao = "no" if not r["ai_overview"] else ("yes, cites you" if r.get("ai_cites_you") else "yes")
        twice = " (2 of your pages)" if len(r.get("your_urls_on_page_1") or []) > 1 else ""
        out.append(f"| {r['keyword']} | {('#' + str(p)) if p else '—'}{twice} | " + (f"{ch} | " if prev else "")
                   + f"{short(r['url']) if r['url'] else ''} | "
                   f"{short(r['top']) if r['top'] else ''} | {ao} |")
    out += ["", "---", "Every run is saved; run it again next week to see what moved. `seo-gap` explains a keyword where you are low."]
    return "\n".join(out)


def cmd_paa(args, client):
    base = settings(args)
    keyword = args.keyword.strip()
    first, err = client.get("serp", dict(base, q=keyword))
    if err:
        raise SeoError(f"Google search failed: {err}")
    roots = [q.get("question") for q in first.get("relatedQuestions") or [] if q.get("question")]
    seen = {q.lower() for q in roots}
    tree = []
    for q in roots:
        node = {"question": q, "children": []}
        if len(tree) < args.breadth:
            data, err = client.get("serp", dict(base, q=q))
            if not err:
                for c in data.get("relatedQuestions") or []:
                    t = c.get("question")
                    if t and t.lower() not in seen:
                        seen.add(t.lower())
                        node["children"].append(t)
        tree.append(node)
    related = [r.get("query") for r in first.get("relatedSearches") or [] if r.get("query")]
    if args.json:
        return json.dumps({"keyword": keyword, "tree": tree, "related_searches": related}, ensure_ascii=False, indent=1)
    where = base.get("location") or base["gl"].upper()
    n = len(roots) + sum(len(x["children"]) for x in tree)
    out = demo_note(client) + [f"# People also ask · \"{keyword}\"",
                               f"{where} · {base['hl']} · {fmt_date(NOW)} · {cost_line(client)}", ""]
    if not roots:
        out.append("Google shows no \"People also ask\" box for this search.")
    else:
        out.append(f"**{n} questions** Google shows for this search and for its first {min(args.breadth, len(roots))} questions.")
        out.append("")
        for node in tree:
            out.append(f"- **{node['question']}**")
            for c in node["children"]:
                out.append(f"  - {c}")
    if related:
        out += ["", "## Related searches", ""] + [f"- {r}" for r in related[:8]]
    out += ["", "---", "Each question is a heading your page can answer. `seo-gap` shows which of them your page already covers."]
    return "\n".join(out)


def cmd_clusters(args, client):
    base = settings(args)
    keywords = list(dict.fromkeys(k.strip() for k in args.keywords if k.strip()))[: args.max]
    if len(keywords) < 2:
        raise SeoError("Give at least two keywords to group.")
    domain = domain_of(args.domain) if args.domain else ""
    tops, errors = {}, {}
    for kw in keywords:
        data, err = client.get("serp", dict(base, q=kw))
        if err:
            errors[kw] = err
            continue
        tops[kw] = [{"url": norm_url(r.get("link") or ""), "link": r.get("link"), "position": r.get("position")}
                    for r in (data.get("organicResults") or [])[:10]]
    kws = list(tops)
    share = {}
    for i, a in enumerate(kws):
        for b in kws[i + 1:]:
            share[(a, b)] = len({x["url"] for x in tops[a]} & {x["url"] for x in tops[b]})
    # keywords that share at least `min_shared` of their top 10 pages go together (a link joins two groups)
    parent = {k: k for k in kws}

    def root(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    for (a, b), n in share.items():
        if n >= args.min_shared:
            parent[root(a)] = root(b)
    groups = {}
    for k in kws:
        groups.setdefault(root(k), []).append(k)
    clusters = sorted(groups.values(), key=lambda g: (-len(g), g[0]))
    result = []
    for g in clusters:
        pages = {}
        for kw in g:
            for x in tops[kw]:
                pages.setdefault(x["url"], {"link": x["link"], "keywords": set()})["keywords"].add(kw)
        common = sorted(((u, v) for u, v in pages.items() if len(v["keywords"]) == len(g) and len(g) > 1), key=lambda kv: kv[0])
        yours = {}
        if domain:
            for kw in g:
                for x in tops[kw]:
                    if same_site(x["link"] or "", domain):
                        yours.setdefault(kw, []).append((x["position"], x["link"]))
        urls = {u for v in yours.values() for _, u in v}
        result.append({"keywords": g, "pages_in_all": [v["link"] for _, v in common][:5],
                       "pairs": {f"{a} | {b}": share[(a, b)] if (a, b) in share else share.get((b, a), 0)
                                 for i, a in enumerate(g) for b in g[i + 1:]},
                       "yours": {k: v for k, v in yours.items()}, "your_pages": sorted(urls),
                       "split": len(urls) > 1})
    if args.json:
        return json.dumps({"clusters": result, "errors": errors, "min_shared": args.min_shared}, ensure_ascii=False, indent=1)
    where = base.get("location") or base["gl"].upper()
    out = demo_note(client) + [f"# Keyword groups by shared Google results",
                               f"{where} · {base['hl']} · {len(kws)} keywords · {fmt_date(NOW)} · {cost_line(client)}", ""]
    multi = [c for c in result if len(c["keywords"]) > 1]
    out.append(f"**{len(multi)} group{'s' if len(multi) != 1 else ''} one page can target** · keywords join when their top 10 "
               f"share {args.min_shared} or more pages")
    for i, c in enumerate(result, 1):
        if len(c["keywords"]) == 1:
            continue
        out += ["", f"## Group {i}: " + ", ".join(f"\"{k}\"" for k in c["keywords"]), ""]
        for pair, n in c["pairs"].items():
            if n >= args.min_shared:
                a, b = pair.split(" | ")
                out.append(f"- \"{a}\" and \"{b}\" share {n} of 10 pages")
        if c["pages_in_all"]:
            out.append("- Ranks for all of them: " + ", ".join(short(u) for u in c["pages_in_all"][:3]))
        if domain:
            if c["split"]:
                out.append(f"- **{len(c['your_pages'])} of your pages compete here:** " + ", ".join(short(u) for u in c["your_pages"])
                           + ". If they answer the same need, one page for the group is usually stronger.")
            elif c["your_pages"]:
                out.append(f"- Your page for the group: {short(c['your_pages'][0])}")
            else:
                out.append(f"- {domain} is not in the top 10 for any of them.")
    single = [c["keywords"][0] for c in result if len(c["keywords"]) == 1]
    if single:
        out += ["", "## Need a page of their own", ""] + [f"- \"{k}\"" for k in single]
    for kw, err in errors.items():
        out.append(f"- \"{kw}\": search failed ({err[:60]})")
    out += ["", "---", "Grouped by the pages Google ranks, not by the words: two keywords with the same results want one page."]
    return "\n".join(out)


# --------------------------------------------------------------------------- helpers

_LIMIT = [8]


def args_limit():
    return _LIMIT[0]


def short(url: str) -> str:
    p = urllib.parse.urlsplit(url or "")
    path = p.path.rstrip("/")
    s = domain_of(url) + (path if len(path) <= 40 else path[:37] + "...")
    return s or (url or "")


def cut(s: str, n: int) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def plural(fmt: str) -> str:
    return {"list": "lists", "guide": "guides", "comparison": "comparisons", "forum": "forum threads", "video": "videos",
            "home page": "home pages", "product page": "product pages", "article": "articles"}.get(fmt, fmt)


def fmt_date(dt):
    return f"{dt:%b} {dt.day}, {dt.year}"


def demo_note(client):
    if not client.demo:
        return []
    meta = load_json(DEMO_DIR / "meta.json", {})
    return [f"> DEMO · real HasData responses recorded {meta.get('recorded_at', '')[:10]} · no key, no credits", ""]


def cost_line(client):
    if client.demo:
        return "demo data, 0 credits"
    return f"{client.calls} request{'' if client.calls == 1 else 's'} · {client.credits} credits" + (f", {client.cached} from today's cache" if client.cached else "")


# --------------------------------------------------------------------------- main

def build_parser():
    p = argparse.ArgumentParser(prog="seo.py", description="SEO research on live Google through HasData APIs.")
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--demo", action="store_true", help="recorded responses, no key, no credits")
        sp.add_argument("--json", action="store_true")
        sp.add_argument("--country", help="two-letter code, default us")
        sp.add_argument("--language", help="two-letter code, default en")
        sp.add_argument("--location", help='a Google canonical location, e.g. "Austin,Texas,United States"')
        sp.add_argument("--device", choices=["desktop", "mobile", "tablet"], default="desktop")
        return sp

    s = common(sub.add_parser("gap", help="why the pages above yours rank for one keyword"))
    s.add_argument("keyword", nargs="?", help="the search (with --demo, optional)")
    s.add_argument("target", nargs="?", help="your page (https://site.com/page) or your domain (site.com)")
    s.add_argument("--depth", type=int, default=3, choices=[1, 2, 3, 4, 5], help="result pages to look for you in (10 each)")
    s.add_argument("--pages", type=int, default=3, help="how many pages above you to open (1 credit each)")
    s.add_argument("--topics", type=int, default=8, help="how many missing topics to list")

    s = common(sub.add_parser("rank", help="your position for a list of keywords"))
    s.add_argument("domain")
    s.add_argument("keywords", nargs="+")
    s.add_argument("--depth", type=int, default=2, choices=[1, 2, 3, 4, 5], help="result pages to look in (10 each)")
    s.add_argument("--max", type=int, default=20)
    s.add_argument("--overview", action="store_true", help="open AI Overviews Google loads separately, to see if they cite you")

    s = common(sub.add_parser("paa", help="the People Also Ask questions for a keyword, two levels deep"))
    s.add_argument("keyword")
    s.add_argument("--breadth", type=int, default=4, help="how many questions to expand (10 credits each)")

    s = common(sub.add_parser("clusters", help="group keywords that share Google results"))
    s.add_argument("keywords", nargs="+")
    s.add_argument("--domain", help="your site, to see which of your pages rank in each group")
    s.add_argument("--min-shared", type=int, default=3, help="shared top-10 pages that join two keywords")
    s.add_argument("--max", type=int, default=20)
    return p


def main(argv=None) -> int:
    global NOW
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    client = Client(demo=args.demo)
    if args.demo:
        meta = load_json(DEMO_DIR / "meta.json", {})
        try:
            NOW = datetime.fromisoformat(meta.get("recorded_at", "").replace("Z", "+00:00")) or NOW
        except ValueError:
            pass
    if getattr(args, "topics", None):
        _LIMIT[0] = args.topics
    try:
        if not args.demo:
            client.need_key()
        result = {"gap": cmd_gap, "rank": cmd_rank, "paa": cmd_paa, "clusters": cmd_clusters}[args.cmd](args, client)
    except SeoError as e:
        print(f"seo-research: {e}", file=sys.stderr)
        return 2
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
