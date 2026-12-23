# CLAUDE.md — OpenClaw Stocks

Multi-agent China-market (A-share) research system built on OpenClaw. Goal: automated daily
news/market research feeding sector and stock predictions, with a self-improvement loop that
scores predictions against outcomes.

## What this repo is

This repo holds the editable parts of an OpenClaw install whose live root is `~/.openclaw/`.
Nothing executes from this checkout — it is the authoring copy. **Deployment is a `git pull` on the
OpenClaw workstation**, where the repo root sits at `~/.openclaw/`. See *Deployment* below,
including the caveat that the agent writes to git-tracked files.

`.gitignore` allows only `workspace/`, `workspace-researcher/`, `shared_files/`, and a few named
maintainer files — the live root also holds `openclaw.json` and credentials, which must never be
committed. Those files are not visible here, so do not assume how the live install behaves — see
*OpenClaw behavior* below.

## The two agents

| Agent | Workspace | Role |
|---|---|---|
| Supervisor | `workspace/` | Coordinator, Feishu-facing main agent |
| Researcher | `workspace-researcher/` | Macro, sector, and stock research |

Shared state lives in `shared_files/` and is addressed by **key** through
[shared_files/paths.json](shared_files/paths.json) — e.g. `tracked stocks`, `source guide`,
`logs readme` — never by raw path. If a file is not in the workspace root, resolve it through
`paths.json` before concluding it does not exist.

## The layering rule

A rule lives in exactly one layer. Everywhere else, link to it.

1. **Always-loaded instructions** — `AGENTS.md` (per workspace)
2. **General methodology** — `workspace-researcher/research_playbook.md`
3. **Executable programs** — `workspace-researcher/programs/*.md`
4. **Readmes that own a data file's schema** — `*_readme.md`
5. **Data files** — `tracked_stocks.json`, `sectors.md`, stock profiles
6. **Append-only logs** — `shared_files/logs/*.jsonl`
7. **Generated caches** — `shared_files/stock_profiles/<code>/`

### The placement test

When deciding where a rule belongs:

- Would it still matter if the agent were answering a **one-off question**? → constraint → `AGENTS.md`
- Only relevant when **researching**? → methodology → `research_playbook.md`
- Only during **one scheduled run**? → that program file
- Describes a **field or file layout**? → the owning readme

Worked example — prediction rules, formerly duplicated across six files:

| Layer | File | Holds |
|---|---|---|
| Constraint | `AGENTS.md` | "Only log falsifiable predictions." One line. |
| Methodology | `research_playbook.md` | How to form a good one; when to decline to predict. |
| Schema | `logs/logs_readme.md` | The exact field list. Single source of truth. |

## User vs AI authorship

Keeping these separate is a core design goal. Never merge them.

- **`user_research_priorities.md`** — human-authored. The agent writes here only when the user
  gives an explicit standing instruction ("watch gold prices").
- **`learned_research_lessons.md`** — agent-curated durable lessons. Self-derived learning goes
  here, never into the priorities file. Read every morning; weighted by recency and by the market
  state each lesson was learned in. Its header documents its own format — there is no separate
  readme, because the read-weighting rules must travel with the content.
- **`market_notebook.md`** — the agent's own hypotheses about how the market behaves. Changed only by
  `weekly_reflection.md`. Its header documents its own format.
- **`market_background.md`** — published findings, compiled for the user. Read-only for the agent, and
  kept apart from the notebook so that borrowed ideas are never counted as the agent's own evidence.
- **`logs/weekly_reflections.jsonl`** — raw agent reflection output. Lessons graduate from here
  into `learned_research_lessons.md`; raw reflections never get dumped into the playbook or
  `AGENTS.md`.

## File responsibility map

