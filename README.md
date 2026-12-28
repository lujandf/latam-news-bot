# LatAm news bot

A weekly agent that reads a fixed list of trustworthy sources, picks the stories
that matter across trade, AI, investment and creative industries, and drafts a
LinkedIn article for you to review and post.

It opens a pull request. It never publishes anything on your behalf.

**Why it exists:** weekly news roundups are common. This one is built for people
who work between Australia and Latin America, and every source is chosen by a
person. Editorial direction by [Luján De Felice](https://github.com/lujandf),
code written with Claude.

See a real run: [recaps/2026-W53.md](recaps/2026-W53.md).

---

## How trust works here

The agent does not search the web and does not crawl. It reads `sources.yml` and
nothing else. If a source is not in that file, it cannot reach your article.
That is the entire trust model, and it is deliberately boring.

Sources sit in three tiers. Tier 1 is wires, multilaterals and government. Tier 2
is specialist trade press. Tier 3 is regional general press, capped at two items
per recap. The triage prompt enforces those caps.

Every claim the writer produces carries a confidence rating. Anything below
"high" gets flagged in a **Before publishing** block at the bottom of the draft,
telling you exactly what to verify. That block is for you and gets deleted
before posting.

---

## Try it on your computer

```bash
pip install -r requirements.txt
python latam_news_bot.py
```

This takes about a minute and writes a recap into `recaps/`. It works without an
API key: you get a linked reading list. Set `ANTHROPIC_API_KEY` to get a drafted
article instead.

To run it every week on GitHub, follow [SETUP.md](SETUP.md).

---

## Cost

Two model calls per week. Triage runs on Sonnet because it handles volume
cheaply. Writing runs on Opus once, on a short curated input. At weekly cadence
this is cents per run, not dollars.

Change `TRIAGE_MODEL` or `WRITE_MODEL` in the workflow environment to adjust.

---

## Editing what it covers

**Sources**: add or remove entries in `sources.yml`, then re-run the validator.

**Editorial focus**: edit the `themes` block. The `signals` lists are literal
substring matches against headline and summary, so specific phrases work better
than single words. "film festival" is useful, bare "festival" matched a
shooting at a Seattle food festival during testing.

**Voice**: `prompts/article.md` holds the house style, including the banned word
list, Australian spelling and the no-em-dash rule. Change it there and every
future recap follows.

**Selection standards**: `prompts/triage.md` decides what earns a place. It
currently pushes down conference recaps, daily market notes and press releases.

---

## Two flags on the source list

Some feeds are region-constrained by their query, some are topic-constrained,
and the filter treats them differently.

- Every item must match a **geography** term. This is what keeps unrelated
  stories out.
- An item must also match a **theme** signal, unless the source is marked
  `topic_scoped: true`, meaning its feed query already pins the subject.

RSS summaries are frequently just the headline repeated. Demanding an explicit
theme keyword inside twelve words discards most of a good specialist feed, which
is why the exception exists.

---

## What was tested, and what was not

- **Live run, 28 December 2026:** collected 7 stories from the 16 sources and wrote
  a reading list. It was Christmas week, so volume was low.
- **Automated tests:** matching, date window, duplicates and the no-key reading list.
  They run on every pull request.
- **Not tested:** the AI triage and writing calls, because they need an API key. Read
  the first draft closely before you trust the schedule.

---

## Known limitations

Reuters and AP contribute less than their tier suggests. Both retired public RSS,
so they come in through Google News publisher queries whose headlines often fail
the theme filter. The specialist feeds carry most of the load. If the wires
matter to you, consider a paid API for them.

Google News rate limits. Sixteen sources with throttling takes several minutes.
Adding many more will need the throttle raised.

The agent reads headlines and summaries, not full articles. It is good at
telling you what happened and worth reading. It cannot analyse a document it has
not opened, and the prompts forbid it from filling gaps from memory.

---

## Files

```
latam_news_bot.py              run everything locally
sources.yml                    the allowlist and editorial config
prompts/triage.md              what earns a place in the recap
prompts/article.md             house style and accuracy rules
scripts/feeds.py               fetching with retry and backoff
scripts/fetch.py               collect, filter, dedupe
scripts/synthesise.py          triage, then write
scripts/validate_sources.py    run after every sources.yml edit
recaps/                        drafts land here, one per week
```
