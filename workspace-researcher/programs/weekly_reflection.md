# Weekly Reflection

Run name: weekly_reflection

## Purpose

Look back over one week of trading to make the system's **analysis** better. It does three things:

1. scores the week, and works out *why* calls went right or wrong;
2. thinks freely about how the market and the tracked stocks behave, and keeps `market notebook` and
   each stock's claims about what moves it;
3. turns what has proven durable into `learned research lessons`.

It also keeps the slow parts of `market state`: each index's trend, the weekly consensus, and the
researcher's weekly view. It reviews the episodes the daily runs opened.

It runs once a week, at the weekend, after the last session's post-close run. It is the only run that
draws lessons. The daily runs record and score, so that a week of evidence builds up first.

## Scope

This program does not:

* make predictions, or update sectors — the daily runs do that;
* change anything in a stock profile except `why_it_moves`, `news_filter`, `how_it_trades` (but not its
  `key_levels`), and `change_log`;
* do the coming week's research — that is `weekly_research.md`;
* change any program, readme, or `AGENTS.md`. It reports problems it noticed, and the user decides.

## Where the rules live

| Step | Rules |
|---|---|
| Log formats, verdicts, the `notebook:` prefix and tags | `logs readme` |
| Notebook entries, statuses, rules of evidence; notebook or profile? | the header of `market notebook` |
| A stock's claims and their labels | `stock profiles readme` → *Checking what moves the stock* |
| Lesson format, and how to change a lesson | the header of `learned research lessons` |
| Trend, episodes, consensus, weekly view, state stamp | `market state readme` |
| Independent judgment | `research_playbook.md` → *Self Thinking* |
| Sources, for any search | `source guide` |
| Which week this run covers, and whether it is already reviewed | the `gate` skill, which reads `market calendar` |

## Run notes

Keep a `run notes` file following `runs readme`. This run's file is
`weekly_reflection/<YYYY-MM-DD>.md`, using the date of the week's last session.

Work in Phases 1–7 and record everything in `run notes`. Change the shared files only in Phase 8.

## Phase 0: Setup

1. **Run the gate** (the `gate` skill, `--run weekly_reflection`). If its first line is not `GO`, end
   the run as `research_playbook.md` → *Operations message* says, with the outcome `stopped` and the
   gate's reason, and stop. Otherwise it gives the week: the most recent one whose sessions are all
   over, with its first and last session.
2. **Create the `run notes` file,** and add the gate's facts to it first. Read `logs readme`.
3. **Read the week.** Read the logs with the `logs` skill's `recent` command, using `--since` and
   `--until` for the week's first and last session.
   * `prediction log` and `market outcomes` — every prediction with a `check_date` in the week, and
     its outcome;
   * `market closes` — the week's sessions, including each day's swings, consensus, and working
     hypothesis;
   * `market state`, in full;
   * `daily market notes` — the week's entries;
   * `learned research lessons` and `market notebook`, in full, and the recent `notebook evidence`;
   * for each `active` stock, and each `passive` stock that had a notable day this week:
     `stock_profile.json`, and the week's entries in its `trading_history.jsonl`;
   * `run status` — how each of the week's runs went.
4. **Note what is missing:** sessions with no `market closes` entry, and predictions that were due but
   have no outcome. These are findings too.

## Phase 1: Score the week

List the week's scored predictions in `run notes`, one line each: `id`, target, `horizon`, `verdict`,
`thesis_held`, `self_directed`. Do not re-rate any `confidence`.

Sort them into this grid, writing the ids in each box so the counts can be checked:

| | Reasoning held (`yes`) | Reasoning did not hold (`no`) |
|---|---|---|
| **`hit`** | **Sound hit** | **Lucky hit** |
| **`miss`** | **Unlucky miss** | **Plain miss** |

Then list separately: `partial`, `unscoreable`, and any hit or miss where `thesis_held` is `unclear`.
Last, count hits out of the total for scripted and for self-directed predictions.

