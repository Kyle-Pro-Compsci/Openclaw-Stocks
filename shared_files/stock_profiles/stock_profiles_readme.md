# Stock Profiles Guide

Cached per-stock research, so a company is not re-researched from scratch every day. Daily work asks
"what changed?" and updates only the section that changed.

## Folder naming

One folder per stock, named by the **bare 6-digit code with no suffix**: `688776`, `600519`.

A-share codes are partitioned across exchanges (600/601/603/605 SSE, 688 STAR, 000/001/002/003
SZSE, 300/301 ChiNext, 43/83/87/920 BSE), so a bare code cannot collide.

The reason for the bare code rather than `688776_国光电气` is **stability**: 股票简称 changes when
a company is ST'd or rebrands, which would either strand the folder or force a rename that breaks
every path pointing at it. The code never changes.

Strip the `.SH` / `.SZ` / `.BJ` suffix when building the path from `tracked_stocks.json`. Exchange
is recorded inside `stock_profile.json`.

## The three files

Created from the templates in `_templates/`, resolved through `paths.json`.

| File | Holds | Read it when |
|---|---|---|
| `stock_profile.json` | Current judgment: what it is, why it moves, how it trades, the story now, what matters and what to ignore | **Always first**, for any stock-specific task |
| `financial_valuation_snapshot.json` | The numbers: financial quality, and what the current price implies | Financial quality, earnings, margins, cash flow, balance sheet, real concept exposure, valuation, or rerating matters |
| `trading_history.jsonl` | The raw record of notable trading days | Price levels, prior reactions, or whether a move is likely to hold matter |

The split is **current judgment vs. numbers vs. accumulating record**:

- `stock_profile.json` holds everything needed to judge whether a stock matters today and what it is
  likely to do — including how it trades. Trading personality ("fades after limit-up") is identity,
  not history, so it lives here. Key levels live here too; they change often, but they are two or
  three fields. So does `recent_activity` — the last 2–3 notable days, one line each, replaced as new
  ones arrive — so a daily run can see recent threads without opening the history file.
- `financial_valuation_snapshot.json` keeps financials and valuation **together**: valuation
  assumptions only mean anything next to the financials that justify them, and splitting them leaves
  one half stale while the other is fresh.
- `trading_history.jsonl` is the only thing that genuinely accumulates, so it is the only thing
  separated out.

The profile holds **verdicts**; the history holds the **record** those verdicts are derived from.
Do not copy raw days into the profile, and do not write forward-looking views into the history.

`stock_profile.json` should stay **short and qualitative**. Prefer a clear sentence over a
half-filled structure. `unknown` is a legitimate value; an invented one is corruption.

Stock-specific sector role belongs **here**, not in `sectors.md`.

### What `trading_history.jsonl` is for

A price level on its own is trivia. A level with the reaction attached is tradeable. The point of
the history is to keep the two together.

What you get back from it:

1. **Peaks, lows, and pressure points** — where the stock has actually turned. These are the levels
   that matter today, and they exist nowhere else.
2. **What happened at each** — rejected cleanly, broke and held, or broke and failed back. Three
   very different futures from the same price.
3. **Whether moves stick** — does a big up-day hold or give it back? In A-shares that is the
   difference between chasing a move and fading it.
4. **Which kinds of news move it.** For example, a stock might barely react to broad industry policy
   announcements but jump sharply on its own contract wins. A handful of entries with `likely_cause`
   filled in is enough to see this. Record the conclusion in the profile's `news_filter` and
   `why_it_moves`; the history entries are the evidence for it.
5. **Whether it still behaves as the profile claims** — the profile's personality verdict is derived
   from these entries. When the stock changes character it shows here first, and that is the signal
   the profile has gone stale.

**Do not use it to infer what is normal.** Every entry is by definition an abnormal day, so it is a
biased sample. Judging typical turnover or average daily range from this file will be wrong — take
those from actual market data.

### History vs. the shared logs

Both are records kept in date order. They differ in scope:

- `trading_history.jsonl` covers **one stock's price action**: notable days, what happened at key
  levels, whether moves held. It answers questions like "what has this stock done around ¥18
  before?"
