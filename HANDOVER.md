# Handover: Claude Code maintenance session

Last updated 2026-12-23, for whoever picks up this repo next, possibly on a different computer. It is
for maintainers. It is **not** an instruction file for the OpenClaw agents.

The previous version (2026-11-06) recorded older decisions and an independent review, R1–R15. Read it
with `git show 99f43e4:HANDOVER.md` if you need that history. Its plan and statuses are out of date.

## How to start

1. Read `CLAUDE.md`: the architecture, the layering rule, and the conventions.
2. Read this file, especially *Where the work stopped*.
3. Check `git status` and `git log`.
4. Run the three offline tests (see *Testing*). All should pass before you change anything.
5. Look in `workspace-researcher/research_design.md` → *Open Review Items* only for the items you need.
   It is long.

## Where the work stopped

**The task:** finish the market data skill, Item 13 (market data ingestion) in `research_design.md`. The
script is built. The programs that should use it have not been updated.

**The repo is halfway through this change, so do not deploy it or do a first run yet.** The readmes
describe the new figures, but the programs still describe the old way. For example, `logs_readme.md` no
longer has the day's three strongest and three weakest sectors, while `post_close_results.md` still asks
for them.

### Done

| File | What changed |
|---|---|
| `workspace-researcher/skills/market/market.py` | The script. Commands: `quote`, `bars`, `close`, `history`, `index-history`, `board`, `overnight` |
| `workspace-researcher/skills/market/SKILL.md` | How the agent uses each command |
| `shared_files/stock_profiles/notable_days.json` | The figures for the notable-day rules: 0.7 of the daily limit, 2× turnover, 20 sessions |
| `shared_files/market_state/tracked_indices.json` | 上证50 and 中证1000 added, to compare large and small caps |
| `shared_files/sectors/sectors_readme.md` | New *Price board* section: how the agent picks a sector's Eastmoney board |
| `shared_files/sectors/sectors.md` | `- Price board: TODO — first run` added to the four sectors |
| `shared_files/logs/logs_readme.md` | `market_closes.jsonl` fields: more market figures, sector breadth, active sectors only |
| `shared_files/market_state/market_state_readme.md` | Trend figures come from `index-history`, swings from `close` |
| `shared_files/stock_profiles/stock_profiles_readme.md` | Seeding uses `history`. "Well above its recent norm" became "at least twice its average over the last 20 sessions" |
| `shared_files/market_calendar.json` | 2026 and 2027 filled in. 2027 is provisional |
| `workspace-researcher/TOOLS.md` | Which sites opened from the home PC without a VPN |

**Not reviewed by the user yet:** the edits to `sectors_readme.md`, `sectors.md`, `logs_readme.md`,
`market_state_readme.md`, `stock_profiles_readme.md`, and `SKILL.md`, and the last fixes to `market.py`.
They were made by script, so the user never saw them one by one. The user was asked whether to keep them
or redo them, and has not answered. Offer to go through them first.

### Next: the remaining edits

The outline was approved ("Go ahead and write"). None of the edits below has been made. A single script
that made edits 1 to 6 was rejected because it did not use the Edit tool, so its wording has not been
reviewed either.

1. **`programs/post_close_results.md`**
   - Add the `market` skill to *Where the rules live*.
   - Phase 1: run `close --date <the gate's session>`. It gives the figures and drafts the `market closes`
     entry. A missing figure is a gap: leave it `null`, and do not search the web for it. Get any other
     index, such as 北证50, with `quote`, or with `bars` for an earlier session.
   - Phase 1, **new logic, tell the user:** if the index closes are missing because Tencent failed, stop
     and report `incomplete`. `close` still drafts an entry in that case, and writing it would mark the
     session as done with no prices. A rerun can recover them from daily bars.
   - Phase 1: if limit-ups cluster in an industry with no entry in `sectors`, note a
     `candidate sector: <name>` for `daily market notes`. Phase 7 writes it. This replaces the strongest
     and weakest sectors as the daily way to notice new themes.
   - Phase 2: use the same output. The script checks the first two notable-day rules, and the agent
     judges the other two.
   - Phase 3: ask why the tracked sectors that moved most did so, not the strongest and weakest.
   - Phase 4: use `bars` for any other price needed for scoring.
   - Phase 6: take the swings from the output.
   - Phase 7: complete the draft (each sector's `note`, each stock's `notable`, the consensus, and the
     working hypothesis) without changing its figures.
   - Phase 8: report the tracked sectors and the industries with the most limit-ups.
2. **`programs/morning_research.md`**
   - Phase 0: if `market closes` lacks the last session, get its figures with `quote`.
   - Phase 1: run `overnight` first for the figures, then search for the reasons. The U.S. 10-year yield
     is not covered, so it still needs a dated source.
   - Phase 2: look at which industries had the most limit-ups in the last `market closes` entry. Choose
     the price board for any active sector without one. This is the one exception to "do not search
     specifically to fill `TODO` fields".
3. **`programs/new_stock_profile.md`**
   - Phase 1: choose the sector's price board if it has none, and check the stock belongs to it with
     `board --stock <code>`.
   - Phase 3: seed the trading history with `history --code <code>`, and take key levels from its turning
     points and range.
4. **`programs/tune_guides.md`:** add `notable days` to the table of where the rules live.
5. **`research_playbook.md` → *Output Requirements*:** one line saying that a missing figure does not
   stop a call, but if the call leans on it, the report names the figure next to the call.
