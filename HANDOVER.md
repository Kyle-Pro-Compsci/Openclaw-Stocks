# Handover — Claude Code maintenance session

Last updated 2026-11-06, for whoever picks up this repo next (a new Claude Code session, possibly on
a different workstation). This is a maintainer document: it is **not** a runtime instruction file
for the OpenClaw agents. Read `CLAUDE.md` first for the architecture; this file covers where the
work stands and how the user likes to work.

## How to start

1. Read `CLAUDE.md` (architecture, layering rule, conventions, unverified OpenClaw behavior).
2. Read this file in full — especially **Exactly where we stopped** below.
3. Read `workspace-researcher/research_design.md` → **Considered features** and **Open Review
   Items** — the running list of decisions and deferred questions, with dates.
4. Read `OPENCLAW_ENVIRONMENT.md` — what the live install actually is, checked on the workstation.
5. Check `git status` / `git log` — the user may have committed since this was written.

## How the user likes to work

These were saved as Claude memory on the old workstation; memory does not travel with the repo, so
they are copied here. Re-save them as memory on the new machine if you can.

- **Plain wording.** The previous maintainer session (Opus 5.0) wrote in compressed, aphoristic
  style the user found hard to follow. Write repo documents plainly, with an example where it helps.
  When reviewing, quote any unclear line and propose a concrete rewrite.
- **Always gloss numbered references.** Never write a bare "Item 7" or "R3" — add what it is in
  brackets, every time: "Item 7 (stop tracking agent-written data in git)".
- **Keep the user able to follow the whole system's logic.** Rewrite section by section, not line
  by line, and never change logic significantly without flagging it first.
- **The user reviews every edit** (manual permission mode). Make edits in readable, focused pieces.
  If the user rejects a batch, stop and ask — don't assume which parts they objected to.
- **Push back.** The user explicitly wants a second opinion and real design debate, not agreement.
- **`CLAUDE.md`, `claudetodo.txt`, and this file are tracked in git on purpose** during setup, even
  though they deploy into `~/.openclaw/` where the agent could read them. Don't push deployment
  changes unless the user raises it.
- **Independent review agents** have been useful: the user has approved spawning a subagent with
  the full context (goals, files, OpenClaw facts) to critique a design and trace a hypothetical run.
- Commit only when asked; leave pushing to the user.

## Exactly where we stopped (2026-11-05)

**Stage 1 is finished, uncommitted, and with the user to review:**

- **Run folders.** `run notes` files now live at `runs/<run name>/<YYYY-MM-DD>.md`
  (`runs_readme.md`). Every program has a `Run name:` line under its title; `morning_analysis.md`
  says it continues `morning_research.md`'s file. No `.gitkeep`: writing a file creates its folder
  (still to confirm on the workstation).
- **`new_stock_profile.md` is approved and wired in:** `AGENTS.md`, `morning_research.md` Phase 4
  step 2, and the `CLAUDE.md` file map, token registry, and first-run checklist.
- **`AGENTS.md` trimmed to about 11,400 characters.** The installed limit is 12,000, and above it the
  middle of the file is replaced by a digest. Only unused template text was removed: *First Run*,
  the heartbeat-vs-cron lists, *Make It Yours*, and *Related*.
- **`CLAUDE.md`:** new *Program file format* section (the agreed layout for all programs). The
  *Unverified* section is now *OpenClaw behavior*, which points to `OPENCLAW_ENVIRONMENT.md` and
  lists only what still needs a live test.
- **`research_design.md`:** new Item 18 (no append action), Item 19 (safety protocols), and Item 20
  (workstation setup).

**Next (user, 2026-11-06):** settle the baseline before drafting any skill, starting with Item 12
(run schedule) and Item 9 (log schema gaps).

**Waiting on the user:** the four questions on Item 19 (safety protocols): does the OpenClaw account
have admin rights, can that machine reach the whole internet, can it push to GitHub, and does the
Feishu group contain only people trusted to instruct the agent.

## Two machines

Claude Code runs on the user's **home PC**. OpenClaw runs on a separate **OpenClaw workstation** that
this session cannot reach, so everything known about that machine comes from
`OPENCLAW_ENVIRONMENT.md`. Name the machine every time.

**Python:** the home PC has none. Before writing the append skill or any other Python skill, stop and
ask the user to install it, so the code can really be tested (user, 2026-11-06). Match the OpenClaw
workstation's version, 3.14.

## Decisions on 2026-11-06

- **Update OpenClaw: yes.** It needs more than one command; see Item 20 (workstation setup), step 1.
- **Baseline before skills:** Item 12 (run schedule) and Item 9 (log schema gaps) come first.
- **Simplified Chinese is the final output language.** English for testing. Recorded in
  `research_design.md` → *Considered features*, to explore later.

