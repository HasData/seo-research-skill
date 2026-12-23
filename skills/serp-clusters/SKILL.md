---
name: serp-clusters
description: Group keywords by the pages Google actually ranks for them - keywords whose top 10 results share pages want one page, the rest need their own - and flag groups where two of your pages compete (keyword cannibalization). SERP-based keyword clustering on live Google through HasData APIs. Use for "keyword clustering", "group these keywords", "one page or two", "keyword cannibalization", "content plan from a keyword list".
license: MIT
---

# serp-clusters

Uses the engine of the `seo-gap` skill next to this one:
`../seo-gap/scripts/seo.py` (in Claude Code: `${CLAUDE_SKILL_DIR}/../seo-gap/scripts/seo.py`).
If that folder is missing, install the whole pack: `npx skills add hasdata/seo-research-skill`.

1. Take 2 to 20 keywords. If the user names their site, pass it with `--domain`.
2. Run `python3 seo.py clusters "keyword one" "keyword two" "keyword three" --domain site.com`.
   - `--min-shared 4` makes groups stricter (default: 3 shared pages in the top 10 join two keywords).
   - The market options are the same as in `seo-gap`. `--demo` runs the recorded eight analytics keywords.
3. Show the groups as printed. A group is joined link by link, so two keywords in one group may share fewer pages
   with each other than with a third; the lines under each group show which pairs joined it. "Your pages compete" is a
   prompt to check, not a verdict: two pages for different needs can both be right.

Cost: 10 credits per keyword (page 1 of Google), shared with `rank-check` and `seo-gap` through the day's cache.

Rules for showing results: see the `seo-gap` skill, "Presenting results".
