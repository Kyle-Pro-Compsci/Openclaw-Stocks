# Morning Research Run

Run name: morning

## Purpose
The daily morning run collects important developments since the last run, detects what changed, and updates cached research only when needed. It runs pre-open, and hands its findings to `morning_analysis.md` for the directional view.

The process starts wide and narrows, going from:

Global / macro -> Chinese market -> Sector and theme movement -> Tracked Stocks

This program should avoid generic market commentary. It should answer:

1. What changed since the last relevant scan?
2. Which geopolitical, macro, policy, sector, or company developments matter today?
3. Which tracked sectors/stocks are affected?
4. Does the new information change any sector view, stock profile, financial view, or monitoring rule?
5. What needs watching during the trading day?

## Scope: research, not analysis

This program **gathers and records**. It establishes what happened and what changed.

It does **not** form the directional view for the day. That is `morning_analysis.md`, which runs
immediately after this program in the same session, with this run's findings still in context.

The dividing line is the same one used elsewhere in this system: **settled vs. pending.** What has
already happened is research. What will happen is analysis.

So this program writes observations — `daily market notes` with `kind: observation`, sector updates,
profile updates. It does **not** write to `prediction log` or write `view` notes; those belong to the
analysis run.

**This program covers everything up to the start of today's session.** The A-share market has not
opened yet. "Last session" means the previous trading day. For any market that has not opened yet,
report its last session and say so — never report a value for a market that is not yet trading.
The Asian opens (KOSPI, Nikkei, both 08:00 Shanghai time) are checked later, at the start of
`morning_analysis.md`. Hong Kong opens at 09:30, after both reports.

## Output

This program sends one message: the **research report**, to the team group, at the end of Phase 6.
Do not send a message per phase. `morning_analysis.md` then sends a second report with the day's
view, and the run's one operations message.

Exception: when a human is running this interactively and asks to see the work, per-phase output is
fine.

## Where the rules live

This program sets the order of work only. The rules for writing to a file live in that file's
readme — read it before writing (see `AGENTS.md`). Research methodology is in
`research_playbook.md`.

## The run notes file

Keep a `run notes` file following `runs readme` — read it at the start of Phase 0. This run's file
is `morning/<YYYY-MM-DD>.md`. `morning_analysis.md` continues the same file.

What this program adds to the readme's rules:

- At the end of Phases 1–4, append that phase's section: the key findings the analysis will need,
  and each **write candidate** — what was found, the source name, date, and link, and where you
  think it belongs.
- **Write nothing else before Phase 5.** Phases 1–4 only note candidates.

Format:

```markdown
# Morning run 2026-10-15, started 07:30

## Phase 1 — Macro
### Findings
- Brent +5.2% overnight on reports of a tanker seizure near Hormuz (Reuters, 2026-10-15 03:10 CST, <link>)
### Write candidates
- [daily market notes] Brent +5.2% on Hormuz tanker reports — Reuters, 2026-10-15, <link>
```

## Phase 0: Setup and recent-state check

**Run the gate first** (the `gate` skill, `--run morning`). If its first line is not `GO`, end the run
as `research_playbook.md` → *Operations message* says, with the outcome `stopped` and the gate's
reason, and stop. Do not go on to `morning_analysis.md`.

Otherwise create today's `run notes` file (see *The run notes file* above), and add the gate's facts
to it first.

Read `learned research lessons`, `user research priorities`, and `market state`.

All three shape what the rest of the run looks for, so they come first. Lessons are weighted by
recency and by how closely the state they were learned in matches today's `market state` — the
lessons file's header explains how to apply them.

Then check recent log entries — enough to answer these, not exhaustively:

* What was already known yesterday or in the last run?
* Are there open predictions needing follow-up? Read the last two weeks of `prediction log` and
  `market outcomes`: a prediction is open if it has no outcome. Check its `what_to_check_later`.
* Are there unresolved `open_question` entries in recent `daily market notes` to pick up today?
* How did the last session close? Read the latest entry in `market closes`, written by the
  post-close run. If it has no entry for the last session, that run failed or was skipped: say so in
  the handoff and the operations message, and look up the last session's close yourself. (While the
  log is still empty, before the first post-close run, just look it up.)