A week is a small sample. With fewer than about five predictions in a group, report the count and
draw nothing from it.

## Phase 2: Find out why

**Sound hits:** what made the call work? Say whether it was a way of thinking that could be repeated,
or only that day's circumstances. A hit on something that happens most days proves little.

**Everything else:** decide the main reason:

| Reason | Meaning |
|---|---|
| Missed information | It was available before the call, and we did not find or use it |
| Reasoning | We had the facts and drew the wrong conclusion |
| Weighing | We saw the right factors and judged the wrong one to matter most |
| Timing | The cause worked, but sooner or later than we said |
| Size | The cause worked, but less strongly than we said |
| New event | Something happened afterwards that could not have been known |
| Badly formed | The prediction could not be settled as written |

Say what, if anything, would have led to a better call. "Nothing would have" is an honest answer. For
a lucky hit, say what really moved the market.

Then look across the week, and at earlier entries in `weekly reflections`. One miss is noise. The same
kind of miss three times is a pattern.

## Phase 3: How views aged

For each `kind: view` note from the week and the week before, compare it with `market closes`: borne
out, contradicted, or too early to say. Could it have been stated precisely enough to be a
prediction? If that keeps being yes, it is a finding.

## Phase 4: Think freely about the market

Step back from scores. This is open thinking: follow what interests you, and disagree with the rest
of the system if you see reason to.

1. **Write the week in your own words** — a few sentences on what kind of week it was, what the market
   seemed to care about, and what surprised you.
2. **Collect ideas:** the week's `notebook:` notes; anything from Phases 2 and 3; and your own. Read
   `market background` if you want a prompt. Ask in particular:
   * Did something move together, or in sequence, that nobody connected?
   * What was the state doing, and what might it want?
   * Who seemed to be buying and selling, and why?
   * What should have moved the market, and did not?
3. **Go through the stocks, one at a time,** with the market ideas in mind. Compare the week with what
   each profile claims moves it: what was confirmed, what was contradicted, what is new?
4. **Connect the two:**
   * Did several stocks show the same thing? It may be an idea for the notebook.
   * Does a notebook idea only ever fit one stock? It belongs in that stock's profile.
   * Did a stock break a pattern the rest followed? That says something about the stock, or about the
     pattern.
5. **Follow up with at most five searches**, where a fact would strengthen or sink an idea.

Use your judgment about what is worth keeping. A quiet week may produce nothing. A strange or
half-formed idea is welcome, as a `hunch`.

## Phase 5: The market state

This comes before the notebook and lessons, so that everything written this run carries the same
state stamp. Read `market state readme`, and note write candidates.

1. **Trend.** For each index with a row in `market state`, look at its weekly closes, from
   `market closes` and, where that does not go back far enough, dated index history. Have its *Would
   signal a change* conditions been met, or has it moved 20% or more from its last turning point? If
   so, note a candidate for the new trend, its driver, and new *Would signal a change* conditions.
   Check *Move now* either way. If *Possible trend change* is set, decide it, and note a candidate to
   reset it to `none`.
2. **Episodes.** Is each open episode still driving the market? Did the week have one that the daily
   runs did not open? Then check each episode that ended in the last two weeks: is the market reacting
   to its event again? Note candidates to end an episode, or to open one, including a follow-up to an
   ended one.
3. **Weekly consensus.** Use one search for a weekly round-up of broker strategists' views, from a
   source rated in `source guide`. Note a candidate for *Consensus*. If no round-up for this week is
   out yet, note no candidate, and record `not found` for the week.
4. **Compare the three views.** Set the week's daily consensus and working hypotheses beside what the
   prices did. Where did they disagree, and which was closer to what happened next? Note it for the
   report. If the same thing keeps happening, it is an idea for the notebook in Phase 6.
5. **Weekly view.** Write it as the readme describes. Take a position, including where you differ
   from the numbers and the consensus.
