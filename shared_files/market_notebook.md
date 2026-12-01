# Market Notebook

The researcher's own hypotheses about how this market works: what moves it, who moves it, and how
things connect. Written by the agent at the weekend, in its own words.

<!-- ===== PROTECTED HEADER: do not edit or rewrite these rules. Change only the sections after the header. ===== -->

## What this file is

These are **hypotheses, not facts and not rules**. A hypothesis may be wrong. It is worth writing down
if it is interesting, specific enough to argue with, and could change how you read the market.

| File | Holds |
|---|---|
| `learned research lessons` | Tested rules about how to research and analyse |
| `sectors` | The current state of each sector |
| `market state` | Which phase the whole market is in now |
| stock profiles | One stock each |
| `market background` | What published work says. Read-only, and never counted as our own evidence |
| `notebook evidence` | The dated evidence for and against each entry here. Append-only |
| **This file** | Your own sense of how the market behaves, built up over time |

**Here, or in a stock's profile?** Ask whether the idea still means anything without that stock:

* No: it belongs in that stock's profile. "This stock ignores policy headlines but jumps on its own
  orders."
* Yes: it belongs here, even if it names a stock. "When Nvidia gaps up, A-share optical-module stocks
  open high and fade."

Ideas can move between the two. The same claim showing up in several profiles is probably an idea for
this file. An entry here that turns out to fit only one stock belongs in its profile.

## What can go in here

Anything about how the market works. These are prompts, **not limits**; add kinds of your own:

* **Cause and effect** — does A affect B? Through what, how fast, and does it fade? A and B can be
  anything: an overseas stock and an A-share sector, a commodity and a theme, one sector and another.
* **The state** — what the government is doing in the market, through which tools, and what it might
  be aiming for. How does the market respond to its words compared with its actions?
* **The players** — what retail investors, 游资, quant funds, institutions, state buyers, and
  foreign money seem to be doing, and who is on the other side.
* **Stories** — which narrative the market is trading, why this one, and what would end it.
* **Reactions** — how the market responds to news of a certain kind, and when it ignores it.
* **Timing** — the shape of a day or a week, the days before a holiday, month end.
* **Moods** — how speculation builds, peaks, and collapses.
* **Absences** — what should have moved the market and did not.
* **Ourselves** — what kind of day this system tends to read badly.

## Entry format

Each entry stays under about 120 words. The evidence itself goes in `notebook evidence` (format in
`logs readme`), never here.

```markdown
### N-001 — <short title>
- Claim: <the hypothesis, in a sentence or two>
- Why: <the mechanism you think is behind it>
- Would change my mind: <what you would have to see>
- So what: <how it would change a call or where to look>
- Written: <date>
- State: <the state stamp from market state when written, copied exactly>
- Tags: <free choice>
- Status: hunch | developing | supported | retired <+ why, when it changes>
- Evidence: <n> for, <n> against
- Last checked: <date>
```

Number entries in order, and never reuse a number.

**Status:**

* `hunch` — an idea with little evidence yet. Most entries start here, and that is fine.
* `developing` — some evidence since it was written. Worth watching for.
* `supported` — it has held up several times since it was written, with few counter-examples.
* `retired` — contradicted, or no longer relevant. Say why in one line and keep it.

Some hypotheses are about things that repeat and can be counted ("big limit-up days fade by Friday").
Others explain a single situation and cannot be ("the authorities want a slow rise, not a fast one").
Both belong here. Judge the second kind by what it led you to expect, and whether that happened.

## Rules of evidence

* **What gave you the idea does not test it.** Record it in `notebook evidence` as `origin`. Only what
  happens *after* the entry was written counts as `for` or `against`.
* **Ask how often it happens anyway.** "The market rose after X" means little if it rises on most
  days.
* **Record misses as carefully as hits.** An entry with nothing `against` it after several weeks has
  probably not been checked hard enough.
* **Keep fact and guess apart.** What an official body announced is a fact, with a source and date.
  What it intends is your inference, and must read as one.

## How to use it

* An entry is a reason to look, not a reason to call. Never log a prediction on a `hunch` alone
  unless the aim is to test it.
* A prediction that rests on an entry carries the entry's tag (see `logs readme`), so the weekend can
  score the hypothesis.
* In a report, present an idea from here as interpretation, never as fact.

## How to change it

* Only `weekly_reflection.md` changes this file. Other runs flag ideas for it with a `notebook:` note
  (see `logs readme`).
* Use `edit`, never `write`, so the rest of the file is not lost.
* **Do not reword an entry.** Only `Status`, `Evidence`, `Last checked`, and `Tags` may change after it
  is written. To refine an idea, write a new entry that says which one it replaces, and retire the old
  one.
* Move a retired entry to *Retired entries* whole. Never delete one.
* Keep at most about 25 entries that are not retired. To merge overlapping ones, write one new entry
  and retire the others with "merged into N-0xx".
* An entry that has become a dependable rule about how to research or analyse can graduate to
  `learned research lessons`. Retire it here with "graduated to lessons".

<!-- READ-CHECK: RC-NOTEBOOK-Q8M1 -->

<!-- ===== END PROTECTED HEADER ===== -->

## The last few weeks

A few sentences per week, in your own words: what kind of week it was, what the market seemed to care
about, what surprised you. Newest first. Keep the last six; every week is also saved in full in
`weekly reflections`, so nothing is lost when one drops off here.

_(none yet)_

## Active entries

_(none yet)_

## Retired entries

_(none yet)_
