# OpenClaw JSONL Log Format Guide

This file documents the format and rules for all append-only logs in `shared_files/logs/`.

---

## General Rules

1. Each `.jsonl` file is **one valid JSON object per line**.
2. **Add entries only with the `logs` skill**, which fills in `id` and `timestamp`. Never change an
   entry that is already there; a correction is a new entry, as each log below describes.
3. **`timestamp` is Shanghai time**, when the entry was written: `YYYY-MM-DDTHH:MM:SS+08:00`.
4. **`trading_date` is the A-share session the entry is about**, as `YYYY-MM-DD`. For a run before the
   open, that is today's session, not the previous one. If today has no session (a weekend or a
   holiday), use the next session for anything looking ahead, and the last session for anything
   looking back.
5. **Every entry has a unique `id`:** `<prefix>-<YYYYMMDD>-<NNN>`, using the entry's `trading_date`.
6. Optional fields may be `null` if unknown.
7. Linking between logs (predictions → outcomes) uses the field `linked_prediction_id`, carrying
   the `id` of the prediction being evaluated.

---

## prediction_log.jsonl

Each line is one prediction, about any target type. Broader calls that cannot be scored are `view`
notes in `daily market notes`.

A prediction can only be logged before its session opens at 09:15, and only one per target and
horizon each session. The `logs` skill refuses anything else.

**Purpose**

After a stock market prediction is made, it is recorded here to be reviewed later, so the focus is on context, reasoning, and result.

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique identifier, e.g. `pred-20250617-001` |
| timestamp | string | When this was written, in Shanghai time |
| trading_date | string | The session the prediction starts from |
| check_date | string | The trading date it can be scored on. For `open`, `morning_session`, and `full_day`, this is the same as `trading_date`. For `weekly`, it is the last session of that week |
| target_type | string | What is being predicted: `stock`, `sector`, `theme`, or `index`. There is deliberately no `market` value — express a broad call against a specific index so it stays scoreable |
| target_code | string \| null | Stock code (e.g. `"600519"`) or index code. `null` for a sector/theme with no code |
| target_name | string | Human-readable target, e.g. `"贵州茅台"`, `"半导体"`, `"上证指数"`. For a sector, its exact name in `sectors` |
| horizon | string | One of: `open`, `morning_session`, `full_day`, `weekly` |
| context | string | News and financial context behind the prediction |
| thesis | string | Reasoning — why this outcome follows from the context |
| evidence | array | Specific observations supporting the thesis, each with its source |
| predicted_move | string | Up/down/neutral, outperform/underperform, or a numeric change |
| confidence | number | The chance that this will be scored a `hit`, in steps of 0.1, from 0.1 to 0.9. How to set it is in `research_playbook.md` → *Prediction quality*. Never changed afterwards |
| alternatives | array | The other ways it could turn out, each with its chance, e.g. `["in line with 上证指数 (0.2)", "underperforms (0.2)"]`. With `confidence`, they add up to 1 |
| invalidation | string | Condition that would prove the prediction wrong |
| what_to_check_later | string | The exact figure or comparison that settles this, so that scoring needs no judgment about what was meant |
| self_directed | boolean | `true` if this came from the agent's own initiative rather than a prescribed program step |
| tags | array | Optional list of tags, e.g., `["macro", "earnings"]`. A prediction that rests on a `market notebook` entry carries that entry's number as a tag, e.g. `"notebook:N-004"` |

`target_type` + `target_code` + `target_name` replace the older `stock_code`/`stock_name` pair, so
that a sector or index prediction no longer has to be written as `"stock_code": "SECTOR"`.

**A prediction is open until it has an outcome** in `market outcomes`. It is due for scoring once its
`check_date` has arrived.

**Example:**

