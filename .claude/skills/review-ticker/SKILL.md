---
description: 
Review a single ticker: valuation multiples, price/volume technicals, and a fresh news/catalyst check.
---

## Arguments

`$ARGUMENTS` — one or more ticker symbols to review (e.g. `ODD`, `BARK`, `GTBIF`).

Call this skill as: `/review-ticker <TICKER> [<TICKER> ...]`

**Multi-ticker rule:** If more than one ticker is requested, **spawn one separate
agent per ticker by default** (in parallel) so valuation, price/volume technicals,
and news/catalyst research never cross-pollinate between stocks. With a single
ticker, run inline.

---

## Pipeline

Work through the steps below in order. Each step writes to a temp directory; the final step assembles everything into the finished report using [template.md](template.md).

### Step 0 — Skip if already reviewed this week

Before doing any work, check whether a review already exists for the current week (weeks start Monday). Reviews are named `YYYY-MM-DD-review.md`, and ISO dates sort lexically, so compare each existing review's date against this Monday:

```bash
week_start=$(date -v-mon +%F)
ls $ARGUMENTS/reviews/*-review.md 2>/dev/null \
  | sed 's#.*/##; s/-review\.md$//' \
  | awk -v w="$week_start" '$NF >= w { print }'
```

If that prints any date, a review already exists for this week. **Stop immediately** — do not run any scripts, create temp directories, or search the web. Report back to the user that a review already exists for `$ARGUMENTS` this week and give its path (`$ARGUMENTS/reviews/<date>-review.md`), then end the run. Only continue to Setup if nothing was printed.

### Setup

Create a working directory for this run:

```bash
mkdir -p /tmp/review-ticker-$ARGUMENTS
```

All intermediate files go here. Today's date is in YYYY-MM-DD format.

---

### Step 1 — Run data scripts

Run the three data commands, redirecting full output to files. Use `COLUMNS=300` so Rich renders wide tables without truncation.

```bash
COLUMNS=300 uv run check-valuation $ARGUMENTS > /tmp/review-ticker-$ARGUMENTS/valuation-raw.txt 2>&1
COLUMNS=300 uv run check-price $ARGUMENTS > /tmp/review-ticker-$ARGUMENTS/prices-raw.txt 2>&1
COLUMNS=300 uv run check-flow $ARGUMENTS > /tmp/review-ticker-$ARGUMENTS/flow-raw.txt 2>&1
```

Read all three files back in full before writing anything else.

**Currency rule:** `check-valuation` output is always USD, already converted. A
`(reports in CNY; 1 USD = 6.71 CNY)` header describes `FINANCIALS.yml`, not the
table — quote its figures as `\$`, never `¥`. To cite a native figure too, give
both: `\$51.6B (¥346.4B)`.

---

### Step 2 — Write section files

Write each qualitative section as its own file in `/tmp/review-ticker-$ARGUMENTS/`. Do not echo these to the user — they are intermediate artifacts only.

**Rating scale (used by every `RATING:` line below and at assembly).** Scale: −2.5 to +2.5 (1 decimal place). Use the full range. Bands:

| Range | Word |
|---|---|
| −2.5 to −1.5 | STRONG SELL |
| −1.5 to −0.5 | SELL |
| −0.5 to +0.5 | HOLD |
| +0.5 to +1.5 | BUY |
| +1.5 to +2.5 | STRONG BUY |

Each section ends with a sentiment score that reflects what its summary actually says — not a standalone judgment, but a numerical representation of the sentiment and conclusions just written — emitted as a `RATING: <score>` line on its own.

#### `valuation-summary.md`

\~300-word qualitative summary covering:

- Revenue trend (Y/Y growth or decline, acceleration/deceleration)
- FCF profile: FCF-positive? Trend? Material gap between company FCF and strict ex-SBC?
- Current valuation: TTM P/S, P/FCF, forward P/S vs. guidance or estimates — cheap, fair, or stretched relative to growth and FCF quality?
- Guidance trajectory: raise or cut track record across columns
- Notable balance-sheet items (net cash/debt, SBC burden relative to FCF)
- One-sentence verdict

```
RATING: <score>
```

#### `prices-summary.md`

\~300-word qualitative summary drawing on **both** `prices-raw.txt` (`check-price`) and `flow-raw.txt` (`check-flow`), covering:

- Recent price performance: WTD and MTD returns vs. benchmarks in the table
- SMA signal: above/below 20/50/200-day SMAs? Uptrend, downtrend, or mixed? Compare to benchmark SMAs
- Relative volume (rvol): elevated or subdued vs. 20/50/200-day averages? Conviction signal?
- Implied volatility: expected weekly and monthly move; elevated or calm vs. benchmark?
- Volume profile (POC): read the POC levels the table reports relative to the current price — support or resistance?
- Volume flow (from `check-flow`): read the hourly (day-over-day) and daily (week-over-week) grids — where is volume concentrating (which hours/days), is participation building or fading vs. the trailing-average fill %, and do the intraday/intraweek closes confirm or diverge from that volume? Is buying/selling pressure accumulating or distributing?
- One-sentence directional read