| Rule type | Canonical home |
|---|---|
| Agent identity, hard constraints, shared-file protocol | `workspace-researcher/AGENTS.md` |
| General research methodology | `workspace-researcher/research_playbook.md` |
| Daily morning research execution order | `workspace-researcher/programs/morning_research.md` |
| Daily morning view, predictions, and report | `workspace-researcher/programs/morning_analysis.md` |
| Weekly baseline research run (outline only) | `workspace-researcher/programs/weekly_research.md` |
| After-close figures, prediction scoring, notable days | `workspace-researcher/programs/post_close_results.md` |
| Trading days | `shared_files/market_calendar.json` (the user fills in each year) |
| Weekly self-improvement / lesson curation | `workspace-researcher/programs/weekly_reflection.md` |
| Researching one stock and writing its full profile | `workspace-researcher/programs/new_stock_profile.md` |
| Source quality and credibility | `shared_files/source_guide.md` |
| JSONL log schemas | `shared_files/logs/logs_readme.md` |
| Adding to logs and run notes, reading recent entries | `workspace-researcher/skills/logs/SKILL.md` (script: `logs.py`) |
| Starting a run: which session, GO or STOP, backups, restoring damaged files | `workspace-researcher/skills/gate/SKILL.md` (script: `gate.py`) |
| The gate's times, backup count, and which files it checks | `shared_files/gate_settings.json` |
| What each run tells the user about how it went | `workspace-researcher/research_playbook.md` → *Operations message* |
| Feishu chat ids, sources reachable without a VPN | `workspace-researcher/TOOLS.md` |
| Run notes files (naming, how to keep one) | `shared_files/runs/runs_readme.md` |
| `sectors.md` maintenance | `shared_files/sectors/sectors_readme.md` |
| Watchlist schema | `shared_files/tracked_stocks/tracked_stocks_readme.md` |
| Stock profile rules | `shared_files/stock_profiles/stock_profiles_readme.md` |
| Human priorities | `shared_files/user_research_priorities.md` |
| Agent lessons | `shared_files/learned_research_lessons.md` |
| Agent hypotheses about the market | `shared_files/market_notebook.md` |
| The market's current phase (trend, swings, episodes, consensus, the agent's view) | `shared_files/market_state/market_state.md` |
| Market state rules, and the tracked indices list's schema | `shared_files/market_state/market_state_readme.md` |
| Which indices are recorded and followed (the user decides) | `shared_files/market_state/tracked_indices.json` |
| Reviewing the **Starting guide** thresholds, on request or monthly | `workspace-researcher/programs/tune_guides.md` |
| Published background on what moves markets | `shared_files/market_background.md` |
| Design scratchpad (non-runtime) | `workspace-researcher/research_design.md` |
| Facts about the live OpenClaw install (non-runtime) | `OPENCLAW_ENVIRONMENT.md` |

`workspace-researcher/_examples/` holds AI-generated drafts kept for reference only. They are
**not** in the agent's read path and must not be cited as rules.

### Where deferred design notes live

**`workspace-researcher/research_design.md` → "Open Review Items"** holds design questions and
review tasks addressed to *whoever maintains this repo* — a Claude Code session or the user — not
to the OpenClaw researcher agent. Check it at the start of a maintenance session and add to it
whenever a design question is raised but deliberately deferred.

That file serves two audiences safely because the researcher agent is instructed to treat it as a
non-operational scratchpad and ignore it during normal runs. Keep it that way: nothing in it
should read as a runtime instruction.

Currently open there: (1) audit whether the readme-before-**write** rule holds for every data
file, since some readmes carry interpretation rules needed for *reading*; (2) a full end-to-end
walkthrough of a hypothetical morning run, reasoning as OpenClaw would actually execute it rather
than as the documents intend.

## Read-check tokens (temporary bring-up scaffolding)

Guidance files carry a `<!-- READ-CHECK: RC-… -->` token. The researcher is instructed
(`research_playbook.md` → *Read-check tokens*) to list every token it encountered at the end of a
run. This verifies which files were **actually loaded** across a multi-step cron job — a list of
filenames can be reconstructed from `paths.json` without opening anything, but a random token
cannot.

> **⚠ Open issue — the registry below leaks to the agent.** With `!CLAUDE.md` in `.gitignore`, this
> file syncs into `~/.openclaw/` along with everything else, so the researcher can read this table
> and could echo tokens for files it never opened — which defeats the mechanism entirely. Until
> that is resolved, treat token reports as *weak* evidence. Fixes: exclude `CLAUDE.md` from the
> deploy step, or move this table to a gitignored local file. Owner: user.