```json
{
  "id": "pred-20250617-001",
  "timestamp": "2025-06-17T08:42:00+08:00",
  "trading_date": "2025-06-17",
  "check_date": "2025-06-17",
  "target_type": "sector",
  "target_code": null,
  "target_name": "半导体",
  "horizon": "morning_session",
  "context": "Overnight US semi rally on AI capex beat",
  "thesis": "China semi names follow US momentum; opens stronger than broad market",
  "evidence": [
    "SOX +3.1% overnight (Bloomberg, 2025-06-17)",
    "SMIC ADR +4.2% (Reuters, 2025-06-17)"
  ],
  "predicted_move": "outperform",
  "confidence": 0.6,
  "alternatives": ["in line with 上证指数 (0.2)", "underperforms 上证指数 (0.2)"],
  "invalidation": "fails to outperform by midday or negative policy/news catalyst appears",
  "what_to_check_later": "半导体 sector index vs 上证指数 at 11:30 close; whether turnover expanded",
  "self_directed": false,
  "tags": ["macro", "sector"]
}
```

---

## market_outcomes.jsonl

Each line is the scored result of one prediction. Every outcome links to a prediction. General notes
on how the market went belong in `daily market notes`.

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique identifier, e.g. `out-20250617-001` |
| timestamp | string | When this was written, in Shanghai time |
| trading_date | string | The session the result comes from: the prediction's `check_date` |
| target_type | string | Matches the prediction: `stock`, `sector`, `theme`, or `index` |
| target_code | string \| null | Stock or index code; `null` for a sector/theme with no code |
| target_name | string | Human-readable target |
| horizon | string | Matches the prediction's horizon |
| actual_move | string | What happened, with the exact figures the prediction's `what_to_check_later` asked for |
| verdict | string | One of: `hit`, `partial`, `miss`, `unscoreable` (see below) |
| thesis_held | string | Whether the prediction's reasoning played out: `yes`, `no`, or `unclear`. Ask: did the cause it named really operate, and push the way it said? Judged separately from `verdict`. A `miss` can still be `yes`: the cause pushed as expected, but too late, too weakly, or against something stronger |
| linked_prediction_id | string | `id` of the prediction this outcome scores |
| sources | array | Where each figure came from, with its date |
| notes | string \| null | What happened, and any reason for the verdict. Required for `partial` and `unscoreable` |

**Verdicts:**

- `hit` — the prediction was met as stated.
- `partial` — only for a prediction with two or more parts, when some were met and some were not. A
  near miss on a single threshold is a `miss`.
- `miss` — the prediction was not met.
- `unscoreable` — the figure could not be found, or the prediction turned out too vague to settle.
  Say which in `notes`. These still count: a run of them means the predictions or the data need
  fixing.

**Every prediction is settled within one session of its `check_date`.** If the figure is missing on
the `check_date`, the next post-close run tries once more, then marks it `unscoreable`. So any
prediction more than two weeks old already has an outcome, and only recent entries need reading to
find open ones.

**One outcome per prediction.** Check for an existing outcome before writing one. To correct a wrong
outcome, append a new one with the same `linked_prediction_id` and say what it corrects in `notes`.
The latest entry stands.

**Example:**

```json
{
  "id": "out-20250617-001",
  "timestamp": "2025-06-17T15:41:00+08:00",
  "trading_date": "2025-06-17",
  "target_type": "sector",
  "target_code": null,
  "target_name": "半导体",
  "horizon": "morning_session",
  "actual_move": "半导体 index +1.8% at the 11:30 close, 上证指数 +0.4%; turnover up on the previous session",
  "verdict": "hit",
  "thesis_held": "yes",
  "linked_prediction_id": "pred-20250617-001",
  "sources": ["东方财富, 2025-06-17"],
  "notes": null
}
```

---

## daily_market_notes.jsonl

Each line represents a daily macro, news, or sector observation. Used for the daily pre-market scan and end-of-day summary.

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique identifier, e.g. `note-20250617-001` |
| timestamp | string | When this was written, in Shanghai time |
| trading_date | string | The session this note is about |
| type | string | One of: "macro", "sector", "stock", "policy", "sentiment", "summary" |
| kind | string | `observation` — what happened or was found, including your reading of it. `view` — what you think will happen, when it is too broad to score as a prediction. Runs that record what happened write observations; `morning_analysis.md` writes views |
| subject | string | Topic or ticker, e.g., "US futures", "半导体", "600519". Start it with `notebook:` for an idea about how the market behaves that the weekend run should consider for `market notebook`, e.g. "notebook: policy headlines fading by midday". Start it with `candidate sector:` for a sector that came up but has no entry in `sectors` yet, e.g. "candidate sector: 机器人" (see `sectors readme` → *Adding a new sector*) |
| content | string | Concise observation or summary |
| sources | array | Optional list of source names/URLs |
| self_directed | boolean | `true` if this note came from the agent's own initiative rather than a prescribed program step |
| open_question | string \| null | What this note leaves unresolved — e.g. "confirm whether the order announcement is officially disclosed". `null` when the note is self-contained |
| linked_prediction_id | string \| null | Related prediction, if any |

