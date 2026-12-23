# How SEO Research reads Google

Everything below is what `scripts/seo.py` does; every line of its output comes from these rules.

## Requests

| What | HasData API | Credits |
|---|---|---|
| Google's first page: organic results, People Also Ask, related searches, AI Overview | Google SERP API, `/scrape/google/serp` | 10 |
| The AI Overview, when Google loads it separately | `/scrape/google/ai-overview` with the page token | 10 |
| Result pages 2 and later | Google SERP Light API, `/scrape/google-light/serp` with `start` | 5 |
| A page, as Markdown, without JavaScript, through a datacenter proxy | Web Scraping API, `/scrape/web` | 1 |

Every command takes Google's first page from the full SERP API, so `seo-gap`, `rank-check` and `serp-clusters` read the
same response for the same keyword on the same day (it is cached in `~/.seo-research/cache/<date>/`). Google returns
about ten results a page; a `num` of 100 no longer brings more, so deeper positions cost one request per page.

The market is `gl` (country) and `hl` (language), `location` (a Google canonical location such as
`Austin,Texas,United States`) and `deviceType` (desktop, mobile, tablet).

## seo-gap

1. **Position**: the first organic result whose domain is the user's (subdomains count), on page 1, then on SERP Light
   pages 2 and 3 (`--depth`). Positions on later pages add the results of the pages before.
2. **Pages above you**: the organic results ranked above the user's page (all of page 1 when the page isn't on it),
   in order. Forum threads and videos are listed and skipped. Each other page is opened; one that refuses the request
   or comes back empty is listed as such and the next one is opened, until `--pages` pages (default 3) are read or
   three more have been tried.
3. **Your page**: the address given, or with a bare domain the page of it that ranks (else its home page).
4. **Format** from the title and address, first rule that matches: forum (reddit.com, quora.com, Stack Exchange),
   video (YouTube, Vimeo, TikTok), comparison ("vs", "alternatives", "compared"), list ("best", "top", or a number
   followed by tools, apps, ways and the like), guide ("how to", "guide", "what is"), home page (no path), product
   page (/pricing, /features, /product...), else article. "Google favors" is the most common format on page 1.
5. **Length**: words from the page's first heading to its end, menus and footers included.
6. **Topics**: from every H2-H4 heading of the pages read, the two-word terms and the single words of four letters or
   more, leaving out common words, the search's own words and generic headings ("Conclusion", "FAQ", "Pricing and
   Plans" alone). A term in the headings of at least two of the pages read is a shared topic; a single word that only
   occurs inside a shared two-word term is shown as that term. "Your page doesn't mention" means the term appears
   nowhere in the user's page. It needs at least two pages read.
7. **People also ask**: a question counts as covered when the user's page contains all but one of the question's
   words, leaving out common words and the search's own words (a plural also matches its singular).
8. **AI Overview**: the domains of its references; "in AI Overview" marks results from a cited domain.
9. **Titles**: a number other than a year, a year (20xx), and every word of the search apart from common words like
   "best", for the pages opened and the user's.

## rank-check

The first organic result of the user's domain on page 1 (full SERP), then on SERP Light pages up to `--depth`
(default 2). "AI Overview" is whether Google showed one; with `--overview` an overview that Google loads separately is
opened to see whether it cites the domain. Each run is saved in `~/.seo-research/ranks/<domain>/`; the Change column
compares with the last run from an earlier day for the same country, city and device.

## paa-tree

The People Also Ask questions on page 1 of the keyword; the first `--breadth` (default 4) are each searched in turn
and their own questions added beneath them, without repeats. Related searches come from the keyword's page 1.

## serp-clusters

Page 1 of each keyword. Two keywords are linked when their results share at least `--min-shared` (default 3) pages,
compared by address without "www" and trailing slashes. Groups are the linked keywords taken together, so a keyword
joins a group through any one link. "Your pages compete" means more than one page of the user's domain ranks in the
group's results.

## Limits

- One search from one place on one day. Results near the bottom of page 1 move between searches.
- No search volume, keyword difficulty, backlinks or Search Console data.
- Pages are opened without JavaScript; a page built in the browser, or one that refuses datacenter traffic, is reported
  as not opened.
- Topic and question checks match words, not meaning. They point at what to look at, not at what to write.

## Demo

`--demo` reads responses recorded on December 23, 2026 (US, English, desktop) for:

```
gap "best website analytics tools" https://www.simpleanalytics.com/web-analytics-tools
gap "best website analytics tools" simpleanalytics.com
rank simpleanalytics.com "website analytics tool" "best website analytics tools" "google analytics alternative" "privacy friendly analytics" "cookie free analytics" "free website analytics"
paa "website analytics tool"
clusters "website analytics tool" "best website analytics tools" "web analytics tools" "google analytics alternative" "google analytics alternatives" "privacy friendly analytics" "cookie free analytics" "free website analytics" --domain simpleanalytics.com
```

Search responses keep the fields the engine reads (the AI Overview keeps that it was shown and what it cites). Pages are
kept as digests: headings, word count and which of the checked terms they hold.
