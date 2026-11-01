# Handover — Claude Code maintenance session

Last updated 2026-11-02, for whoever picks up this repo next (a new Claude Code session, possibly on
a different workstation). This is a maintainer document: it is **not** a runtime instruction file
for the OpenClaw agents. Read `CLAUDE.md` first for the architecture; this file covers where the
work stands and how the user likes to work.

## How to start

1. Read `CLAUDE.md` (architecture, layering rule, conventions, unverified OpenClaw behavior).
2. Read this file in full — especially **Exactly where we stopped** below.
3. Read `workspace-researcher/research_design.md` → **Considered features** and **Open Review
   Items** — the running list of decisions and deferred questions, with dates.
4. Check `git status` / `git log` — the user may have committed since this was written.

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

## Exactly where we stopped (2026-11-02)

The user is **reviewing two new files**:

- `shared_files/runs/runs_readme.md` — the general rules for keeping a `run notes` file (naming
  `<YYYY-MM-DD>_<run name>.md`, create at start, rerun heading, append per phase with sources, copy
  figures exactly, file wins over memory, `Next: Phase N`, read-checks). Moved out of
  `morning_research.md` → *The run notes file*, which now points to the readme and keeps only its own
  rules (write candidates in Phases 1–4; nothing else written before Phase 5). Logic unchanged.
  Already wired in: `paths.json` key `runs readme`, `CLAUDE.md` file map, token `RC-RUNS-D6K3`.
- `workspace-researcher/programs/new_stock_profile.md` — **draft**. Researches one stock (name or
  code) and writes its full profile. Phase 0 identify the stock and check `tracked stocks` and the
  profile folder (an existing profile gets its gaps filled, never rebuilt); Phases 1–3 research
  into `run notes` (company and sector, financials, trading behaviour and events); Phase 4 writes
  everything at once (adds the stock to `tracked stocks` as `active` unless told otherwise, the
  profile files, the sector entry); Phase 5 reports where the request came from. Token
  `RC-NEWSTOCK-G2W8` is in the file but **not yet in the `CLAUDE.md` registry**.

**Waiting on the user's answers:**

- **A.** Approve the `new_stock_profile.md` draft. Once approved, wire it in: `AGENTS.md` → *Where
  to Look*; `morning_research.md` Phase 4 step 2 (still says "flag it for a dedicated baseline run" —
  should point to `new_stock_profile.md`); `CLAUDE.md` file map and token registry; `CLAUDE.md`
  first-run checklist (run it per stock before the first morning run).
- **B.** Trading history: allow seeding from sourced news (notable days reported in the press),
  marked as partial? Or wait for Item 13 (market-data skill)? The readme currently allows seeding
  only when price history is "genuinely retrievable", and the draft follows that.
- **C.** Is Item 17 (no running record of the market's overall state) next? Recommended as a
  must-have before the first run.

**Uncommitted:** everything since commit `3e16152` (R6, R7, runs readme, the draft, design notes).
Not committed or pushed.

## Decisions since the last handover (2026-10-27 → 11-02)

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
| R4 | Wording assumed the market had already traded | **Done** — "up to the start of today's session" rule; Asian opens moved to analysis |
| R5 | Compaction can erase the program's own steps and read-check tokens | **Done** — re-read each phase's section; tokens written to `run notes` |
| R6 | Two reports conflict with `AGENTS.md`; mid-run sending unverified | **Done** (2026-10-27) — see above |
| R7 | First run stalls on empty files (`TODO` sectors, no profiles) | **Done** (2026-10-30) — gradual gap-filling, plus `new_stock_profile.md` (draft) |
| R8 | Analysis rules contradict on re-opening files | Largely solved by R3 — confirm |
| R9 | Item 9 (log timezone/IDs) must be fixed before the first run; nothing writes `market outcomes` yet | Pending — proposed: do Item 9 next; minimal post-close scorer early in the timing work |
| R10 | Unverified whether "append" exists as a tool action | Pending — add to `CLAUDE.md` first-run checklist |
| R11 | Stale reference in `morning_analysis.md` → *Where the rules live*: "(Phase 3)" should be "(Phase 5)" | Pending, trivial |
| R12 | Research Phase 0 asks questions answered by files it doesn't read yet | Pending — move them to Phases 2 and 3 |
| R13 | A sector's first sighting is usually dropped, so "comes up twice" never triggers | Pending — `candidate sector:` prefix, exempt from dropping |
| R14 | Nothing triggers sectors-readme route 2 (watchlist sectors); watchlist sector names don't match `sectors.md` names | Partly addressed — `new_stock_profile.md` Phase 1 creates the stock's sector entry, matching names by meaning. Name mismatch itself still open |
| R15 | Label vocabularies are copied into research Phase 2 and have drifted (`unsure`) | Pending — keep the lists only in the readme |

### Suggested order from here

1. Finish the review above (A, B, C), then wire in `new_stock_profile.md`.
2. Item 17 (market state) if the user agrees.
3. Finish R8–R15 with the user.
4. **Item 9** (log timestamps vs. the Shanghai trading day, ID scheme, outcome verdict) — before
   the first run, since the logs are append-only.
5. **Item 12** (run schedule) — the post-close run first, since the morning run depends on it.
6. **Item 14** (free-form thinking step) — decisions already made, needs writing into programs.
7. Item 8 (drift cleanup) and Item 15 (full clarity rewrite), including a full review of
   `workspace-researcher/AGENTS.md`.
8. First run: user fills `tracked_stocks.json` (10+ stocks), runs `new_stock_profile.md` per stock
   (supervised, untimed), then the first morning run, timed (08:00 start, report due by 09:00).

## Facts established

- **OpenClaw** (docs.openclaw.ai): skills are `SKILL.md` instructions plus optional scripts run via
  the `exec` tool. Auto-compaction is on by default; pruning of old tool results is off for
  non-Anthropic providers. Details and what is still unverified are in `CLAUDE.md` → *Unverified*.
- **Model:** the user plans to use Moonshot Kimi (K2.6 has a ~256K context window). Pricing is
  low enough that results matter more than cost, but write efficiently.
- **Market timing (Shanghai):** KOSPI and Nikkei open 08:00; A-shares auction 09:15, open 09:30;
  Hong Kong opens 09:30; lunch break 11:30–13:00; close 15:00.