- The shared logs cover **the whole market and the system's own thinking**. They answer questions
  like "what did we think last Tuesday, and were we right?"

**Only things about days that are over go in the history.** Interpretation is allowed — the likely
cause, what happened at the level, whether it followed through. Anything about the future is not.

"Broke the March high on heavy volume and held" belongs in the history. "This is set up to run" is a
view about the future: log it in `prediction log` if it is specific enough to score, otherwise in
`daily market notes` as a `view` note (see `logs readme`).

### `trading_history.jsonl`

One JSON object per line, oldest first, one entry per notable day. It is append-only, under the
general rules in `logs readme`.

**Weight recent entries well above older ones** — behavior from many months ago is usually
irrelevant to how the stock trades today.

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique within this stock's file, e.g. `hist-20250617-001` |
| timestamp | string | When this was written, in Shanghai time |
| trading_date | string | The notable day, `YYYY-MM-DD` |
| event_types | array | One or more of: `limit_up`, `limit_down`, `gap`, `breakout`, `breakdown`, `reversal`, `turnover_spike`, `divergence`. If none fits, use `other` and describe the day in `note` |
| price_move | string | The day's move, e.g. `"+9.98%"` |
| level_context | string \| null | The price level the stock was testing that day, and what it did there — e.g. "reached the March high of ¥18.40, closed below it". `null` if no known level was in play |
| volume_note | string | How turnover compared with its own recent norm |
| sector_context | string | What the sector did that day — did it lead, follow, or diverge? |
| likely_cause | string | The catalyst, in a sentence, with its source and date where there is one. `unknown` is acceptable — a guessed cause will later be treated as fact |
| cause_basis | string | How the cause was established: `sourced` (a dated source, published before the move), `sector` (moved with its sector or theme), `inferred` (plausible, but no direct source), or `unknown` |
| follow_through | string | What the price did over the next day or two — held, faded, continued |
| note | string \| null | Anything else worth remembering |

**Does this day qualify?** Record a day if it tells you something about how this stock trades: how
it reacts at a price level, what kind of news moves it, or whether its big moves hold.

**Starting guide.** These days usually qualify:

- a move of 70% of the stock's daily limit or more (7% on the main board, 14% on ChiNext/STAR), or a
  limit-up / limit-down;
- turnover at least twice its average over the last 20 sessions;
- a break above or below a known level;
- a sharp divergence from its sector.

The `market` skill checks the first two, using the figures in `notable days`. The last two are yours to
judge.

These guides are not a gate, and will be tuned after real runs. Record a day that meets none of
them if you judge it notable, and say why in `note`. Skip a day that meets one but tells you nothing
about this stock — for example, a move that simply matched the whole market's.

**Write the entry at the next session's close.** `follow_through` cannot be known on the day itself,
and the file is append-only, so the entry waits until follow-through is visible. In A-shares, whether
a big move holds is mostly settled by the next session. On the notable day, the post-close run adds
it to `recent_activity` with `follow_through: pending`. At the next close it fills in
`follow_through` and writes the history entry.

## Creating a profile for a new stock

1. Create the folder using the bare code.
2. Copy the three templates in, keeping every field.
3. Fill what the research actually established; leave the rest `unknown`. Label starting
   hypotheses about what moves the stock `[research]` (see *Checking what moves the stock*).
4. Set `created_at` and the `last_updated` / `as_of` fields.
5. List what is still unfilled in `sections_needing_refresh`. Each file keeps its own list for its
   own sections.

Baseline creation is a research task in its own right. If a daily run cannot do it properly, create
the profile with what is known and flag the gaps — do not let a thin profile later be mistaken for
a researched one.

## Staleness

Two independent triggers. Check **both**.

### 1. Time

| File | Default refresh |
|---|---|
| `financial_valuation_snapshot.json` | Each new 季报 / 半年报 / 年报; the valuation half re-checked monthly, or sooner after a large move |
| `stock_profile.json` | Claims about what moves it and how it trades: every weekend, by `weekly_reflection.md`. Key levels: by the post-close run when one breaks. The rest quarterly, or whenever the narrative changes |

