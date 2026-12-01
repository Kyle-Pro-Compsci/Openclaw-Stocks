# Post-Close Results

Run name: post_close

## Purpose

Record what happened in today's session, and score the predictions that are due. It runs once on
each trading day at about 15:30 Shanghai time, after the 15:00 close. If the gateway was down, it may
instead run later as a catch-up.

It keeps the record that the other runs depend on:

* `morning_research.md` and `morning_analysis.md` read it to know how the last session closed, and
  which stocks moved unusually.
* `weekly_reflection.md` reads the scored outcomes and the daily figures to judge the week.

It also keeps the daily parts of `market state` current: each index's swings, the episodes, the
consensus, and the working hypothesis.

## Scope

This program records and scores. It does not:

* research news, or update `sectors.md` — the morning run does that;
* make calls about what the market will do, or log predictions or views — `morning_analysis.md` does
  that. Its only view is the working hypothesis in `market state`: a reading of what phase the market
  is in, which is never scored;
* change a trend in `market state` — that needs weekly closes, so the weekend run does it;
* draw lessons, write to `learned research lessons`, or propose changes to any program. All
  self-improvement happens at the weekend, in `weekly_reflection.md`. One day is too little evidence
  to learn from.

龙虎榜 data and evening announcements come out after this run. The next morning's research picks up
announcements; 龙虎榜 is not collected for now.

## Where the rules live

This program sets the order of work only.

| Step | Rules |
|---|---|
| Which days have a session | `market calendar` (its `_note` explains it) |
| The figures to record, and their format | `logs readme` → *market_closes.jsonl* |
| Scoring: verdicts, one outcome per prediction | `logs readme` → *market_outcomes.jsonl* |
| What `active` and `passive` mean, and the format of `upcoming_events` (the stocks themselves are in `tracked stocks`) | `tracked stocks readme` |
| Notable days, `recent_activity`, key levels, history entries | `stock profiles readme` |
| Which indices to record (the indices themselves are in `tracked indices`) | `market state readme` → *Which indices* |
| Swings, episodes, consensus, working hypothesis, state stamp | `market state readme` |
| Sources | `source guide` |

Read each readme before writing to its file (see `AGENTS.md`).

## Run notes

Keep a `run notes` file following `runs readme`. This run's file is `post_close/<YYYY-MM-DD>.md`,
using the date of the session it covers.

Collect in Phases 1–6 and record everything in `run notes`. Write to the shared files only in
Phase 7.

## Phase 0: Setup

1. **Find the session this run covers.** Read `market calendar`. If today is a trading day and it is
   after 15:00 Shanghai time, the session is today's. Otherwise it is the most recent trading day
   before today: this is a catch-up run.
2. **Stop if the session is already recorded.** Read the last few entries of `market closes`. If the
   session already has an entry, reply with one line, "Operation complete: nothing new to record.",
   and stop. This is what happens when the job fires on a market holiday. Any predictions still due
   are picked up by the next run.
3. **Create the `run notes` file**, following `runs readme`. Read `tracked stocks`, `tracked indices`,
   `market state`, and `logs readme`.
4. **List the predictions due for scoring.** Read the last two weeks of `prediction log` and
   `market outcomes`; older predictions have all been settled (see *market_outcomes.jsonl* in
   `logs readme`). A prediction is due if its `check_date` is on or before this session and it has no
   outcome yet. Write each one to `run notes` with only its `id`, target, `horizon`, `check_date`,
   `predicted_move`, and `what_to_check_later`. Leave out the thesis and evidence for now (see
   Phase 4).
5. **Note any earlier sessions that have no entry** in `market closes`, for example after the gateway
   was down for several days. Record only the session from step 1, and list the missing ones in the
   report.
6. **Check that the morning run happened:** does `run notes` have `morning/<session date>.md`? If
   not, say so in the report.

## Phase 1: The market close

Collect, for this session, with a source for each figure:

* **Main indices** — every index in `tracked indices`: open, high, low, close, and % change. Add
  any other index a prediction or a tracked stock needs, such as 北证50.
* **The whole market** — total turnover (沪深两市成交额), advancers and decliners, limit-up and
  limit-down counts.
* **Sectors** — the % change of every sector that has an entry in `sectors`, and the day's three
  strongest and three weakest sectors. Name the sector index you used, since providers group
  sectors differently.

**Use closing figures only.** Check that each figure is from after the 15:00 close, not an intraday
reading. If a figure cannot be found, record it as missing. Never estimate one.