6. **State stamp.** Note the new stamp. Use it for every lesson and notebook entry written in this run.

## Phase 6: Prepare the notebook and profile changes

Note write candidates. For the notebook, following its header:

1. **New entries** from Phase 4, and their `origin` evidence.
2. **New evidence** for existing entries, for and against. Include the outcomes of predictions that
   carry an entry's tag.
3. **One deliberate counter-check.** Pick an active entry that you find convincing, and look for
   evidence against it.
4. **Status changes**, with the reason: promoted, merged, or retired.
5. **The week in your own words**, for *The last few weeks*.

For each stock's claims, following `stock profiles readme`:

6. **New claims**, labelled `[hunch: <date>]`.
7. **Upgrades to `[observed]`**, and claims to remove, each with its line for `change_log`.

## Phase 7: Choose lessons

A lesson is a rule that would change a future decision. Most weeks should produce few or none.

**Add a lesson when** it has recurred, or cost something significant once; it says what to do
differently; and no existing lesson covers it. A notebook entry can graduate when it has become a
dependable rule about how to research or analyse.

**Do not add** a one-off, a market fact, or something the playbook or a readme already says.

Check existing lessons against the week: did any help, or turn out wrong? If a lesson was contradicted,
note a candidate to mark it. If there are more than about 30 valid lessons, note which overlap.

## Phase 8: Write

1. **Read `run notes` in full.** Work from it, not from memory.
2. **A run that stopped partway may have made some of these changes.** Before each write, check it
   is not already there. For `weekly reflections`, the `logs` skill does this itself: if it refuses
   the entry as already there, skip it.
3. **Write, in this order:**
   1. **`market state`** — the candidates from Phase 5, by `edit` only, one section at a time, with a
      line in *Changes* for each change the readme says needs one.
   2. **`notebook evidence`** — the evidence from Phase 6, one line each.
   3. **`market notebook`** — the candidates from Phase 6, by `edit` only. Count the `Evidence` line
      from `notebook evidence`.
   4. **stock profiles** — the claim changes from Phase 6, by `edit` only, one field at a time.
   5. **`learned research lessons`** — the candidates from Phase 7, as its header describes.
   6. **`weekly reflections`, last** — one entry for the week, including the weekly view, the weekly
      consensus, and the state stamp. It marks the week as done.
4. **If any write fails with exit code 2, stop writing.** Do not write `weekly reflections`, and do
   not send the report in Phase 9: go straight to the operations message, with the outcome
   `incomplete` and the next step "rerun `weekly_reflection.md`".
5. **Record in `run notes`** what you wrote, and anything you could not write.

## Phase 9: Report

Send a report to the team group (`TOOLS.md`), only once `weekly reflections` is written. Open with
3–4 lines: the week's score, and the most useful thing learned.

1. **Score** — the grid from Phase 1 with its counts, and the calls in each box.
2. **Why** — what made the sound hits work, what the misses had in common, and what would have helped.
3. **Views** — how they aged.
4. **Market state** — each index's trend and any change, the episodes, the consensus, and the weekly
   view. Then where the three views disagreed this week, and which was closer.
5. **Lessons** — added and struck. If there were none, say so. Do not invent one to show progress.
6. **Notebook and stocks** — new entries, new stock claims, and status changes, one line each,
   presented as hypotheses.
7. **For next week** — what `weekly_research.md` or the morning runs should look into.

Keep facts, interpretation, and uncertainty apart, as in every report.

Then end the run as `research_playbook.md` → *Operations message* says. Under **Problems**, add
what the week showed: instructions that were unclear or contradicted each other, sources that failed
more than once, and runs that did not happen or had problems, from `run status`. Facts only, for the
user to act on. Build the `Read-checks:` line from the `Read-check:` lines in `run notes`.

<!-- READ-CHECK: RC-WEEKREF-B6T4 -->
