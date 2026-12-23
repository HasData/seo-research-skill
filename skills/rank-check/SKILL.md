---
name: rank-check
description: Free Google rank tracker for your agent - your site's position on live Google for a list of keywords, the page that ranks, who is #1, whether an AI Overview shows (and cites you), and what moved since the last check. By city, country and device, through HasData APIs, no Google sign-in. Use for "check my rankings", "where do I rank for", "rank tracking", "keyword positions", "did my rankings change".
license: MIT
---

# rank-check

Uses the engine of the `seo-gap` skill next to this one:
`../seo-gap/scripts/seo.py` (in Claude Code: `${CLAUDE_SKILL_DIR}/../seo-gap/scripts/seo.py`).
If that folder is missing, install the whole pack: `npx skills add hasdata/seo-research-skill`.

1. Take the user's domain and up to 20 keywords as people type them into Google.
2. Run `python3 seo.py rank site.com "keyword one" "keyword two"`.
   - `--depth 3` looks through three result pages (default 2, the top 20).
   - `--country`, `--language`, `--location "City,State,Country"`, `--device mobile` as in `seo-gap`.
   - `--overview` also opens AI Overviews that Google loads separately, to see whether they cite the site (+10 each).
   - `--demo` runs the recorded check of simpleanalytics.com on six keywords.
3. Show the table as printed. Every run is saved in `~/.seo-research/ranks/`; the next run on a later day with the same
   place and device adds a Change column. "2 of your pages" marks a keyword where two of the user's pages rank on page 1.
4. For a keyword where the site is low or missing, offer `seo-gap` on it.

Cost: 10 credits per keyword for page 1, plus 5 for each further page searched when the site isn't on page 1. Six
keywords run 60 to 90 credits. Cached for the day.

Rules for showing results: see the `seo-gap` skill, "Presenting results".
