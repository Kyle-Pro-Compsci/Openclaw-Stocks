# Run notes guide

Rules for the files in this folder. Read this at the start of any program that keeps a `run notes`
file.

## What a run notes file is

Each run keeps one working file here. It holds the run's findings, with exact figures and sources,
so they survive if the session is **compacted** — older parts of a long session summarised to save
space, which can lose exact figures and sources.

It is not a log. Only the run that wrote it reads its contents, along with the user reviewing that
run afterwards. Another run may check whether the file exists, to see whether that run happened.

## Where each run's file goes

Each kind of run has its own folder, named after the run:

`<run name>/<YYYY-MM-DD>.md`, inside `run notes`, using the Shanghai date.

Every program states its run name in a `Run name:` line under its title. If a program can run
several times a day on different subjects, it also states a detail to add after the date. For
example:

* `morning/2026-10-15.md` — `morning_research.md` creates it, and `morning_analysis.md` continues it
  in the same session;
* `profile/2026-10-15_688776.md` — `new_stock_profile.md`, one file per stock.

A program whose `Run name:` line says it **continues** a run never creates a file. It opens the file
the earlier program created. If that file is missing, say so in the operations message.

## Rules for every run

* **Add to the file only with the `logs` skill's `append-notes`.** It creates the file and its
  folder on first use, and never overwrites.
* **Start the run with a heading** naming the run, the date, and the time it started, unless your
  program continues a run. The file is always new: if an earlier attempt left one, the `gate` skill
  has already moved it aside. Never read a moved-aside `.attempt` file.
* **At the end of each phase, add that phase's findings**, each with its source name, date, and
  link.
* **Copy figures exactly** as the source states them. Do not round or paraphrase.
* **When you need an earlier finding, read it from this file** rather than relying on memory. If
  memory and the file disagree, the file wins.
* **At the end of each phase, write `Next: Phase N`** here, then re-read that phase's section of the
  program you are running before starting it. Compaction can summarise the program's own
  instructions away, not only the findings.
* **When you see a `READ-CHECK` token** in any file, record it here straight away, on its own line
  starting `Read-check:`. The run's final token list is built from those lines, not from memory.

## What each program adds

Each program states its run name, the sections it writes beyond these rules, and whether it
holds back file writes until a later phase. For example, `morning_research.md` notes *write
candidates* in Phases 1–4 and writes nothing else until Phase 5.

## Format

```markdown
# Morning run 2026-10-15, started 07:30

Read-check: RC-EXAMPLE-0000

## Phase 1 — Macro
### Findings
- Brent +5.2% overnight on reports of a tanker seizure near Hormuz (Reuters, 2026-10-15 03:10 CST, <link>)

Next: Phase 2
```

<!-- READ-CHECK: RC-RUNS-D6K3 -->