Append the figures to `run notes`, copied exactly as the source gives them.

## Phase 2: Tracked stocks

For every `active` and `passive` stock in `tracked stocks`, collect the open, high, low, close,
% change, turnover, and turnover rate (换手率). Compare each stock with its sector and with 上证指数.

Then, for each stock:

1. **Is today a notable day?** Use the guide in `stock profiles readme` → *Does this day qualify?*.
2. **Did it break a known level?** Read the stock's `stock_profile.json` and compare the close with
   `how_it_trades.key_levels`.
3. **For a `passive` stock: is anything unusual?** That means a notable day, or turnover well above
   its recent sessions in `market closes`. If so, the next morning run must look at it.

Record in `run notes`, one line per stock. For a stock with nothing notable, the figures are
enough.

## Phase 3: Why the market moved

This phase comes after the figures, so that more of the day's market wraps (收评) are out by the
time you search.

Use at most two searches, for the wraps, from sources rated in `source guide`. The securities
newspapers are a good start. Read wraps from at least two different outlets, since Phase 6 needs two
for the consensus. Record:

* the main causes of the market's move, and any news that broke during the session;
* why the strongest and weakest sectors moved, where the wrap says;
* how each wrap describes the phase of the market, quoted exactly, such as 超跌反弹 or 震荡, with the
  outlet. If a wrap does not say, note that;
* for each wrap, its outlet, and the date and time it was published.

Label each cause:

* **sourced** — a dated source names it as a cause;
* **inferred** — your own reading, which no source states.

Wraps are written after the close and often fit a story to the move. News published before the move
is stronger evidence than an explanation written afterwards. If the wraps disagree, record both
explanations. If no wrap is out yet, say so; the causes are then all `inferred`. Append the causes,
with their labels and sources, to `run notes`.

## Phase 4: Score predictions

For each prediction listed in Phase 0:

1. **Get the figures its `what_to_check_later` asks for**, for its `check_date`. Many will already be
   in `run notes` from Phases 1 and 2.
2. **Set the `verdict` from those figures alone**, before reading the prediction's thesis. Compare
   the figures with exactly what the prediction said. Do not reinterpret it, and do not give credit
   for being nearly right.
3. **Then read the thesis and judge `thesis_held`.** Did the market move for the reason the
   prediction gave? Compare it with the causes from Phase 3. If those causes are only `inferred`,
   `unclear` is usually the honest answer. A `hit` whose reasoning did not play out is a lucky hit, and the weekly
   reflection needs to see that.
4. **If a figure cannot be found:**
   * if the prediction's `check_date` is this session, leave it open and say so in `run notes`. The
     next post-close run tries again;
   * if its `check_date` is earlier, this was the last try: mark it `unscoreable` and say why.

Record each result in `run notes`: the figures, their sources, the verdict, and `thesis_held`.

## Phase 5: Notable days and follow-through

A notable day is recorded in two steps, because whether a big move holds only shows on the next
session (`stock profiles readme`).

**This phase writes nothing to the shared files.** Each item below is a write candidate, noted in
`run notes` with the stock, the file, the field, and the new value. Phase 7 writes them.

1. **Earlier notable days.** For each `active` and `passive` stock, look at its profile's
   `recent_activity`. Wherever `follow_through` is `pending` for an earlier session, decide what
   this session showed: did the move hold, fade, or continue? Note a write candidate to fill in
   `follow_through`, and a candidate for the stock's `trading_history.jsonl` entry for that day,
   now complete. Build the entry from:
   * that day's `recent_activity` line — the move, the cause and how it was established, and any
     level it broke;
   * that day's `market closes` entry — its turnover compared with earlier sessions, and how its
     sector did;
   * `daily market notes` about the stock since that day — this morning's research may have found
     the cause, for example in an evening announcement. If so, use that cause.
2. **Today's notable days.** For each notable day from Phase 2, note a write candidate for a
   `recent_activity` line with `follow_through: pending`.
3. **Broken levels.** If a stock closed through a known level, note two candidates:
   * update `key_levels` in `stock_profile.json`, with today's date as `as_of`. The broken level
     changes side: broken resistance becomes support, and broken support becomes resistance. Set
     the other side to `unknown` unless a dated source gives a level. Never invent one;
   * mention the break in today's `recent_activity` line, for example "+8.2%, closed above the ¥18.40
     resistance". Tomorrow's run copies it into the history entry's `level_context`.

## Phase 6: Market state

