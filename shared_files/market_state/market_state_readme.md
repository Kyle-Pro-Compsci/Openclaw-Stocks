# Market State Guide

Rules for writing `market state` and `tracked indices`. Read this before changing either file.

## What the file is for

The market moves at several speeds at once. A falling trend can last many months, while a violent
week inside it comes and goes. So the state is split into parts that change at different speeds. Each
part needs its own kind of evidence before it changes:

| Part | Changes over | Change it only on |
|---|---|---|
| **Trend**: the direction of each index | months | weekly closes over about six months. Never on one session's figures |
| **Swings**: how violently each index is moving | days to weeks | the last five to ten sessions in `market closes` |
| **Episodes**: periods driven by one named event | days to weeks | a dated, sourced event, and a reaction visible in `market closes` |
| **Consensus**: how commentators describe the phase | a session | at least two named, dated commentators |
| **Weekly view**: the researcher's own read | a week | the whole week's evidence, at the weekly review |
| **Working hypothesis**: the researcher's thinking now | a session | your own reading of the latest session |

Background on how long phases last, and how hard turning points are to see: `market background` →
*Market phases*.

**Keep the three views apart.** The trend and swings come from prices. The consensus comes from what
others write. The weekly view and the working hypothesis are the researcher's own. Never change a
trend because commentators say so. Record the consensus even when the prices disagree.

**Where the history is kept:**

* a change to a trend, a swings level, an episode, or the weekly view: one line in *Changes*, at the
  end of the file;
* each session's swings levels, consensus, and working hypothesis: that session's entry in
  `market closes`, so the three views can be compared later;
* each week's weekly view, weekly consensus, and state stamp: that week's entry in
  `weekly reflections`.

## Which indices

`tracked indices` lists the indices recorded after each close. Each one with `in_market_state: true`
gets a row in the *Indices* table. Change the list only when the user asks. When an index is added,
give it a row with every value `unclear`; when one is removed, delete its row and record that in
*Changes*.

Fields: `name` and `code` (with the exchange suffix, since index and stock codes overlap: `000001.SH`
is 上证指数, `000001.SZ` is a bank); `in_market_state`; and `swings`, that index's starting guides for
the swings level, or `null` if it has no row.

## Trend

For each index:

* **Trend:** `rising`, `falling`, `range-bound (震荡)`, or `unclear`.
* **Move now:** `with the trend`, or `counter-move`: a rally inside a falling trend, or a pullback
  inside a rising one. A new trend usually starts as a counter-move that keeps going, so watch these.
* **Driver:** what is behind the trend, in a few words, such as earnings, policy, liquidity, or a
  theme.
* **Would signal a change:** written when the trend is set, before the evidence arrives.
* **Since:** the turning point the trend started from: its date and the index's close that day, such
  as `2026-09-24, 3050.2`. The 20% rule below is measured from this close.

**Starting guide** for judging a trend, to be tuned after real runs:

* Judge from weekly closes over about six months.
* `rising`: higher highs and higher lows. `falling`: lower highs and lower lows. `range-bound`:
  neither, staying within a band for at least three months. `unclear`: mixed, or too little data.
* Change a trend only when its *Would signal a change* conditions are met, or the index has moved 20%
  or more from its last turning point.

Take the figures from `market closes`. Where it does not go back far enough, use dated index history
from a source rated in `source guide`, and say which.

**Possible trend change.** A run that sees only the latest sessions may not change a trend. If the
figures suggest one is wrong, it sets *Possible trend change* to the index, the date, and what it saw.
The next weekly review decides, then resets it to `none`.

## Swings

For each index: `calm`, `normal`, or `turbulent`, judged against that index's own figures in
`tracked indices`, since some indices naturally move more than others.

**Starting guide**, until a script does this calculation:

* `turbulent`: in the last five sessions, at least two where the index moved `turbulent_move_pct` or
  more, in either direction.