## Decisions on 2026-11-03 → 11-05

- **Keep `morning_research.md` and `morning_analysis.md` as two files.** Most of the hand-off exists
  because of compaction and the two reports, not the split, so merging would save little.
- **No new "module" layer.** Reusable methods go in `research_playbook.md`; reusable whole tasks are
  their own program. Extractions happen during Stage 4 of the order below. The strongest case is
  *Forming calls* and *Prediction or view*, which the midday run will need and which overlap
  the playbook's *Taking a stance*.
- **Run names are a field in each program**, not a table. The duplicate check is a maintainer rule,
  at the time a program is written (`CLAUDE.md` → *Program file format*).
- **Trading history seeding waits for Item 13 (market-data skill).** No seeding from press reports.
- **Rewrites happen before the first run.** The user does not want to sort a rewrite's problems from
  a run's problems. This reverses an earlier suggestion to do Item 15 (full clarity rewrite) after it.
- **Memory flush stays on.** Extra files in `workspace-researcher/memory/` are fine.
- **Append by a small skill** (Item 18), if it works out.

## Decisions 2026-10-27 → 11-02

- **R6 (two reports vs. `AGENTS.md`) — done.** `AGENTS.md` describes both reports; the "don't paste
  full reports" rule now applies to chat answers only; program-requested Feishu reports need no
  permission. Each report opens with a 3–5 line summary. The research report is always saved in
  `run notes` under `## Research report`; if mid-run sending fails, the analysis sends it first.
  Reports stay full-length for now (condensing for Feishu is a considered feature).
- **The researcher sends reports to Feishu directly** for now. The supervisor (`workspace/`) is
  still the default template.
- **`AGENTS.md` is out of date** compared with the programs (user, 2026-10-27). Treat it as needing
  a full review pass. Spotted so far: the role section says "produce specific, falsifiable
  predictions", which predates the prediction-or-view split.
- **Multi-agent ideas** recorded in `research_design.md` → *Considered features*: first use case is
  the supervisor as dispatcher (answers Feishu questions, hands work to the researcher without
  interrupting scheduled runs, answers "help" with a command list — add a stock, switch
  active/passive, stop following, research a topic); a checker agent to keep tabs on; a trading
  agent separated for safety, only after a scored track record exists.
- **R7 (first run stalls on empty files) — done.** Gaps are filled gradually: morning Phase 2 fills
  `TODO` sector fields from today's findings; morning Phase 4 fills gaps listed in
  `stock_profile.json`'s `sections_needing_refresh` from today's findings only (no extra searches,
  no opening the heavier files). Weekly research Phases 3–4 actively research remaining gaps in
  both files. `stock_profiles_readme.md`: each file keeps its own `sections_needing_refresh` list.
- **First run plan.** No profiles are needed before it. A setup-only `baseline_setup.md` was drafted
  and **rejected**: it was an original program, not a test of real functions. Replaced by
  `new_stock_profile.md` — a reusable per-stock program, run once per stock (ideally its own
  session) before the first morning run, so that the first morning run is a normal, timeable day.
  Writing after each stock is fine there: one stock, no logs, research finished first.
- **Skills:** the research judgement stays a program; skills are for the mechanical parts
  (fetching price history and financials) — Item 13.
- **Item 17 (market state) added** to `research_design.md`: nothing stores the market's phase,
  narrative, or mood between runs. Proposed a `market_state.md` file like `sectors.md` for the whole
  market; separate phase (weeks–months), mood (daily), and driver.

### Independent review findings R1–R15 (2026-10-19) — status