```
RATING: <score>
```

#### `news.md`

Investigate recent developments for **$ARGUMENTS** in two layers. First the **surface read**: a normal web search for what's moving the story and grabbing attention right now. Then go a layer deeper on what you find and ask: **is there a deeper truth underneath this, or is it mostly attention-grabbing?** — i.e. does the story rest on real data (reported financials, disclosed guidance and committed numbers, signed contracts, unit/subscriber/booking figures, regulatory decisions, verifiable transactions) or is it mostly noise (analyst price-target changes, rumor, "sources say" reporting, narrative/hype, forward-looking claims with nothing concrete behind them)?

**How to investigate (go beyond one round of search):**

1. **Surface pass** — a broad search to surface what's moving the story and getting attention (last 2–4 weeks): earnings, guidance changes, analyst actions, management changes, M&A, regulatory filings, unusual price moves.
2. **Depth pass** — for each material item, run a second search to find whatever hard data exists behind it: the company's own release or filing, disclosed figures, a regulator's decision, third-party data. The question is whether the headline is standing on something real or just repeating itself. (This repo's own records are usually more stale than what's online, so don't rely on them to confirm current news.)
3. For each development, say whether it's **substantiated** (there's real data underneath) or **mostly attention** (opinion, rumor, narrative, uncommitted forward claims), and note when a big price move is running ahead of anything concrete.

\~400-word section covering:

- The surface narrative: what's moving the story and grabbing attention now (last 2–4 weeks)
- The deeper read on each material item: substantiated by data vs. mostly attention, with the supporting evidence named where it exists
- Unusual price moves since the last earnings report and what drove them — and whether that driver is real or just narrative
- Upcoming catalysts: next earnings date, investor day, product launches, regulatory decisions, lock-up expirations
- Market sentiment: retail narrative and institutional posture (13F changes, short interest if notable) — flag where sentiment is detached from anything concrete
- Key risks: macro, competitive, balance-sheet, or execution risks specific to this ticker

```
RATING: <score>
```

#### `verdict.md`

One short paragraph (3–5 sentences): key drivers, main risk, what would change the rating. Do not include the numeric score here — it is assembled separately as `{{TOTAL_RATING}}`.

---

### Step 3 — Assemble the report

Read [template.md](template.md). Substitute every placeholder with the corresponding content:

| Placeholder | Source |
|---|---|
| `{{TICKER}}` | `$ARGUMENTS` |
| `{{DATE}}` | today's date |
| `{{PRICE}}` | ref price from the TTM column of `valuation-raw.txt` |
| `{{VALUATION_RAW}}` | full contents of `valuation-raw.txt` |
| `{{VALUATION_SUMMARY}}` | body of `valuation-summary.md` (everything before the `RATING:` line) |
| `{{VALUATION_RATING}}` | score from the `RATING:` line in `valuation-summary.md` |
| `{{VALUATION_RATING_WORD}}` | band word for `{{VALUATION_RATING}}` (rating scale, Step 2) |
| `{{PRICES_RAW}}` | full contents of `prices-raw.txt` |
| `{{FLOW_RAW}}` | full contents of `flow-raw.txt` |
| `{{PRICES_SUMMARY}}` | body of `prices-summary.md` (everything before the `RATING:` line) |
| `{{PRICES_RATING}}` | score from the `RATING:` line in `prices-summary.md` |
| `{{PRICES_RATING_WORD}}` | band word for `{{PRICES_RATING}}` (rating scale, Step 2) |
| `{{NEWS}}` | body of `news.md` (everything before the `RATING:` line) |
| `{{NEWS_RATING}}` | score from the `RATING:` line in `news.md` |
| `{{NEWS_RATING_WORD}}` | band word for `{{NEWS_RATING}}` (rating scale, Step 2) |
| `{{VERDICT}}` | full contents of `verdict.md` |
| `{{TOTAL_RATING}}` | average of the three section scores, rounded to 1 decimal place |
| `{{TOTAL_RATING_WORD}}` | band word for `{{TOTAL_RATING}}` (rating scale, Step 2) |

**Formatting rules:** In all written sections, with the exception for inline code spans (backtick-wrapped), where no escaping is needed.

- Escape every `$` that precedes a number or unit (e.g. `\$952M`, `\$16.81`). Bare `$` signs in markdown trigger math rendering.
- Escape every `~` used to mean "approximately" (e.g. `\~13%`, `\~\$3B`).

---

### Step 4 — Save

Create the output directory if needed and write the assembled report:

```
$ARGUMENTS/reviews/YYYY-MM-DD-review.md
```

### Step 5 — Cleanup

Remove the temporary working directory:

```bash
rm -rf /tmp/review-ticker-$ARGUMENTS
```

Then tell the user the report has been saved and give the file path. Do not echo the report contents to the chat.