This phase comes after scoring, so that no reading of the market colours the verdicts. Read
`market state readme`. Like Phase 5, it writes nothing yet: note each change as a write candidate in
`run notes`, with the section and the new value.

1. **Swings.** For each index with a row in `market state`, work out today's level from this session
   and the last nine sessions in `market closes`, using the guides in `tracked indices`. Note a
   candidate where the level changed.
2. **Episodes.** For each open episode, has its *Ends when* been met, or has the market stopped
   reacting to it for about a week? If so, note a candidate to end it. Then check whether today
   starts a new one: an event that is dated and sourced, with a reaction in today's figures that
   meets the readme's guide. This morning's run may have flagged an event to check: look in today's
   `daily market notes` for an `open_question` about a possible episode.
3. **Trend.** Do today's figures suggest a trend is wrong, for example a break far outside its
   recent range? If so, note a candidate to set *Possible trend change*. Do not change the trend.
4. **Consensus.** From the wraps in Phase 3, note a candidate for the whole *Consensus* section,
   following the readme. If fewer than two outlets had a wrap out by now, note no candidate: the
   section stays as it is, and today's `market closes` entry records `not found`.
5. **Working hypothesis.** Write one or two sentences on what you think is going on now, in your own
   words, as a candidate to replace the current one.
6. **State stamp.** If any candidate above changes a trend, a swings level, an episode, or the
   consensus, note a candidate for the new stamp.

## Phase 7: Write

1. **Read `run notes` in full.** Work from it, not from memory.
2. **Read each destination's readme** if you have not already done so in this run.
3. **Before each write, check it is not already there.** A run that stopped partway may have
   written some of these already. Skip an outcome for a prediction that already has one, a summary
   note for a session that already has one, a history entry for a date that is already in the
   file, and a line in *Changes* in `market state` that is already there.
4. **Write, in this order:**
   1. **`market outcomes`** — one entry for each prediction scored in Phase 4.
   2. **`daily market notes`** — one `type: summary`, `kind: observation` note: how the market
      closed, why (each cause labelled sourced or inferred), and how each watched sector did, in a
      few sentences. Then one note with an `open_question` for each move the next morning run should
      look into: a `passive` stock that moved unusually, or a stock or sector that broke from its
      pattern. If today showed something about how the market behaves that is worth keeping, add a
      `notebook:` note for the weekend run.
   3. **stock profiles** — the `recent_activity`, `follow_through`, and `key_levels` candidates from
      Phase 5, as listed in `run notes`. Update only those fields.
   4. **`trading_history.jsonl`** — the completed entries from Phase 5, as listed in `run notes`.
   5. **`tracked stocks`** — remove every `upcoming_events` entry dated on or before this session.
   6. **`market state`** — the candidates from Phase 6, with `edit`, one section at a time. Add a
      line to *Changes* for each change the readme says needs one.
   7. **`market closes`, last** — one entry for this session, with every figure from Phases 1
      and 2, and the swings levels, consensus, and working hypothesis from Phase 6. Missing
      figures go in its `gaps` list.

   `market closes` goes last because it marks the session as done. If the run stops before
   writing it, the next run redoes the session, and step 3 stops anything being written twice.
5. **Record in `run notes`** what you wrote, and anything you could not write.

## Phase 8: Report

Send a short report to the Feishu group. People may be waiting on it, so keep it brief.

Open with 2–3 lines: how the market closed, and today's score.

1. **The close** — the main indices, turnover, the market's breadth, and why it moved (sourced or
   inferred).
2. **Scorecard** — each prediction scored, in one line: what it said, what happened, and its
   verdict. Give the count of hits, partials, misses, and unscoreables. Mark any `hit` where
   `thesis_held` was `no` as a lucky hit.
3. **Sectors** — how each watched sector did, and the day's strongest and weakest.
4. **Stocks** — notable days, levels broken, and any `passive` stock flagged for the morning.
5. **Market state** — any change to swings or episodes, a *Possible trend change* if one was set,
   what commentators called the phase, and the working hypothesis, labelled as a hypothesis.
6. **Gaps** — missing figures, predictions left open, sessions missing from `market closes`, and
   whether this morning's run happened.

Do not draw lessons or suggest changes. That is the weekend's job.

At the end, list every token from the `## Read-checks` section of `run notes` (see
`research_playbook.md` → *Read-check tokens*). Then say whether you saw a compaction summary during
the run (yes / no).

<!-- READ-CHECK: RC-POSTCLOSE-J5S8 -->