`trading_history.jsonl` has no refresh cadence — it is append-only and never goes stale. Entries are
added when a notable day occurs, not on a schedule.

### 2. Events — standard triggers

These apply to **every** stock and do not need restating per file. Refresh regardless of date when:

- a new quarterly or annual report, or earnings guidance, is published;
- a major price rerating occurs;
- concept or theme exposure materially changes;
- a balance-sheet or shareholder risk event lands (减持, pledge, goodwill impairment, 问询函,
  ST warning);
- for market behavior specifically: a limit-up/limit-down day, a turnover jump well above norm, or
  a breakout/breakdown of a known level.

Each file's `refresh_triggers` list is for **exceptions only** — a trigger genuinely specific to
that stock ("reacts to 光伏 tariff announcements"). Do not copy the standard list into it.

### How triggers get checked

Nothing watches for triggers automatically. A trigger is only noticed when a run finds the news that
fires it and then compares that news with the stock's profile:

1. **Find the news.** Market and sector news comes from the macro and sector phases of the morning
   run. Company-specific news — reports, announcements, 减持 — has to be looked up for each tracked
   stock.
2. **Match it.** When a stock's profile is opened, check whether any news found today matches a
   standard trigger or one of the stock's own. If one does, refresh that section, or add it to
   `sections_needing_refresh`.

A stock that is never selected for review never reaches step 2. That is why the morning run must
select every stock whose sector or tags were touched by the day's news. It can do that
from `tracked_stocks.json` alone, without opening any profile.

If a file is stale and there is no time to refresh it, say the data is stale, add the section to
`sections_needing_refresh`, and do not present old figures as current.

## Update discipline

- Update only the section that changed. Do not regenerate a profile to tidy it.
- Update the matching `last_updated` / `as_of` field whenever content changes.
- When a heavy file changes, update its summary in `stock_profile.json` so the cover page does not
  contradict the file beneath it. For the financial snapshot, that means `financial_digest`:
  summary, valuation verdict, and the date the valuation was made.
- Append to `change_log` when a view materially changes, so the reasoning stays recoverable.

## Checking what moves the stock

`why_it_moves`, `news_filter`, and `how_it_trades` are hypotheses. Label each claim with where it
came from, so a guess is never mistaken for an established pattern:

- `[research]` — from what the company does, its 概念板块 (concept boards), or commentary. Used to
  seed a new profile. Treat it as a hypothesis until trading confirms it.
- `[observed: <dates>]` — supported by the `trading_history.jsonl` entries on those dates, e.g.
  `[observed: 2026-09-03, 2026-09-17, 2026-10-02] Jumps on its own contract announcements`. List the
  dates rather than a count, so every claim can be traced back to its entries.

- `[hunch: <date>]` — an idea of your own, written on that date. The days that gave you the idea do
  not support it. Only history entries after that date can turn it into `[observed]`.

`weekly_reflection.md` checks these claims every weekend, alongside `market notebook`:

1. Re-read the history entries added since the last check.
2. Group them by cause. Count only `cause_basis: sourced` entries as strong evidence.
3. Update `why_it_moves`, `news_filter`, and `how_it_trades`, with the new labels. Upgrade `[research]`
   and `[hunch]` claims the record supports. Remove claims it contradicts.
4. Note in `change_log` every claim added, upgraded, or removed, with its old wording and why. A
   removed claim then stays on record.

## Seeding history for a new stock

Populating a few months of notable days when a stock is first added is what makes the profile's
behavior verdicts possible at all — without it, "trading personality" is guesswork.

Get the price history from the `market` skill's `history` command. It lists the candidate days from the
last six months. Research the cause of each before writing it up, and skip any that tells you nothing
about the stock. The profile run writes these entries at once, since their follow-through is already
known.

**If the history cannot be fetched**, say so and
leave `trading_history.jsonl` empty rather than reconstructing it from memory. An invented history
would then be used to derive a personality verdict, which would be used to make predictions — a
fabrication at the base of that chain corrupts everything above it.
<!-- READ-CHECK: RC-PROFILES-R6L8 -->