Read logs with the `logs` skill's `recent` command, never with `read`: `read` starts at the top of
the file, and these logs grow indefinitely. Old entries are rarely relevant today.

## Phase 1: Wide macro / geopolitical / economic scan

Start with broad context before looking at individual stocks.

Check for current developments in:

* Major geopolitical events
* U.S. market movement and overnight global risk sentiment
* U.S. rates, dollar, commodities, oil, gold, and major index moves
* China macro, policy, liquidity, regulators, official economic data
* Hong Kong market and China ADR spillover when relevant
* User-priority themes, from the `user research priorities` read in Phase 0
* Any urgent event likely to affect A-share open, sector rotation, risk appetite, or policy expectations
* At least one other topic that you judge to be relevant. Use your own judgement.

Output of this phase should be a concise “morning context” summary:

* what changed;
* why it matters;
* affected markets;
* affected sectors/themes;
* confidence;
* source notes;
* uncertainties.

Do not turn weak rumors into facts. Label rumors, blocked sources, and source gaps clearly.

Append this summary, and a write candidate for each key development, to `run notes`.

## Phase 2: A-share market mood and sector/theme scan

Read `sectors`, `sectors readme`, and `tracked stocks`. Use the broad context to assess today's likely
A-share setup.

Check:

* **Market state** — take each index's trend and swings, and the open episodes, from `market state`.
  Do not judge them again here. Note in `run notes` if the overnight news fits them or strains them.
* **Today's mood** — what kind of day is likely: risk-on, risk-off, rebound, breakdown risk, etc.
* **Episodes** — does any overnight event look likely to start or end one? If so, note a write
  candidate for a `daily market notes` observation about the event, with its source, and an
  `open_question` asking whether today's reaction starts or ends an episode. Mention it in the
  report. The post-close run decides once the market has reacted.
* Index relevance: the indices in `market state`, plus 北证50 if relevant.
* Sector and theme heat.
* Whether current hot sectors overlap with tracked industries/stocks.
* Whether current events confirm or contradict existing sector views.
* Whether any sector/theme deserves follow-up chained searches.

### Per sector: is it already tracked?

**If the sector already has an entry in `sectors.md`:**

1. Read its current entry.
2. Do not trust the existing label mechanically. Ask the review questions from `sectors readme`:
   is the current view still accurate; does new information support, weaken, or complicate it; is
   the sector getting hotter, colder, broader, narrower, more speculative, or more fundamentally
   supported; does it deserve more, less, or the same attention today?
3. If the answers change the sector-level view → write candidate for `sectors`.
4. If today's information is real but does not change the sector view → write candidate for
   `daily market notes`.
5. If nothing changed → no candidate. An unchanged sector needs no write.

**If the entry still has `TODO` fields**, filling any that today's research has already established
is a write candidate, even when nothing else changed. Do not search specifically to fill them — that
is the weekly run's job.

**If a sector is not in `sectors.md` but comes up today:** note it as a write candidate for a new
sector entry, with the reason it came up, and whether recent `daily market notes` already have a
`candidate sector:` entry for it. Phase 5 decides whether it qualifies, using `sectors readme` →
*Adding a new sector*. Research it today only as far as the rest of the run needs.

**If an `active` or `passive` stock's sector in `tracked stocks` has no entry:** note a write candidate
for a new entry (the watchlist route in `sectors readme`).

### Classification

For each important sector/theme, give:

* `heat_status`, `stage`, `driver`, and `move_quality`, using the labels in `sectors readme` → *Field
  guidance*. If no label fits well, pick the closest and explain the difference in one line.
* `view_change`: no change / supported / weakened / changed / unclear — **and why**, in one line
* `follow_up_needed`: yes/no and why

If `heat_status` differs from the current entry, say why in one line.

`view_change` and `follow_up_needed` are working labels for this run — they go in `run notes`, not in
`sectors.md`.

**Do not record which tracked stocks belong to a sector in `sectors.md`.** Stock-specific sector
role belongs in that stock's profile. Note the overlap in `run notes` for Phase 3 instead.

