# Tune the Starting Guides

Run name: tuning

## Purpose

Check whether each **Starting guide** still works, using what has happened since it was set, and
propose changes for the user to approve. A starting guide is a threshold written before there was any
evidence, such as how far an index must move for its swings to be `turbulent`, or which days count
as notable for a stock.

It runs once a month, at the weekend after `weekly_reflection.md`, or whenever the user asks.

## Scope

This program only proposes. It does not:

* change any readme or `tracked indices`. A proposal takes effect only when the user approves it and
  asks for it to be applied;
* relabel anything in `market state` or in stock profiles under the old or the new guides;
* review methods or lessons. That is `weekly_reflection.md`'s job.

## Where the rules live

| What | Where |
|---|---|
| Each guide, and what it is for | the readme that holds it, marked **Starting guide** |
| Per-index figures for the swings guide | `tracked indices`, described in `market state readme` |
| The figures to test against | `market closes`, described in `logs readme` |
| What changed in the market state, and when | *Changes* in `market state` |

## Run notes

Keep a `run notes` file following `runs readme`. This run's file is `tuning/<YYYY-MM-DD>.md`. It is
the only file this program writes, apart from its `run status` entry at the end.

## Phase 0: Setup

1. **Run the gate** (the `gate` skill, `--run tuning`). If its first line is not `GO`, end the run as
   `research_playbook.md` → *Operations message* says, with the outcome `stopped` and the gate's
   reason, and stop. Otherwise create the `run notes` file, following `runs readme`, and add the
   gate's facts to it first.
2. **Find every starting guide.** Use `exec` to search the readmes in `shared_files` for the words
   `Starting guide`. List each one in `run notes`: the file, the section, and what it decides.
3. **Find when each guide last changed**, from `git log` on its file through `exec`. For the swings
   guide, check `tracked indices` too, since its figures live there. If that is not possible, use the
   date of the first `market closes` entry, and say so.

## Phase 1: Check each guide

For each guide, use the sessions in `market closes` since it last changed, read with the `logs`
skill's `recent --since`. Read `tracked indices`, `market state`, and any readme the guide needs.

1. **Count the sessions.** With fewer than 20, write "too early", and look only for a clear failure.
2. **How often did it fire?** For example: how often each swings level changed, how many episodes were
   opened, how many days counted as notable. A label that flips every few days is too sensitive. One
   that never changed through a violent stretch is too loose.
3. **Where did it clearly get it wrong?** Give dates and exact figures: an index labelled `calm` in a
   week with a 4% day, an episode the market ignored, a notable day that said nothing about the stock.
4. **Compare with how commentators described the same days**, from the consensus in `market closes`.
   This is a check, not proof: they can be wrong too.

Record the findings for each guide in `run notes`.

## Phase 2: Propose

For each guide, decide one of:

* **keep**, which should be the usual answer;
* **too early** to judge;
* **change**, from what to what.

A change must meet all of these:

* it fixes a failure seen more than once. Never change a guide to fix a single case;
* it is checked against every session available, not only the ones that showed the problem. Count
  how many past labels it would change, and give two or three examples;
* it is one change per guide per run.

The danger is adjusting a guide until past labels look right. A good change makes the guide simpler
or clearer, not more precise.

Record each decision and its evidence in `run notes`.

## Phase 3: Write

Nothing is written outside `run notes` until the `run status` entry at the end. Check that `run
notes` holds every decision from Phase 2, with its evidence.

## Phase 4: Report

Send a short report to the user's channel (`TOOLS.md`), not the team group: the proposals are for
the user to approve.

1. **Proposed changes:** for each one, the guide, what it says now, the proposed change, the evidence,
   and how many past labels it would change. Ask the user to approve or reject each one.
2. **Kept, and too early:** one line each.
3. **Gaps:** guides that could not be checked, and why.

Then end the run as `research_playbook.md` → *Operations message* says. Build its `Read-checks:`
line from the `Read-check:` lines in `run notes`.

<!-- READ-CHECK: RC-TUNING-F3H8 -->
