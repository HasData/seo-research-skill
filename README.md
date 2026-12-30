<p align="center">
  <img src="docs/seo-research.gif" width="100%" alt="SEO Research reads Google's results for best website analytics tools: Simple Analytics' list ranks ninth, the three pages at the top are four times longer, every list above it has a number in its title, and one People Also Ask question goes unanswered">
</p>
<p align="center"><sub>Real Google results recorded through HasData on December 23, 2026. <a href="docs/seo-research.mp4">With sound (MP4)</a></sub></p>

<h1 align="center">SEO Research</h1>

<p align="center"><b>Why does that page outrank yours? Paste a keyword and your URL.</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-22c55e" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/dependencies-none-0f172a" alt="No dependencies">
  <img src="https://img.shields.io/badge/Agent%20Skills-Claude%20Code%20%C2%B7%20Cursor%20%C2%B7%20Codex-f59e0b" alt="Agent Skills">
</p>

A free SEO content gap and SERP analysis skill for your AI agent. It reads the live Google results for your keyword,
opens the pages that rank above yours, and tells you what they have that your page doesn't: the format Google favors,
their length, the topics they share, the People Also Ask questions you don't answer, and whom the AI Overview cites.
Rank tracking and keyword clustering come with it. Data comes from [HasData](https://hasdata.com) APIs: no DataForSEO
markup, no Google sign-in, no scraping on your machine.

## A real example

Simple Analytics wrote a list of the best website analytics tools. On December 23, 2026 it ranked **#9** on Google
for "best website analytics tools". Here is what the pages above it have:

```
/seo-gap "best website analytics tools" https://www.simpleanalytics.com/web-analytics-tools

You rank #9 with simpleanalytics.com/web-analytics-tools · Google favors lists here (7 of the top 9), like yours
AI Overview cites 3 pages, none of them yours.

| # | Page                                          | Format | Words | In AI Overview |
| 1 | wpmailsmtp.com/best-web-analytics-tools       | list   | 5,484 | no             |
| 2 | fullstory.com/blog/website-analytics-tools    | list   | 6,024 | no             |
| 3 | technologychecker.io/blog/web-analytics-tools | list   | 8,924 | yes            |
| 9 | yours simpleanalytics.com/web-analytics-tools | list   | 1,532 | no             |

Length: the 3 pages opened run 5,484 to 8,924 words; yours 1,532, about 4x shorter than their average.

People also ask: your page carries the words of 3 of 4 questions Google shows:
  ✗ What is the 10-90 rule in web analytics?

Titles above you: 3 of 3 have a number (yours doesn't); 1 of 3 has the year (yours doesn't).
```

…plus the topics the pages above share that yours never mentions. Full output, with the other three commands:
[docs/example.md](docs/example.md).

## Try it in ten seconds, without a key

```bash
git clone https://github.com/HasData/seo-research-skill && cd seo-research-skill
python3 skills/seo-gap/scripts/seo.py gap --demo
```

On Windows the command is `python` instead of `python3`. The demo replays the real responses behind the example above.
Nothing to install, no key, no credits.

## Install

```bash
npx skills add hasdata/seo-research-skill
```

Then, in your agent:

```
/seo-gap "your keyword" https://your-site.com/your-page
```

or just ask: *"Why does that page outrank mine for 'best website analytics tools'?"*

<details>
<summary>Claude Code plugin, and other agents</summary>

```
/plugin marketplace add https://github.com/HasData/seo-research-skill
/plugin install seo-research@hasdata-seo-research
```

Commands then show up as `/seo-research:seo-gap` and so on. For any other agent, clone the repo and point it at
`skills/`. Each command is a folder with a `SKILL.md`; all of them use the engine in `skills/seo-gap/scripts/seo.py`,
so keep the folders together.

Without an agent, the engine is a plain command line tool:

```bash
python3 skills/seo-gap/scripts/seo.py gap "best website analytics tools" https://www.simpleanalytics.com/web-analytics-tools
python3 skills/seo-gap/scripts/seo.py rank simpleanalytics.com "website analytics tool" "cookie free analytics"
```
</details>

## Commands

| Command | What you get |
|---|---|
| `/seo-gap <keyword> <your page>` | Your position, the format Google favors, the pages above you with their length and whether the AI Overview cites them, the topics they share that your page doesn't mention, the People Also Ask questions you don't cover, and their title patterns |
| `/rank-check <domain> <keywords…>` | Your Google position for up to 20 keywords, the page that ranks, who is #1, whether an AI Overview shows, and what moved since your last check |
| `/paa-tree <keyword>` | The People Also Ask questions, two levels deep, plus related searches: an outline of what to answer |
| `/serp-clusters <keywords…>` | Keywords grouped by the pages Google ranks for them, so one page can target each group, and the groups where two of your pages compete |

Every command takes `--country`, `--language`, `--location "Austin,Texas,United States"` and `--device mobile`, and
`--demo` to run on the responses recorded on December 23, 2026 with no key.

## HasData key and credits

Live results need a HasData API key. The free plan gives **1,000 credits a month with no card**
([pricing](https://hasdata.com/prices)), and only successful requests are charged.

| Run | Credits |
|---|---|
| `/seo-gap` | about 15 to 35: 10 for Google's first page, 5 for each further page searched for yours, 1 for each page opened |
| `/rank-check` on six keywords | 60 to 90 |
| `/paa-tree` | 50 (the keyword and four of its questions) |
| `/serp-clusters` on eight keywords | 80, shared with `/rank-check` the same day |
| Running it again the same day | 0, it reads the day's cache |

So the free plan covers 30 to 60 page checks a month, or a weekly rank check of ten keywords plus about ten page checks.

1. Sign up at [app.hasdata.com](https://app.hasdata.com/sign-up) and copy your API key.
2. Put it in your shell, not in a file inside the repo: `export HASDATA_API_KEY="your-key"`.
3. Ask your agent: `/seo-gap "your keyword" https://your-site.com/your-page`.

## How it reads the results

- **Position** is your domain's first organic result: page 1 from Google's full results, pages 2 and 3 from SERP Light.
- **Format** comes from each result's title and address: list, comparison, guide, home page, product page, forum,
  video or article. "Google favors" is the most common one on page 1.
- **Topics** are terms in the H2-H4 headings of at least two pages above yours. "Doesn't mention" means the term
  appears nowhere on your page.
- **People also ask** counts a question as covered when your page carries its words. It is a word check, not a
  judgement of your answer.
- **Rankings are one search, from one place, on one day.** Positions near the bottom of page 1 move between searches.
  A page that refuses the request is reported as not opened, never as "missing".

Every rule: [`skills/seo-gap/references/method.md`](skills/seo-gap/references/method.md).

## What it doesn't do

No search volume, keyword difficulty, backlinks or Search Console data. Keep your usual tool for those; this one
answers what the live results page and the pages on it say.

## Data sources

All through [HasData](https://hasdata.com) APIs:

| API | What SEO Research takes from it | Docs |
|---|---|---|
| [Google SERP API](https://hasdata.com/apis/google-serp-api) | page 1: organic results, People Also Ask, related searches, the AI Overview and its citations | [docs](https://docs.hasdata.com/apis/google-serp-api/quickstart) |
| Google SERP Light API | result pages 2 and 3, to find your position | [docs](https://docs.hasdata.com/apis/google-serp/serp-light) |
| Google AI Overview API | the AI Overview when Google loads it separately | [docs](https://docs.hasdata.com/apis/google-serp/ai-overview) |
| [Web Scraping API](https://hasdata.com/apis/web-scraping-api) | the pages above yours and your own, as Markdown | [docs](https://docs.hasdata.com/apis/web-scraping-api/quickstart) |

## What it sends and stores

- Requests go only to `api.hasdata.com`: your keywords, country, language, city and device, the addresses of the pages
  to open, and your key in a header. No other APIs, no telemetry, no hooks, nothing posted anywhere.
- The key is read from `HASDATA_API_KEY`. It is never printed or written to disk.
- Local files live in `~/.seo-research/` (set `SEO_RESEARCH_HOME` to move them): the day's response cache and your
  saved rank checks. Delete the folder to start over.
- The demo keeps no page text: pages are stored as their headings, word counts and the terms the engine checked.

## Requirements

Python 3.9 or newer, standard library only.

## License

MIT.

Built by [HasData](https://hasdata.com), a cloud platform for extracting public web data. More skills for your agent:
[HasData/ai-visibility-skill](https://github.com/HasData/ai-visibility-skill) (does ChatGPT name your brand?),
[HasData/trend-radar-skill](https://github.com/HasData/trend-radar-skill),
[hasdata.com/integrations/agent-skills](https://hasdata.com/integrations/agent-skills) and
[HasData/agent-skills](https://github.com/HasData/agent-skills).
