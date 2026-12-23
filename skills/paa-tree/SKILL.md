---
name: paa-tree
description: The People Also Ask questions Google shows for a keyword, expanded two levels deep, plus related searches - a ready outline of the questions a page should answer, from live Google through HasData APIs. Use for "people also ask", "PAA", "what questions do people ask about X", "FAQ ideas", "content outline for this keyword", "what should my article cover".
license: MIT
---

# paa-tree

Uses the engine of the `seo-gap` skill next to this one:
`../seo-gap/scripts/seo.py` (in Claude Code: `${CLAUDE_SKILL_DIR}/../seo-gap/scripts/seo.py`).
If that folder is missing, install the whole pack: `npx skills add hasdata/seo-research-skill`.

1. Take one keyword as people type it into Google.
2. Run `python3 seo.py paa "the keyword"`. `--breadth 2` expands only the first two questions (default 4); the
   market options are the same as in `seo-gap`. `--demo` runs the recorded tree for "website analytics tool".
3. Show the tree as printed. You may group the questions into an outline for the user's page; keep Google's wording
   for each question and add none of your own as if Google showed it.

Cost: 10 credits for the keyword plus 10 for each question expanded: 50 with the defaults. Cached for the day.
Google shows no People Also Ask box for some searches; the output says so.

Rules for showing results: see the `seo-gap` skill, "Presenting results".
