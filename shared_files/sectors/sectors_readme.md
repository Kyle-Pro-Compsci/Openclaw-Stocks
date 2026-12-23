# Sectors File Guide

<!-- READ-CHECK: RC-SECRDME-TOP-T8B3 -->

## Purpose

`sectors.md` stores compact, trading-relevant sector context so the Researcher can understand how broad sector movement may affect stocks within that sector. It should provide information about the current status of the sector and predictions as to how it may move next.

The goal is to track:

* whether a sector/theme is heating up, hot, cooling, exhausted, ignored, or reactivating;
* what is currently driving the sector: policy, macro news, overseas spillover, earnings, liquidity, speculation, supply-chain events, commodities, geopolitics, or narrative hype;
* whether the move is broad and healthy, leader-led, follower-led, narrow, speculative, or weak;
* what evidence supports or weakens the current sector view;
* what signs suggest the sector is strengthening, weakening, rotating, or ending;
* what kinds of news matter for this sector;
* what kinds of headlines should be ignored unless confirmed;
* how sector-level movement should shape expectations for stocks inside the sector.

This file is not a daily news dump. Daily events belong in `daily_market_notes.jsonl`.

`sectors.md` should store the current sector baseline, heat status, narrative, movement quality, evidence for/against the current view, and watch points.

## Relationship to other files

* Use `daily_market_notes.jsonl` for daily market events and one-day observations.
* Use `sectors.md` for sector baseline, current heat status, current sector view, move quality, and sector-level watch points.
* Use stock profiles for stock-specific relevance, stock-specific sector role, and whether a stock is a leader, follower, proxy, or real beneficiary.
* Use `prediction_log.jsonl` for specific falsifiable forecasts.

## Update rules

Update `sectors.md` only when the sector-level picture changes.

Update when one of these changes:

1. Sector heat status.
2. Current sector view.
3. Main driver.
4. Move quality.
5. Evidence supporting or weakening the current view.
6. Important watch points.
7. Important policy, macro, geopolitical, commodity, or overseas-spillover sensitivity.
8. A new sector/theme becomes relevant to current market research.

Examples of how world events might affect their relevant sectors:
- Oil/shipping risk rises due to Middle East escalation → update 航运 / 石油 / 黄金 if relevant.
- U.S. export-control news affects semiconductors → update 半导体.
- Japan market spillover becomes relevant to A-share risk appetite → update broad market / export-sensitive sectors if represented.

Do not update `sectors.md` for:

* routine headlines;
* weak rumors;
* repeated unchanged information;
* isolated company news with no sector-level implication;
* minor price movement that does not change the sector view.


If the information is useful but does not change the sector baseline, write it to `daily_market_notes.jsonl` instead.

## Adding a new sector

A sector gets an entry through one of three routes:

1. **User priority** — it is named in `user research priorities`. Always gets an entry.
2. **Watchlist** — a stock in `tracked stocks` belongs to it. Create the entry when the stock is
   added, or in the next run.
3. **Market** — the sector is moving or in the news, and either:
   - it has come up on two runs within a few days. The first time, add a `daily market notes` entry
     with the subject `candidate sector: <name>`, so that the next run can see it; or
   - at least two independent credible sources (grade B or better in `source guide`) report it as
     hot.

A single day's headline is not enough on its own.

A new entry may start thin: fill what the research established, and leave the rest `TODO`. Choose its
price board straight away (see *Field guidance*).

## Sector names

A sector's official name is its heading in `sectors.md`: **the Chinese name only**, such as `半导体`.
Never add an English name. Write that exact name wherever a sector is named — `tracked stocks`, the
logs, and stock profiles — so that the same sector always matches.

Before using a new name, check that `sectors.md` does not already have the sector under another one.
Keep sectors that can move in opposite directions apart: 石油 and 航运 are two entries, because high
oil prices are a cost for shippers.

## Inactive sectors

Never delete an entry. When a sector has gone cold and is not linked to a user priority or a tracked
stock, set `Status: inactive` and leave the rest as it was. Its `Last reviewed` date shows how old
the information is if the sector is ever revisited. Set it back to `active` when it qualifies again.

## LLM reasoning rule

When using `sectors.md`, the Researcher should not mechanically trust the existing sector label.

For each relevant sector, ask:

1. Is the current sector view still accurate?
2. Does new information support the current view?
3. Does new information weaken or complicate the current view?
4. Is the sector becoming hotter, colder, broader, narrower, more speculative, or more fundamentally supported?
5. Does the sector deserve more, less, or the same amount of attention today?

Only update the sector entry when the answer changes the sector-level view.

## Sector entry format

Each sector should use this structure:

```markdown
## <板块或主题名称>

### Current sector state
- Status: active
- Price board:
- Current view:
- Heat status:
- Stage:
- Main driver:
- Move quality:
- Near-term expectation:
- Confidence:
- Last reviewed:

### Why this sector moves
-
-
-

### Evidence supporting current view
- (YYYY/MM/DD + Evidence)
-
-

### Evidence against or weakening current view
- (YYYY/MM/DD + Evidence)
-
-

### Watch points
-
-
-


```

## Field guidance

The labelled fields below use fixed vocabularies, so sectors can be compared over time. If no label
fits well, pick the closest and explain the difference in *Current view*.