| Token | File | Placement |
|---|---|---|
| `RC-AGENTS-R4W9` | `workspace-researcher/AGENTS.md` | bottom |
| `RC-PLAYBOOK-K7X2` | `workspace-researcher/research_playbook.md` | bottom |
| `RC-MORNING-N4T7` | `workspace-researcher/programs/morning_research.md` | bottom |
| `RC-ANALYSIS-V7H2` | `workspace-researcher/programs/morning_analysis.md` | bottom |
| `RC-NEWSTOCK-G2W8` | `workspace-researcher/programs/new_stock_profile.md` | bottom |
| `RC-POSTCLOSE-J5S8` | `workspace-researcher/programs/post_close_results.md` | bottom |
| `RC-WEEKREF-B6T4` | `workspace-researcher/programs/weekly_reflection.md` | bottom |
| `RC-NOTEBOOK-Q8M1` | `shared_files/market_notebook.md` | end of protected header |
| `RC-STATE-X5P3` | `shared_files/market_state/market_state.md` | end of header |
| `RC-STATERDME-K9D2` | `shared_files/market_state/market_state_readme.md` | bottom |
| `RC-TUNING-F3H8` | `workspace-researcher/programs/tune_guides.md` | bottom |
| `RC-BACKGRND-L3F6` | `shared_files/market_background.md` | bottom |
| `RC-SOURCE-M4Q9` | `shared_files/source_guide.md` | bottom |
| `RC-LOGS-H9V4` | `shared_files/logs/logs_readme.md` | bottom |
| `RC-TRACKED-Z3D7` | `shared_files/tracked_stocks/tracked_stocks_readme.md` | bottom |
| `RC-PROFILES-R6L8` | `shared_files/stock_profiles/stock_profiles_readme.md` | bottom |
| `RC-PRIOR-F8K2` | `shared_files/user_research_priorities.md` | bottom |
| `RC-RUNS-D6K3` | `shared_files/runs/runs_readme.md` | bottom |
| `RC-SECRDME-TOP-T8B3` | `shared_files/sectors/sectors_readme.md` | **top** |
| `RC-SECRDME-END-W5J1` | `shared_files/sectors/sectors_readme.md` | **bottom** |
| `RC-SECTORS-P2N6` | `shared_files/sectors/sectors.md` | header |
| `RC-LESSONS-C1Y5` | `shared_files/learned_research_lessons.md` | end of protected header |

**How to read the results:**

- Token present → that file was loaded this run.
- Token absent → probably not loaded. Weak evidence alone (the agent may read and forget to
  report), but consistent absence across runs is a real finding.
- `sectors_readme.md` is the largest guidance file at 9KB and carries a **pair**. TOP without END
  means a truncated or partial read — the most useful single signal here.
- `paths.json` deliberately has no token: adding a key would pollute a schema the agent iterates
  over, and any correctly-resolved shared path is already evidence it was read.

**Limitation:** a token proves a file was *loaded*, not that its rules were *followed*.

**Removal:** once the chain is trusted, find them with
`grep -rl "READ-CHECK" workspace-researcher shared_files` and delete the matching lines, then
remove the *Read-check tokens* section from `research_playbook.md` and this section.

## Conventions

- **Logs are append-only.** Never rewrite an entry. Corrections are new entries; outcomes link
  back via `linked_prediction_id`.
- **`*_readme.md` files are read-only** to the agent unless the user asks for a change.
- **Readme before write, not before read.** A readme is required before *writing* to its file, not
  merely to read it. Deferring a readme read within a run saves nothing (context is cumulative);
  the only saving comes from not reading it at all when no write happens. Read *ordering* is a
  program concern — put it in the program file, not in `AGENTS.md`. See Open Review Item 1 in
  `research_design.md`: some readmes may carry interpretation rules genuinely needed for reading.
- **Profiles update section-by-section.** Never regenerate a whole stock profile to tidy it.
- **No fabricated data.** A blocked source, a failed search, or a missing file gets reported as
  such. Never fill a gap with something that sounds right.
- **Kimi/Moonshot search is a discovery layer**, not a source. Treat a synthesized answer as a
  lead until source name, date, and link are identified.
- **Stock-specific detail never enters `sectors.md`.** A stock's role within its sector belongs in
  that stock's profile.
- **Mark every threshold meant to be tuned as a `**Starting guide**`**, in the readme that owns it, so
  `tune_guides.md` can find it by searching. Put any figure a script will read in a data file, such
  as `tracked_indices.json`, not in prose.
- **Update `HANDOVER.md` only when the user asks.** Keeping it current after every change wastes
  time. Decisions and open questions go in `research_design.md` as usual.

## Program file format

Every file in `workspace-researcher/programs/` uses the same layout, in this order, so the agent
always knows where to look and a maintainer can check a program at a glance.

