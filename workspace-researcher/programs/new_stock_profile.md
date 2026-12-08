# New Stock Profile

Run name: profile

## Purpose

Research **one stock** and write its full profile. The input is a stock name or code.

Use it when:

* the user asks to look into a stock, or to add one to the watchlist;
* a stock in `tracked stocks` has no profile, or has a thin profile that a daily run created and
  marked incomplete.

One stock per run. For several stocks, run this once per stock, each in its own session if
possible, so the research on one stock does not crowd out the next.

This program has no time limit and is not part of the morning run.

## Scope

This program researches a stock and writes its profile. It does not form views or predictions, and
writes nothing to the logs.

## Where the rules live

This program sets the order of work only. How to do each step is already written in the files
below. Follow them; do not invent a different method for this run.

| Step | Rules |
|---|---|
| Creating the profile | `stock profiles readme` → *Creating a profile for a new stock*, *Seeding history for a new stock*, and *Checking what moves the stock* (the `[research]` label) |
| What each profile field means | the `_note` fields in the three templates in `stock_profiles/_templates/` |
| The stock's sector entry | `sectors readme` → *Adding a new sector* (route 2: watchlist), the entry format, and the label vocabularies |
| Adding to the watchlist, upcoming events | `tracked stocks readme` |
| Sources | `source guide` |
| Research method | `research_playbook.md` → *Stock research*, *Financial and valuation research*, *Sector research* |

Read each readme before writing to its file (see `AGENTS.md`).

## Run notes

Keep a `run notes` file following `runs readme`. This run's file is
`profile/<YYYY-MM-DD>_<bare code>.md`.

Research in Phases 1–3 and record the findings in `run notes`. Write the stock's files only in
Phase 4, once the research is finished.

## Phase 0: Identify the stock

1. Find the exact code, exchange, and current name (股票简称) for the request. If the request
   matches more than one stock, stop and ask which one was meant.
2. Run the gate (the `gate` skill, `--run profile --stock <bare code>`). If its first line is not
   `GO`, end the run as `research_playbook.md` → *Operations message* says, with the outcome
   `stopped` and the gate's reason, and stop. Otherwise create the `run notes` file, and add the
   gate's facts to it first.
3. Read `tracked stocks`. Note whether the stock is already listed.
4. Check whether the stock's profile folder exists (folder naming is in `stock profiles readme`):
   * **No folder** — this run creates a new profile.
   * **Folder exists** — this run fills the gaps, it does not rebuild. Work only on what each
     file's `sections_needing_refresh` lists, and fields still `unknown`. Never regenerate the
     whole profile.

Write the plan to `run notes`: the stock, new profile or filling gaps, and which sections.

## Phase 1: The company and its sector

Establish, with sources:

* what the company does, and where its revenue comes from;
* which sector and themes the market actually trades it under (概念板块) — often different from
  what the company does;
* whether it is a real beneficiary of those themes or a proxy/concept stock;
* its role in its sector — leader, follower, and so on;
* red flags.

Label each claim about what moves the stock `[research]`: it is a starting hypothesis until trading
confirms it.

Then check `sectors`: does the stock's sector have an entry? If not, research the sector enough to
start one (route 2), naming it as `sectors readme` → *Sector names* says. If the entry has `TODO`
fields, note what this research established for them.

## Phase 2: Financials and valuation

From the latest periodic report (季报 / 半年报 / 年报), fill the financial snapshot: financial
quality, the evidence for the business claims from Phase 1, and the valuation. Say which report the
figures come from.

## Phase 3: Trading behaviour and upcoming events

1. **Trading history** — seed it only if the price history is genuinely retrievable (see *Seeding
   history for a new stock*). If it is not, leave the file empty and say so. Without history, the
   trading personality stays `unknown`.
2. **Key levels** — only from actual price data. Otherwise `unknown`.
3. **Current narrative** — the story the market is telling about this stock now, and what would
   confirm or contradict it.
4. **Upcoming events** — search for company announcements (巨潮资讯 / cninfo is the primary source).
   Note any dated future event: an earnings date, a 解禁 (lock-up expiry), a shareholder meeting.

## Phase 4: Write

1. Read `run notes` in full. Work from it, not from memory.
2. Read each readme before writing to its file. Then write:
   * **`tracked stocks`** — add the stock if it is not listed, with `tracking: active` unless the
     request said otherwise. Place it under its sector's exact name in `sectors`. Add its
     `upcoming_events`.
   * **The profile** — the three files for a new stock, or only the filled sections for an existing
     one. Update each file's `sections_needing_refresh` to list what is still missing.
   * **`sectors`** — the new entry, or the `TODO` fields filled.
3. Record in `run notes` what was written.

## Phase 5: Report

Reply where the request came from — in the session, or in Feishu if it was asked there:

1. What the company is, in two or three lines.
2. Which profile sections are well filled, and which are still gaps.
3. Whether trading history was seeded, and if not, why.
4. The sector entry — created, filled, or already complete.
5. Whether the stock was added to `tracked stocks`, and with which `tracking` value.
6. Blocked sources and anything that could not be verified.

Then end the run as `research_playbook.md` → *Operations message* says. Build its `Read-checks:`
line from the `Read-check:` lines in `run notes`.

<!-- READ-CHECK: RC-NEWSTOCK-G2W8 -->