| # | Finding | Status |
|---|---|---|
| R1 | Every call would land in `prediction log` | **Done** — the hybrid *Prediction or view* rule (Item 16) |
| R2 | "Prior positions" read after research overwrote them | **Done** — research records before-update views in `run notes` |
| R3 | Quiet-stock reads lacked data | **Done** — `tracking` tiers; every active stock is researched daily |
| R4 | Wording assumed the market had already traded | **Mostly done** — "up to the start of today's session" rule; Asian opens moved to analysis. Still open: `morning_research.md` Phase 5 says to record "today's move" in `recent_activity`, before the market has traded. Fix with Item 10 (when `trading_history.jsonl` is written) |
| R5 | Compaction can erase the program's own steps and read-check tokens | **Done** — re-read each phase's section; tokens written to `run notes` |
| R6 | Two reports conflict with `AGENTS.md`; mid-run sending unverified | **Done** (2026-10-27) — see above |
| R7 | First run stalls on empty files (`TODO` sectors, no profiles) | **Done** (2026-10-30) — gradual gap-filling, plus `new_stock_profile.md` |
| R8 | Analysis rules contradict on re-opening files | **Mostly done** — Phase 0 now reads the profiles. Still open: Phase 1 says to work only from two `run notes` sections, which do not hold key levels. One sentence to fix |
| R9 | Item 9 (log timezone/IDs) must be fixed before the first run; nothing writes `market outcomes` yet | Pending, both halves — `daily_reflection.md` is still a stub. See the *Not yet in the order* list |
| R10 | Unverified whether "append" exists as a tool action | **Answered: it does not.** Solution is Item 18 (no append action); on the first-run checklist |
| R11 | Stale reference in `morning_analysis.md` → *Where the rules live*: "(Phase 3)" should be "(Phase 5)" | Pending, trivial |
| R12 | Research Phase 0 asks questions answered by files it doesn't read yet | Pending — move them to Phases 2 and 3 |
| R13 | A sector's first sighting is usually dropped, so "comes up twice" never triggers | Pending — `candidate sector:` prefix, exempt from dropping |
| R14 | Nothing triggers sectors-readme route 2 (watchlist sectors); watchlist sector names don't match `sectors.md` names | Partly addressed — `new_stock_profile.md` Phase 1 creates the stock's sector entry, matching names by meaning. Name mismatch itself still open |
| R15 | Label vocabularies are copied into research Phase 2 and have drifted (`unsure`) | Pending — keep the lists only in the readme |

### Not yet in the order below (audit, 2026-11-06)

The user asked what had been left behind. Each of these is open in the current files, but no step
below covers it. Place them when Item 12 (run schedule) is settled.

- **No post-close program.** The morning programs rely on it for `market outcomes`, `recent_activity`,
  `open_question` flags, and a record of yesterday's close.
- **Item 10 (when `trading_history.jsonl` is written)** — decided, but not applied to the programs.
- **Item 13 (market data skill)** — is it needed before the first run, or can web search carry it?
- **Item 1 (readme-before-write audit)**.
- **Item 3 (stock profile staleness)** — mostly answered; check the morning run acts on it, then close.
- **Item 4 (sector and stock methodology review)**.
- **Item 5 (analysis writing back to sector entries)**.
- **Item 16's knock-on** — *Taking a stance* in the playbook still asks every stance for a confidence.
- **`weekly_research.md` open questions** — where the baseline is stored; decide with Item 17 (no
  running record of the market's overall state).
- **Context on a heavy news day.** The 15 October review put a heavy day close to the context limit.
  Item 20 (workstation setup) covers the `web_fetch` cap, but nobody has checked the total since the
  programs changed. Session pruning is off. Check during Item 2 (walkthrough of a whole run).

`claudetodo.txt` was checked as well: its questions on the morning programs and on
`stock_profiles_readme.md` have been handled. What remains is reviewing both JSON templates after a
real run or two.

### Suggested order from here

The rule: settle the shape of the data before the steps that use it.

1. **Stage 1** — done, see *Exactly where we stopped*.
2. **Item 12 (run schedule), skeleton only** — which runs exist and which task goes in which run. A
   decision table, not new programs. Also decide whether the post-close program must be written
   before the first run or only designed.
3. **Data shapes:**
   - Item 17 (no running record of the market's overall state);
   - Item 9 (log schema: Shanghai trading date, IDs, outcome verdict), with Item 18 (the append
     skill), so the script can check the final schema;
   - R13, R14, R15 (sector naming and labels).
4. **The morning programs:** the moves from Item 12, market-state wiring, R8, R11, R12, Item 14
   (free-form thinking step), and the repo changes listed in Item 20 (workstation setup).
5. **Consistency:** Item 8 (drift cleanup), the full `AGENTS.md` review (stay under 12,000
   characters), and moving reusable methods into the playbook.
6. **Item 15** (full clarity rewrite).
7. **Item 2** (independent walkthrough of a whole run).
8. **First run:** user fills `tracked_stocks.json` (10+ stocks), runs `new_stock_profile.md` per stock
   (supervised, untimed), then the first morning run, timed (08:00 start, report due by 09:00).

**In parallel, on the OpenClaw workstation:** Item 20 (workstation setup) and Item 19 (safety
protocols). All of it must be done before step 8. The OpenClaw update comes first.

## Facts established

- **OpenClaw:** facts about the live install are in `OPENCLAW_ENVIRONMENT.md`, and what is still
  unverified is in `CLAUDE.md` → *OpenClaw behavior*. Skills are `SKILL.md` instructions plus optional
  scripts run via the `exec` tool.
- **Model:** the user plans to use Moonshot Kimi (K2.6 has a ~256K context window). Pricing is
  low enough that results matter more than cost, but write efficiently.
- **Market timing (Shanghai):** KOSPI and Nikkei open 08:00; A-shares auction 09:15, open 09:30;
  Hong Kong opens 09:30; lunch break 11:30–13:00; close 15:00.