### Status

`active` or `inactive`. See *Inactive sectors*.

### Price board

The 东方财富 (Eastmoney) board whose figures stand for this sector after each close. Write its name and
code: `- Price board: 半导体 (BK1036)`.

If an active entry has no board yet, or the last `market closes` entry says Eastmoney no longer has it,
the next morning run chooses one. List the candidates with the `market` skill's `board` command, then
choose one that passes these checks:

1. **Same meaning.** Its name covers what this entry covers: not one small part of it, and not
   something much wider.
2. **It holds the sector's tracked stocks**, which the command shows. If one is missing, either the
   board is too narrow or that stock is filed under the wrong sector. Find out which.
3. **At least 10 stocks**, so that one stock cannot move it alone.

Industry boards and concept boards (概念) are both fine. If two pass, take the one that holds more of the
tracked stocks. If none passes, write `none fits`, with the date.

Keep the board once it is chosen, since changing it breaks the comparison with earlier sessions. When you
choose or change one, give the board and the reason in that run's operations message, so the user can
object.

### Heat status

Use one of these when possible:

* `ignored`
* `warming`
* `hot`
* `cooling`
* `exhausted`
* `reactivating`
* `unclear`

This should describe current trading relevance, not long-term industry importance.

### Stage

Use one of these when possible:

* `early`
* `middle`
* `late`
* `post-hype`
* `unclear`

This helps avoid treating a crowded mature theme the same as an emerging one.

### Main driver

Use concise labels such as:

* `policy`
* `macro`
* `earnings`
* `overseas spillover`
* `liquidity`
* `geopolitics`
* `commodity price`
* `supply-chain event`
* `theme speculation`
* `company announcements`
* `unclear`

Multiple drivers are allowed, but avoid listing everything.

### Move quality

Use one of these when possible:

* `broad`
* `leader-led`
* `follower-led`
* `speculative`
* `weak`
* `mixed`
* `unclear`

This matters because a sector can be hot but low-quality. A move led by strong core names is different from a move led only by weak followers.

### Current view

The current view should be a thesis about the sector’s present market condition.

Good examples:

* “Semiconductors remain hot, but leadership quality matters. The move is strongest when policy support and overseas AI hardware strength align.”
* “Gold-related names are mainly risk-aversion trades. They should be watched when geopolitical risk, USD weakness, or real-rate expectations shift.”
* “Shipping is event-sensitive rather than structurally hot. Moves need confirmation from freight rates, route disruption, or oil/shipping news.”

Avoid generic statements like:

* “This sector is important.”
* “Pay attention to news.”
* “The sector may rise or fall.”

### Evidence supporting current view

Use this for observed evidence that makes the current view more credible.

Examples:

* Sector leaders are outperforming.
* Turnover is expanding.
* Overseas linked stocks are strong.
* Official policy supports the theme.
* Earnings, orders, or industry data support the narrative.
* The sector remains strong despite a weak broad market.

### Evidence against or weakening current view

Use this for observed evidence that makes the current view less reliable.

Examples:

* Leaders lag while low-quality followers rise.
* The sector opens strong but fades intraday.
* Turnover dries up during rebounds.
* Companies clarify limited exposure.
* Earnings or orders fail to support the market story.
* Money rotates into another theme.

### Watch points

Use this for things to monitor.

Examples:

* leader stocks versus followers;
* turnover expansion or contraction;
* intraday fades;
* sector index strength versus broad market;
* policy/news flow;
* overseas spillover;
* earnings or order confirmation;
* signs of theme exhaustion.

### Review triggers

This section is optional.

Use it only for concrete conditions that would force the sector view to be reviewed. Do not fill it with generic statements.

Good examples:

* “Review if sector leaders lag for multiple sessions while low-quality followers dominate.”
* “Review if official policy contradicts current support expectations.”
* “Review if companies clarify limited exposure to the current theme.”
* “Review if turnover contracts during attempted rebounds.”

If there are no concrete triggers, write:

```markdown
### Review triggers
- None specific yet.
```

## Writing style

Write for trading relevance.

Prefer:

* concise bullets;
* current market interpretation;
* observed evidence;
* clear uncertainty labels;
* practical watch points.

Avoid:

* long essays;
* generic industry descriptions;
* individual stock details;
* copying headlines without interpretation;
* repeating unchanged content;
* pretending weak evidence is strong.

Unknown fields may be left as `unknown`, `unclear`, or `TODO`.

## Bloat control

`sectors.md` should stay compact enough for routine research.

To control bloat:

* Keep each sector entry short.
* Replace stale bullets instead of endlessly appending.
* Put daily observations in `daily_market_notes.jsonl`.
* Do not include stock-specific details.
* Do not add sectors that are not relevant to user priorities, tracked sectors, or current market movement.

## Update discipline

Before editing `sectors.md`, ask:

1. Is this a sector-level change or just a daily event?
2. Does it change the current sector view?
3. Does it change heat status, driver, move quality, or watch points?
4. Is the evidence strong enough to preserve in the sector baseline?
5. Would this be better stored in `daily_market_notes.jsonl`?

Only edit `sectors.md` when it is a durable sector update.

<!-- READ-CHECK: RC-SECRDME-END-W5J1 -->