**On `kind: view`:** a view is a judgment about the future that has no specific target, timeframe,
or threshold — "this semis rally feels late", "money seems to be rotating toward defensives". It
cannot be scored like a prediction, but it is still thinking worth keeping: `weekly_reflection.md`
can judge how views aged, and a view that keeps proving right should become a proper prediction.
If a view *can* be made specific enough to score, log it in `prediction log` instead.

**On `open_question`:** this is what makes the log a working queue rather than a write-only
archive. A thread raised on Monday cannot resurface on Tuesday unless it is marked. Phase 0 of the
morning run scans recent notes for open questions and folds them into what to investigate.

Use it only for a specific question a later run could actually answer. Most notes need none, and
marking everything defeats the purpose.

There is deliberately no `resolved` flag. Closing threads out requires bookkeeping the agent must
remember, and forgotten `open` markers would pile up silently. Open questions instead **age out** —
Phase 0 reads only recent notes, so a thread that stops mattering stops being picked up.

**If something needs to outlive that window, promote it out of the log**: into a logged prediction
with `what_to_check_later`, a watch point in `sectors.md`, or the `news_filter` of a stock profile.
The log is short-term memory, not a permanent to-do list.

Not to be confused with `follow_through` in a stock's `trading_history.jsonl`, which records what
the *price* did after a notable day.

**Example:**

```json
{
  "id": "note-20250617-001",
  "timestamp": "2025-06-17T08:15:00+08:00",
  "trading_date": "2025-06-17",
  "type": "macro",
  "kind": "observation",
  "subject": "US futures",
  "content": "S&P 500 futures +0.4% pre-market on tech earnings beat",
  "sources": ["Bloomberg"],
  "self_directed": false,
  "open_question": null,
  "linked_prediction_id": null
}
```

---

## market_closes.jsonl

One line per trading session: the closing figures for the market, the watched sectors, and every
tracked stock, plus that day's reading of the market state. `post_close_results.md` writes it.

It is the system's own record of prices, so later runs can see how things traded without searching
again. The morning runs read the last few sessions; `weekly_reflection.md` reads the week.

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique identifier, e.g. `close-20250617-001` |
| timestamp | string | When this was written, in Shanghai time |
| trading_date | string | The session these figures are from |
| indices | array | One object per index in `tracked indices`, plus any other the run needed: `{ "name", "code", "open", "high", "low", "close", "change_pct" }` |
| market | object | `{ "turnover_yi", "advancers", "decliners", "unchanged", "limit_up", "limit_down", "failed_limit_up", "highest_streak", "limit_up_by_industry" }`. `failed_limit_up` counts stocks that reached the limit but did not hold it (炸板). `highest_streak` is the longest run of daily limit-ups (连板高度). `limit_up_by_industry` lists each industry with at least two limit-ups, as `{ "industry", "count" }`, in 东方财富's names, which it sometimes cuts short |
| sectors | array | One object per active sector in `sectors.md`: `{ "name", "index_used", "change_pct", "advancers", "decliners", "note" }`. `index_used` is the sector's price board, with its code. `advancers` and `decliners` count the board's stocks |
| stocks | array | One object per `active` and `passive` stock: `{ "code", "name", "tracking", "open", "high", "low", "close", "change_pct", "turnover_yi", "turnover_rate", "notable" }` |
| market_state | object | The day's reading, as written to `market state`: `{ "swings", "consensus", "working_hypothesis" }`. `swings` maps each index with a row there to `calm`, `normal`, or `turbulent`. `consensus` is `{ "their_words", "agreement", "summary", "quotes" }`, with `quotes` as `[{ "source", "date", "quote" }]`. If fewer than two sources were found, `agreement` is `not found` and the other consensus fields are `null`. Kept here so the three views can be compared over time |
| sources | array | Where the figures came from, with dates |
| gaps | array | Each figure that could not be found. Empty if none |
| corrects | string \| null | Normally `null`. For a correction: the `id` of the entry it replaces, and why, e.g. `"close-20250617-001: wrong turnover figure"` |