| Part | What it holds | Required |
|---|---|---|
| `# Title` | The program's name | Always |
| `Run name:` line | Directly under the title. Names the run's folder inside `shared_files/runs/` | Always |
| `## Purpose` | What the run does, when it runs, and its input | Always |
| `## Scope` | What this program does not do, and which program does instead | Always |
| `## Where the rules live` | Pointers to the playbook and readmes. No rules copied here | Always |
| `## Run notes` | Only what this program adds to `runs_readme.md`: its file name, extra sections, and whether writes are held back | If it keeps notes |
| `## Phase 0: …`, `## Phase 1: …` | The steps, in order. Order of work only: methods stay in the playbook, file rules in the readmes | Always |
| Write phase, then report phase | The last two phases. What gets written, then what gets reported and where | If it writes or reports |
| `READ-CHECK` token | The last line, while tokens are in use | Always |

**One main path.** A program runs the same steps every time. Avoid modes that change what later
phases do ("on a rerun, skip Phase 2"): deep in a long session the model loses track of which mode it
is in. Handle an unusual case in one of three ways instead:

- **Stop early.** One check near the start, such as "already recorded: stop".
- **Leave it for the next run**, with a rule in the data that makes this safe. For example, every
  prediction is settled within one session of its `check_date`.
- **Decide it outside the model.** A script works out the facts and passes them in (Item 22 in
  `research_design.md`).

Make the writes safe to repeat, so a run that stops partway can simply be run again: check before
each write, and write last whatever marks the run as done.

**Run names.** Lower case, with underscores. A program states its name on one line, for example
`Run name: profile`. Two programs may share a name only when they are one run, and the second says
so: `Run name: morning (continues the file `morning_research.md` created)`. The agent never chooses
a run name, so this is checked when a program is written: before adding a program, search
`programs/` for `Run name:` and make sure the new name is not already used.

The existing programs do not all match this yet. Align them during the clarity rewrite (Item 15 in
`research_design.md`).

## Current status

Scaffolded, not yet run. The immediate goal is the first end-to-end morning research run.

- **Working toward first run:** `programs/morning_research.md` + `programs/morning_analysis.md` —
  the pre-open pair. Research gathers, analysis concludes; one cron runs both in sequence.
- **Written, not yet exercised:** `programs/weekly_reflection.md` (weekend review, the market notebook,
  and lesson curation), `programs/new_stock_profile.md` (researches
  one stock and writes its full profile), `programs/post_close_results.md` (after-close figures
  and prediction scoring), and `programs/tune_guides.md` (proposes changes to the starting guides;
  the user runs it by hand at first, monthly by cron later)
- **New, connected, not yet walked through:** `market_state/` (Item 17 in `research_design.md`)
- **Outline only:** `programs/weekly_research.md` (weekly baseline run — marked WIP, has open
  questions about where the baseline is stored)
- **Empty by design:** all seven `logs/*.jsonl` (append-only, nothing logged yet)
- **Written and tested here, not yet on the workstation:** the `logs` skill
  (`workspace-researcher/skills/logs/`), the only way the agent adds to logs and run notes; and the
  `gate` skill (`workspace-researcher/skills/gate/`), which every program runs first. The gate keeps
  backups in `~/.openclaw/backups/`, outside git
- **Needs checking in late December:** `market_calendar.json` has 2026 and 2027. 2027 is provisional,
  from the State Council's notice, until the exchanges publish theirs.
- **Needs user input:** `tracked_stocks.json` is valid but empty `{}` — no watchlist chosen yet.
  Until it has entries, the morning run's stock phases are no-ops and only the macro/sector half
  does work.
- **Seeded skeletons:** `sectors.md` has entries whose fields are `TODO` pending the first run.

## The morning cron job

**Not yet created** — do a supervised manual run first (see below).

The prompt is deliberately thin. All methodology lives in the files; a fat cron prompt would become
a fourth place where rules live and drift out of sync.

> Run the morning research program. Read `programs/morning_research.md` in your workspace and
> execute it in order, then read `programs/morning_analysis.md` and execute that. Resolve all shared
> files through `~/.openclaw/shared_files/paths.json`. Do not skip phases. If a required file is
> missing or a source is blocked, say so explicitly rather than filling the gap. Send the research
> report when the research program says to, then the analysis report, then the operations message.
> Your final reply is `NO_REPLY`.

**Both files in one prompt, deliberately.** They share a session, so the analysis can build on the
research directly. The research run also writes its findings and handoff to a per-run `run notes`
file, so the analysis does not depend on context surviving compaction (see `morning_research.md` →
*The run notes file*).