6. **`TOOLS.md`:** say that the Eastmoney and Sina data addresses worked too, not only Tencent's.
7. **`CLAUDE.md`:** a file-map row for the `market` skill, its status, and first-run checklist steps 6
   (first market state), 7 (profiles) and 9 (post-close run).
8. **`research_design.md`**
   - Item 10 (when trading history is written): seeding is now possible.
   - Item 13 (market data ingestion): built, with the decisions below.
   - Item 20 (workstation setup): drop the AKShare and pandas install, and add a run of the live test.
   - A new item on finding themes early: news, board turnover rising before price, many stocks up 5–9% in
     one industry, and clusters of 60-day highs. Also record that the weekly scan of all boards waits
     for `weekly_research.md` to be written.

Then send the user a short debrief that names exactly what each change refers to.

### After that

- **Check 2027 in `market_calendar.json`** against the exchanges' own notice. It usually comes out in
  late December, so it may be out now.
- **Run the live test** with the VPN off (see *Testing*). It has not been run since the Eastmoney and
  Sina commands were added to it.
- Item 2 (end-to-end walkthrough of a run), once the programs are updated.
- Item 31 (brief for a session on the OpenClaw workstation), only when the user asks for it.
- Item 23 (looking into a news event on request): the gate needs a way to tell chat entries from the
  morning run's.
- Item 32 (intraday data): important to the user, but later. Start with a brainstorm.
- Before the first run: Item 19 (safety protocols), Item 20 (workstation setup), and the first-run
  checklist in `CLAUDE.md`.

## Decisions about the market data skill

- **Figures come from the script, not from web search.** News supplies the reasons for a move.
- **No AKShare.** The script calls the data addresses directly and needs only `requests`.
- **Three sources:** Tencent for prices, Eastmoney for breadth, limit-ups and sector boards, and Sina for
  futures, currencies and commodities.
- **The agent picks each sector's price board,** under the checks in `sectors_readme.md`, and names its
  pick in the operations message so that the user can object.
- **No daily ranking of all boards.** Eastmoney mixes three levels of industry board, so the top of the
  list was mostly boards with two stocks.
- **Left out on purpose:** northbound flows (no longer published daily), 主力资金 (an estimate by the
  provider), margin balance (published the next day), 龙虎榜 (deferred), and intraday data (Item 32).
- **Do not get around a site's bot protection.** This rules out imitating 同花顺's `hexin-v` cookie. Its
  paid iFinD API is the proper route, and the user is open to paid services that improve results.

### Facts about the sources, found by testing

- Eastmoney gives breadth and board figures only for the latest session. For an earlier one they are gaps.
- The date in Eastmoney's limit-up reply is the date you asked for, not the session. A day with no
  limit-ups is therefore treated as a missing list.
- Eastmoney sometimes sends one empty reply. The script waits and tries once more. A second empty reply
  is treated as a block.
- Tencent's daily bars ignore the date range and return up to 640 bars, so the script trims them.
- The script limits how often it asks each source. Do not add faster loops or call the addresses by hand:
  the user has been rate-limited before.

## Testing

Run these from the repo root. They need Python 3.14 and `requests`, and they use made-up replies, not the
network.

```powershell
python -X utf8 maintainer_tests/test_market.py
```

```powershell
python -X utf8 maintainer_tests/test_logs.py .
```

```powershell
python -X utf8 maintainer_tests/test_gate.py .
```

Results on 2026-12-23: market 127, logs 52, gate 37, all passing. `overnight`, `board` and `close` were
also run on real data from the home PC on 2026-12-21. That `close` covered an earlier session, so
breadth and sector figures have not yet been seen in a full real run of `close`.

**The live test is not in git.** `live_tests/market_live_test.py` stays on the home PC on purpose. The user
runs it by hand with the VPN off and it saves its results to a file. One thing to check in it: the board
code for 白酒Ⅱ (BK1277) was written without being verified. `board --find 白酒` will show the right one.

`SYSTEM_WALKTHROUGH.md` is also only on the home PC. Nothing here depends on it.

## How the user likes to work

These come from Claude's memory on the home PC, which does not travel with the repo. Save them as memory
on the new computer.

- **Use the Edit tool for every change to a project file,** in small, readable pieces. The user reviews
  each edit. Never batch edits through a script. If an edit is rejected, stop and ask.
- **Outline first, then write, then a short debrief.** Wait for approval of the outline.
- **Plain wording.** When a line in a document is unclear, quote it and propose a rewrite. In chat, name
  the exact field, file or figure an option refers to, never "those fields" or "the safeguards".
- **Explain every numbered reference,** each time: "Item 13 (market data ingestion)".
- **The user's ideas are proposals to test, not orders.** Push back with evidence. Act on their decisions,
  and debate the rest.
- **Flag every change of logic** before making it.
- **No unnecessary lines in readmes.** Add a line only if the agent reading that file needs it there.
- **Test Python scripts for real** before calling them finished.
- Commit only when asked. The user does the pushing.
- Update this file only when asked.
- `CLAUDE.md`, `claudetodo.txt` and this file are in git on purpose during setup. Do not suggest removing
  them.
- Use they/them for the user.

## The computers

- **Home PC:** where Claude Code has been running, through a VPN. With the VPN off it sees the same kind
  of network as the OpenClaw workstation, but Claude Code cannot run then.
- **OpenClaw workstation:** a separate machine in mainland China with no VPN, where the system will run.
  Everything known about it is in `OPENCLAW_ENVIRONMENT.md`, which describes an older OpenClaw version.
- **The user's travel computer:** nothing is known about it yet. Check for Python 3.14 and `requests`
  first.

Never commit `openclaw.json`, credentials, or the `reference/` folder.