**Values:**

- Every figure is a plain number, so it can be compared by a script. `market_state` is the only
  part that is text. Never include a unit or a sign
  like `%` in the value.
- `change_pct` is in percent, so `-1.23` means −1.23%.
- `turnover_yi` is the money traded (成交额) in 亿元. `1.12万亿` is `11200`, and `3.4亿` is `3.4`.
- `turnover_rate` is 换手率 in percent: shares traded as a share of tradable shares. Providers count
  tradable shares differently, so use the same provider every day and name it in `sources`.
- `notable` is `true` if the day qualifies as notable under `stock profiles readme`.
- A figure that could not be found is `null`, and is also listed in `gaps`. Never estimate one.

**One entry per session.** It is written last in the post-close run, so it also marks the session
as done. To correct an entry, append a new one with the same `trading_date`, and fill in
`corrects`. The latest entry stands.

**Example** (shortened to one item per list):

```json
{
  "id": "close-20250617-001",
  "timestamp": "2025-06-17T15:38:00+08:00",
  "trading_date": "2025-06-17",
  "indices": [{"name": "上证指数", "code": "000001.SH", "open": 3385.12, "high": 3408.9, "low": 3379.55, "close": 3401.48, "change_pct": 0.42}],
  "market": {"turnover_yi": 11200, "advancers": 3105, "decliners": 1987, "unchanged": 142, "limit_up": 68, "limit_down": 4, "failed_limit_up": 21, "highest_streak": 5, "limit_up_by_industry": [{"industry": "半导体", "count": 9}]},
  "sectors": [{"name": "半导体", "index_used": "东方财富 半导体 (BK1036)", "change_pct": 1.84, "advancers": 132, "decliners": 51, "note": "led by equipment names"}],
  "stocks": [{"code": "688776.SH", "name": "国光电气", "tracking": "active", "open": 61.2, "high": 63.4, "low": 60.95, "close": 63.05, "change_pct": 2.91, "turnover_yi": 3.4, "turnover_rate": 2.1, "notable": false}],
  "market_state": {"swings": {"上证指数": "normal"}, "consensus": {"their_words": "震荡", "agreement": "most agree", "summary": "Both wraps describe a market moving sideways, with turnover too low to start a rally.", "quotes": [{"source": "证券时报", "date": "2025-06-17", "quote": "<exact words from the wrap>"}, {"source": "第一财经", "date": "2025-06-17", "quote": "<exact words from the wrap>"}]}, "working_hypothesis": "Money is waiting for policy news before committing."},
  "sources": ["东方财富, 2025-06-17 15:35"],
  "gaps": [],
  "corrects": null
}
```

---

## notebook_evidence.jsonl

Each line is one piece of evidence about one `market notebook` entry. Only `weekly_reflection.md`
writes it.

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique identifier, e.g. `evid-20250617-001` |
| timestamp | string | When this was written, in Shanghai time |
| trading_date | string | The session the evidence is from |
| entry | string | The notebook entry, e.g. `N-004` |
| role | string | `origin` — what suggested the idea, which does not test it. `for` or `against` — from a session after the entry was written. `mixed` — it points both ways |
| what | string | What happened, in a sentence or two, with exact figures |
| linked_ids | array | Log entries it rests on, such as an outcome of a prediction carrying the entry's tag. Empty if none |
| sources | array | Sources, with dates. Empty if the linked entries already carry them |

One line per entry and event. Before adding one, check that the same entry does not already have a
line for that event.

---

## weekly_reflections.jsonl