**Two reports:** the research report (news digest, no calls) is sent at the end of
`morning_research.md`; the analysis report (the call, predictions, watchlist) follows. Both go to the
team group. The operations message (how the run went, for the user) goes to the user's channel,
named in `TOOLS.md`.

**`NO_REPLY`:** everything is sent by the `message` tool, so the job's own final reply has nothing to
add. Point the job's `--announce` at the user's channel: if a run crashes before its final reply,
the error lands there and not in the group.

**Timing:** pre-open, Asia/Shanghai (GMT+8). Roughly 07:30–08:30, finishing before the 09:15
auction. Leave enough margin that a slow search does not push the report past the open.

## Deployment

Deployment is a `git pull` on the OpenClaw workstation, where this repo's root sits at
`~/.openclaw/`. That is also why `.gitignore` excludes everything except `workspace/`,
`workspace-researcher/`, `shared_files/`, and a few named maintainer files — the live root holds
`openclaw.json` and credentials that must never be committed.

### ⚠ The agent writes to git-tracked files

This is the thing most likely to bite. The researcher writes to `shared_files/` during normal
operation — `logs/*.jsonl`, `sectors.md`, `stock_profiles/<code>/`, `runs/` (one file per run), and
`tracked_stocks.json` (`upcoming_events`). All of those are tracked.

Consequences to watch for:

- **A pull can conflict with agent-written data.** After the system has run, the deploy machine has
  local modifications. `git pull` may refuse or conflict — most likely on the append-only logs,
  where both sides have appended different lines. Commit or stash the agent's output before pulling.
- **Agent output is invisible here until committed and pushed** from the deploy machine. Reviewing a
  run's logs or reflections from this PC requires that round trip.
- **Never resolve a log conflict by taking one side.** They are append-only; both sets of lines are
  real. Keep both and keep them in timestamp order.
- Worth deciding early whether agent-written data should be tracked at all, or moved to a gitignored
  path with only the schemas and seeds in git. Tracking it gives history and cross-machine review;
  not tracking it removes this whole class of conflict.

### First-run checklist

1. **Pull** onto the OpenClaw workstation.
2. **Check paths resolve** — confirm `~` expands as expected on that machine and that a few
   `paths.json` keys point at files that actually exist.
3. **Consider hiding `CLAUDE.md`** from the agent — it carries the read-check token registry, which
   the agent could echo without opening anything (see the warning above).
4. **Set up your channel.** Create a Feishu group with only you and the researcher bot, and add its
   chat id to the group allowlist in `openclaw.json`. @mention the bot there once: the chat id
   (`oc_…`) then shows in the session key in `agents/researcher/sessions/sessions.json`. Put it in
   `workspace-researcher/TOOLS.md` under *Feishu chats*, then ask the researcher to send a test line
   to each chat.
5. **Add stocks** to `tracked_stocks.json`, which is `{}` today. Until it has entries the stock
   phases do nothing and only the macro/sector half of the run does work. Schema is in
   `tracked_stocks_readme.md`.
6. **Set the first market state.** `market_state.md` starts with everything `unclear`. With the
   researcher, look up about a year of history for 上证指数, 创业板指 and 科创50 from dated sources,
   agree each trend and its *Would signal a change* conditions, and record them under the file's
   rules.
7. **Build the profiles.** Run `new_stock_profile.md` once per stock, each in its own session if
   possible. Supervised and untimed, so that the first morning run is a normal day.
8. **Run manually once** with the cron prompt above, and check:
   - every `paths.json` key resolved, and nothing was read that no phase called for;
   - every log entry and run notes addition went through `logs.py` (the transcript shows the `exec`
     calls), no `write` touched an existing file, and earlier lines are still there;
   - the run's file is at `runs/morning/<date>.md`, and the folder was created without help;
   - any new `sectors.md` entry matches the readme's format, with no stock-specific detail in it;
   - the report separates facts / interpretation / prediction / uncertainty, and actually commits to
     a view rather than only describing;
   - the operations message's read-check list shows the files you expected — especially **both**
     `RC-SECRDME-TOP-T8B3` and `RC-SECRDME-END-W5J1`, since TOP without END means a truncated read;
   - today's `run notes` file exists, has a section per phase with exact figures and sources, and
     its write candidates match what actually got written;
   - both reports arrived in the team group with no operations detail in them, the operations message
     arrived in your channel, and `run status` has one entry for the run;
   - the gate ran first, said GO, and made a backup in `~/.openclaw/backups/`. Then run the prompt a
     second time: the gate should say STOP, because the morning already logged and sent.