Append this phase's findings, classifications, and write candidates to `run notes`. For each sector
reviewed, also record its current view **as it stands before any update today** (one line: current
view, heat status, last reviewed). `morning_analysis.md` uses these as its prior positions.

## Phase 3: Tracked stock selection

Each stock's `tracking` value in `tracked stocks` decides how it is handled (see `tracked stocks readme`):

* `active` — always selected, and always gets the announcement check below.
* `passive` — selected only if it matches one of criteria 2–6 below. Check each passive stock's
  previous session for an unusual move or volume: use the post-close run's `open_question` flags
  and the last session's entry in `market closes`, and if those are missing, a quick check where data
  allows. Anything unusual selects it
  (criterion 3), and it gets a mention in both reports.
* `off` — never selected.

**Announcement check.** For each `active` stock, search for company announcements since the last run
(巨潮资讯 / cninfo is the primary source). For `passive` stocks, rely on news already found in
Phases 1–2. If you find a dated future event — an earnings date, a 解禁 (lock-up expiry), a
shareholder meeting — note a write candidate for that stock's `upcoming_events`.

Select stocks for review when they match one or more of:

1. `tracking: active`.
2. Stocks whose sector or tags were touched by Phase 1 or Phase 2.
3. Stocks with direct news, announcements, or abnormal price/volume behavior, or with an
   `upcoming_events` date today or in the next two trading days.
4. Stocks connected to active user research priorities.
5. Stocks with open predictions or `open_question` notes requiring follow-up.
6. Stocks whose cached profile is stale on time (see `stock profiles readme`).

For each selected stock, note in `run notes` which criterion selected it, in one line.

**Selection matters more than it looks: a stock that is not selected is not checked at all**, no
matter what happened to it. Criterion 2 is what prevents that, and it works from
`tracked_stocks.json` alone (which carries the sector and tags) without opening any profile.

Do not analyse every stock in full when nothing changed. For a checked but unaffected stock, "no
material new information found" is a complete and acceptable result.

## Phase 4: Stock profile/cache check

Each stock's cache is three files in `shared_files/stock_profiles/<bare 6-digit code>/`. See
`stock profiles readme` for the layout, folder naming, and staleness rules.

For each selected stock:

1. Check whether the stock's folder exists.
2. **If it does not**, this stock has never been researched. Building a full profile is a task in
   its own right (`new_stock_profile.md`) — do not attempt one mid-run. Note a write candidate for a
   thin profile built from what today's research established, with the gaps listed for
   `sections_needing_refresh`, and say in the handoff that the stock needs a `new_stock_profile.md`
   run. Mark a thin profile clearly as incomplete, so it is not later relied on as a full one.
3. **If it does**, read `stock_profile.json` first. It is the cover page, and it is deliberately
   short. Its `recent_activity` lists the last few notable trading days, and its `financial_digest`
   carries the current valuation verdict and its date.
4. **If its `sections_needing_refresh` lists anything** that today's research has already
   established, note a write candidate to fill it and remove it from the list. The exceptions are
   `key_levels` and `recent_activity`, which only the post-close run writes. This applies to
   `stock_profile.json` only. Do not open the heavier files or search just to fill a gap — that is
   the weekly run's job.
5. Use the profile to decide whether either heavier file is needed. Usually neither is.

**Open `financial_valuation_snapshot.json` only when:**

* financial quality, earnings, revenue, margins, cash flow, or balance sheet matters;
* new information claims the business is improving or deteriorating;
* the narrative depends on whether the company is a real beneficiary or only a proxy/concept stock;
* valuation, price level, rerating, or whether a move is justified matters;
* the price has moved sharply.

**Open `trading_history.jsonl` only when:**

* a price level is in play — a prior high, low, or pressure point;
* you need to know whether a move like today's has stuck before;
* the stock's behavior looks out of character and the profile's personality verdict needs checking
  against the record.

Weight recent entries well above older ones. Do not use the history to infer what is *normal* for
the stock — every entry in it is by definition an abnormal day.

The profile's `news_filter` decides whether today's news is worth reacting to at all. Check it
before doing deeper work on a stock.