Each line is the record of one weekly review, one entry per week. It is written last in
`weekly_reflection.md`, so it also marks the week as done.

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique identifier, e.g. `refl-20250620-001` |
| timestamp | string | When this was written, in Shanghai time |
| trading_date | string | The last session of the week under review |
| summary | string | Summary of what worked, what failed, or notable insights |
| week_story | string | The week in the agent's own words, in full, as written for `market notebook` |
| scorecard | object | `{ "hit", "partial", "miss", "unscoreable", "sound_hits", "lucky_hits", "unlucky_misses", "plain_misses", "thesis_unclear", "self_directed_hit", "self_directed_total" }`, all numbers, so weeks can be compared |
| main_reasons | array | Why calls went right or wrong, as `{ "reason", "prediction_ids" }`, using the reasons in `weekly_reflection.md` Phase 2 |
| recommendations | string | Suggested improvements for future research, and problems noticed in how the runs went |
| weekly_view | string | The researcher's weekly view, in full, as written to `market state` |
| weekly_consensus | object | The week's consensus from broker strategists, in the same shape as `consensus` in `market closes`. `agreement` is `not found` if no round-up was out |
| state_stamp | string | The state stamp from `market state` at the end of this run |
| linked_predictions | array | List of prediction IDs referenced |
| linked_outcomes | array | List of outcome IDs referenced |

---

## run_status.jsonl

One line per run, saying how it went. It is for the user, and for checks that run without the model,
such as a watchdog. It holds the outcome and pointers, not findings: those stay in `run notes` and
the reports.

Every run writes one at its end, after its reports and just before its operations message
(`research playbook` → *Operations message*), which carries the same content. A run that stops at its
own early check writes one too, with `outcome` `stopped`. A rerun writes its own entry.

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique identifier, e.g. `run-20250617-001` |
| timestamp | string | When this was written, at the end of the run, in Shanghai time |
| trading_date | string | The session the run is about, as in the general rules |
| run | string | The program's run name, from its `Run name:` line, e.g. `morning` |
| started | string | What started the run, in a few words: `scheduled`, `user request`, or `rerun` |
| outcome | string | `complete` — every phase done, nothing failed. `problems` — every phase done, but something in `problems` failed. `stopped` — the program's own early check ended the run, as it says to; this is normal. `incomplete` — the run could not finish every phase |
| last_phase | string | The last phase finished, as the program names it, e.g. `Phase 8: Report` |
| problems | array | One plain sentence each: what failed, where, and the exact error text. Failed tools, failed writes, `WARNING:` lines from the `logs` skill, sources the run needed that could not be opened, and anything done differently from the program, with the reason. Empty if none |
| writes | array | What was written, one short sentence each, e.g. `prediction log: pred-20250617-001 to -003`. Empty if none |
| sent | array | Each report, where it went, and whether sending failed, e.g. `analysis report: group, user's channel` |
| next_step | string \| null | What the user should do, if anything, e.g. `Rerun post_close_results.md for 2025-06-17: market closes was not written`. `null` if nothing |
| compacted | string | Whether the session was compacted: `yes`, `no`, or `unknown` |
| read_checks | array | The read-check tokens seen this run. Temporary: removed with the tokens |
| run_notes | string \| null | This run's file in `run notes`, e.g. `morning/2025-06-17.md`. `null` if the program keeps none |

**Example:**

```json
{"id": "run-20250617-002", "timestamp": "2025-06-17T15:52:00+08:00", "trading_date": "2025-06-17", "run": "post_close", "started": "scheduled", "outcome": "problems", "last_phase": "Phase 8: Report", "problems": ["The 第一财经 close wrap could not be opened: web_fetch returned 403. Causes rest on one wrap."], "writes": ["market outcomes: out-20250617-001 to -003", "market closes: close-20250617-001", "market state: below the header"], "sent": ["post-close report: group, user's channel"], "next_step": null, "compacted": "no", "read_checks": ["RC-AGENTS-R4W9", "RC-POSTCLOSE-J5S8"], "run_notes": "post_close/2025-06-17.md"}
```
<!-- READ-CHECK: RC-LOGS-H9V4 -->