9. **Run `post_close_results.md` manually** after that day's close, and check that it scored this
   morning's predictions and wrote one `market closes` entry, with its `market_state` reading, and
   that `market_state.md` changed only below its header.
10. **Then** create the cron jobs. The agent id is `researcher`; a working command shape is in
    `OPENCLAW_ENVIRONMENT.md` §9. Point each job's `--announce` at your channel, not the group (see
    *The morning cron job*).

## OpenClaw behavior

**[OPENCLAW_ENVIRONMENT.md](OPENCLAW_ENVIRONMENT.md) holds the facts about the live install**,
checked on the workstation on 2026-11-04 from its config, its installed docs, and its compiled code.
Read it before assuming any runtime behavior. Do not copy its facts here.

Keep these in mind when using it:

- **It is out of date.** It describes version `2026.5.22`. The user has since updated the workstation to
  the current version, and will update again before the first run (2026-11-24). So treat its
  version-specific facts as needing a recheck, and prefer docs.openclaw.ai or the docs shipped with
  the install, at `~/AppData/Roaming/npm/node_modules/openclaw/docs/` on the workstation. Known
  differences: the `AGENTS.md` limit was 12,000 characters and is now documented as 20,000, and the
  `web_fetch` cap was 50,000 and is now documented as 20,000.
- **Keep `AGENTS.md` under 12,000 characters anyway**, until the new limit has been checked on the
  workstation. Above the limit, OpenClaw keeps the start and end of the file and replaces the middle
  with an automatic digest on every run, so rules go missing with no warning. Count characters, not
  bytes, after any edit.
- **There is no append action.** `write` replaces a whole file. So the agent adds to logs and run
  notes only through the `logs` skill, and `AGENTS.md` forbids `write` on any file that already
  exists. See Item 18 in `research_design.md`.

Workstation setup still to do is listed in Item 20 of `research_design.md`.

### Still unverified

Each needs a live test on the workstation:

- Whether `write` creates missing folders in the installed version. The source of the underlying tool says it
  does. The run folders no longer rely on it (the `logs` skill creates them), but a new stock
  profile's folder still does.
- Whether the `logs` and `gate` skills load from `workspace-researcher/skills/` and `{baseDir}`
  resolves to each skill's folder, and whether Chinese text survives `exec` both ways.
- Whether a cron trigger script (`--trigger-script`) works on the installed version and can call
  `gate.py`. If so, the gate moves out of the model entirely (Item 22).
- One real read through a `~/.openclaw/...` path. The code expands `~` correctly, but that is not a
  test.
- Whether the researcher's own Feishu bot can deliver to the group. So far the researcher has only
  been reached through the main bot.
- Whether the `message` tool reaches the Feishu group from a cron run, once it is enabled. The docs
  confirm the mechanism. Also, which the online docs do not say: the name of its text field,
  whether a Feishu target is the bare `oc_…` id or needs a prefix, and whether it splits a long
  report (Feishu replies are split at 4,000 characters).
- Whether a cron job's `--announce` delivers an error when a run fails, and whether `NO_REPLY`
  suppresses the normal final reply.
- Which shell `exec` uses on the workstation (PowerShell 7 or 5.1).
- Which sources the workstation can open without a VPN. The goal is to run in mainland China without
  one. Test with a list of source sites before the first run, and record the results in `TOOLS.md`.
- What compaction does with a long run. An earlier review read that its summariser takes about 40,000
  tokens of input, and could not tell whether it splits longer input or cuts it off. Check the
  installed docs. Until then, `run notes` is the protection.
- Whether a cron run receives `MEMORY.md`. The docs say main private sessions only, and the design
  assumes no — which is why research lessons live in `shared_files/learned_research_lessons.md`. No
  live test yet, but nothing depends on the answer.

### Log growth

Every append-only log grows forever, and `morning_research.md` Phase 0 reads recent entries from
several of them every day. `read` is paged from the top of the file, with no "last N lines" option,
so the programs read logs with the `logs` skill's `recent` command, which selects by date. Rotation or time-partitioned
files (`daily_market_notes_2026-09.jsonl`) can wait until a log actually gets long.