Append each stock's findings and write candidates to `run notes`. For a stock with nothing new, one
line saying so is enough. For each stock, also record its narrative **as it stands before any update
today** (one line: `current_narrative.story`, its status, last reviewed). `morning_analysis.md` uses
these as its prior positions.

## Chained follow-up searches

Can trigger during any phase. Rules and the search budget are in `research_playbook.md` →
*Chained Follow-Up Searches*. Do not chase every interesting thread.

## Phase 5: Decide and write

Purpose: write each new, lasting finding **once**, to the right file. Until now nothing has been
written except `run notes`. Logs are append-only, so a duplicate or a premature entry written here
stays forever.

1. **Read `run notes` in full.** Work from it, not from memory.
2. **List the write candidates** from Phases 1–4.
3. **Merge duplicates.** One `daily market notes` entry per event. A sector or profile update records
   a change to a current view, not the event itself, so it can sit alongside that note.
4. **Drop what changes nothing** — the default; on most days, most candidates. For each, ask:
   - Is it new, or was it already known?
   - Does it change a current view — sector heat, driver, move quality, a stock's narrative, news
     filter, financials, valuation, or how it trades?
   - Is it lasting enough for `sectors.md` or a profile, or only a daily observation?

   Keep any `notebook:` note (see `logs readme`), and any note flagging a possible episode, even if
   it changes nothing today. If a new sector
   does not qualify for an entry yet, write a `candidate sector:` note instead of dropping it.
5. **Write the rest.** Read each destination's readme first if you have not already this run.
   Update only the section that changed — never regenerate a file to tidy it. Destinations:
   - `daily market notes` — `kind: observation`. Set `open_question` when the note leaves a specific
     thread a later run could resolve.
   - `sectors` — including new entries, if they qualify under `sectors readme` → *Adding a new
     sector*.
   - stock profiles — including new profiles, and the `financial_digest`.
   - `tracked stocks` — `upcoming_events`.
6. **Record in `run notes`** what you wrote, and anything flagged but not written (for example, a
   needed refresh there was no time for).

Do not write `recent_activity`, `key_levels`, or `trading_history.jsonl`. Today has not traded yet,
and `post_close_results.md` records notable days after the close.

**Do not write to `prediction log`, and do not write `view` notes, in this program.** Both belong to
`morning_analysis.md` — this run records what happened, not what will happen.

## Phase 6: Hand off and send the research report

Write the handoff as the final section of `run notes`, under `## Handoff`. `morning_analysis.md`
reads it before forming any view, so it must stand on its own:

1. Morning macro/geopolitical context — what changed and why it matters.
2. Market state and today's mood (from Phase 2), and any event that may start or end an episode.
3. Sector/theme findings, with the classifications from Phase 2.
4. Tracked stocks checked, and what was found for each — every `active` stock, plus any `passive`
   stock that was selected today.
5. File updates made, and any flagged as needed but not done.
6. Open questions carried in from Phase 0, and whether today resolved them.
7. Source gaps, blocked sources, and anything that could not be verified.

**Cover what did not change, too.** Every user priority, every sector reviewed, and every stock
checked gets at least one line — "Gold flat (+0.1%), consistent with the current view" or "no
material news for 688776". Steadiness is information: it tells the analysis which views still hold.
What Phase 5 drops is the *file write*, not the finding.

Keep facts separate from interpretation throughout. The analysis run needs to know what is
established versus what is inferred — if that line is blurred here, the stance built on it will
inherit the error.

If nothing material changed, say so plainly, with a short read of the steady picture. A quiet
morning is a finding, not a failure.

Then **send the research report**, built from the handoff. It is the morning news digest for the
trading team: what happened overnight and this morning, what it means for A-shares, what changed
and what held steady, and what could not be verified. It contains no directional calls — those come
in the analysis report.

Open the report with a 3–5 line summary of what matters most this morning, then give the detail.

Save the full report text in `run notes` under `## Research report`, then send it to the team group
(`TOOLS.md`). If you cannot
send a message partway through a run, write "Research report not sent: <reason>" under that
heading and carry on. `morning_analysis.md` will send it at the end.

<!-- READ-CHECK: RC-MORNING-N4T7 -->