* `calm`: in the last ten sessions, none where it moved `calm_move_pct` or more.
* `normal`: anything else.

Set it each session, and copy it into that session's `market closes` entry. While `market closes` has
fewer than ten sessions, take the missing daily moves from dated index history, as for the trend, and
say which source you used.

## Episodes

An episode is a period driven by one named event: for example, Jensen Huang leaving Nvidia on 12
November 2026 and returning on 23 November. Many start overseas. The trend may not change at all
during one.

**Starting guide** for opening one. Both must be true:

* the event is dated and sourced;
* the closing figures show the A-share reaction: a tracked index moving 2% or more in a session, or a
  sector in `sectors` moving 5% or more.

Keep at most three open. If a fourth seems needed, one of the others is probably over.

```markdown
### E-001 — <short name>
- Started: <date>: <the event, with its source>
- Reaction: <what moved, with figures from market closes>
- Ends when: <written when it is opened>
```

Number episodes in order, and never reuse a number. End an episode when its *Ends when* is met, or
when the market has stopped reacting to it for about a week. Then move it to *Past episodes* as one
line: number, name, start and end dates, and why it ended.

If the market starts reacting to an ended episode's event again, open a new episode under the same
guide, and name it as a follow-up, such as `E-004 — Huang exit, part 2 (follows E-003)`.

## Consensus

How market commentators describe the phase, summarised by you, with the evidence underneath:

* **Their words:** the term most of them use, in the original language, such as 超跌反弹, 震荡磨底, or
  慢牛.
* **Agreement:** `most agree`, `split`, or `not found`.
* **Summary:** two or three sentences, as your reading of what they say: where they agree, where they
  split, and how the tone has changed.
* **Evidence:** two or three short quotes, each with its source and date.
* **Updated:** the date.

Rules:

* Use at least two named, dated sources rated in `source guide`. A Kimi answer only points to
  sources; it is not one.
* **With fewer than two, leave the section as it is.** Its *Updated* date shows how old it is. Record
  `not found` for that session in `market closes`, or for that week in `weekly reflections`. Never
  replace a sourced consensus with `not found`.
* Every claim in the summary must trace back to a quote underneath it.
* Never use stronger words than the sources do. "The rebound may continue" must not become "a new
  bull market".

Each session, update it from that day's market wraps (收评). Once a week, also use a weekly round-up of
broker strategists' views, such as a 十大券商策略 summary.

## The researcher's view

Your own read of the market, which may differ from both the numbers and the consensus. This is where
the system can see something the others miss, so take a position.

**Weekly view**, set at the weekly review:

* the phase, in your own words;
* why, with the evidence;
* where you differ from the numbers and from the consensus, and why;
* what would prove you wrong.

**Working hypothesis:** one or two sentences on what you think is going on now. Replace it each
session; it may contradict the last one. Each one is kept in that session's `market closes` entry.

## State stamp

One line that sums up the state. It is copied into each new lesson in `learned research lessons` and
each new entry in `market notebook`, so a later reader knows the conditions it came from. Whenever you
change a trend, a swings level, an episode, or the consensus, update the stamp too.

`<date>: <index> <trend>/<swings>, … ; episodes: <names, or none>; consensus: <their words>`

For example: `2026-11-25: 上证 falling/turbulent, 创业板 falling/turbulent, 科创50 falling/turbulent; episodes: Huang exit; consensus: 超跌反弹`.

## How to change it

* Use `edit`, never `write`, so the rest of the file is not lost.
* Never change the header at the top of `market state`.
* Every change except the consensus and the working hypothesis adds one line to *Changes*: the date,
  what changed, from what to what, and why. Never edit or remove a line there.
* The first values are set once, with the user, before the first morning run. Until then every part
  reads `unclear` or `none`.

The **Starting guide** rules above are reviewed by `tune_guides.md`. Change them only when the user
approves a change.

<!-- READ-CHECK: RC-STATERDME-K9D2 -->
