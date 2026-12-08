---
name: logs
description: Add entries to the append-only logs (prediction log, market outcomes, daily market notes, market closes, notebook evidence, weekly reflections, run status, and each stock's trading_history.jsonl) and to run notes, and read recent log entries by date. Use it for every log entry and every run notes addition. Never use write on a log or on an existing run notes file.
---

# Logs

One script, `{baseDir}/logs.py`, run through `exec`. It adds to the end of a file, so it cannot erase
what is already there. It checks each entry against the log's readme, refuses duplicates, and fills
in `id` and `timestamp` for you.

Always run it as `python -X utf8 {baseDir}/logs.py <command> ...`, so Chinese text survives.
`--help` lists every command and option.

## Add a log entry

1. Write the entry as JSON to a new file in the `scratch` folder (`paths.json`), for example
   `~/.openclaw/tmp/outcome.json`. Any layout is fine. Leave out `id` and `timestamp`. To add several
   entries to the same log at once, write a JSON list of them.
2. Run:

   ```
   python -X utf8 {baseDir}/logs.py append --key "market outcomes" --file ~/.openclaw/tmp/outcome.json
   ```

   `--key` is the log's key in `paths.json`. On success it prints each new `id`, and deletes the
   entry file.

   A stock's trading history sits inside a folder key, so name the file with `--path`:

   ```
   python -X utf8 {baseDir}/logs.py append --key "stock profiles" --path 600519/trading_history.jsonl --file ~/.openclaw/tmp/day.json
   ```

To correct an outcome, add `--correction`, and say in `notes` what it corrects. To correct a
`market closes` entry, fill in its `corrects` field.

## Add to run notes

Write the text to a new file in the `scratch` folder, then:

```
python -X utf8 {baseDir}/logs.py append-notes --path morning/2026-12-08.md --file ~/.openclaw/tmp/phase1.md
```

`--path` is the file inside `run notes`. The first call creates the file and its folder.

## Read recent entries

```
python -X utf8 {baseDir}/logs.py recent --key "prediction log" --days 14
python -X utf8 {baseDir}/logs.py recent --key "market closes" --last 1
python -X utf8 {baseDir}/logs.py recent --key "daily market notes" --since 2026-12-07 --where type=summary
```

Entries are selected by `trading_date`. Each entry is printed on one line, under a line saying how
many were found. Add `--path` for a stock's trading history, as above.

## When it fails

Every problem is printed on its own `ERROR:` line, and nothing is written.

* **Exit code 1: the entry or the command was wrong.** Read the errors, fix the entry file with
  `edit` (it is kept after a failure), and run the same command again. At most two retries. A retry
  cannot add a duplicate: if the first attempt went through, it is refused.
* **If it says the entry is already there**, an earlier attempt wrote it. Skip it. Never use
  `--correction` or `corrects` to get past that: they are only for fixing a wrong entry.
* **Exit code 2: not the entry's fault**, such as a missing file or a write that could not be
  confirmed. Do not retry, and do not try to repair any file. Keep the entry in `run notes`, put the
  error in the operations message, and carry on, unless your program says to stop writing.

A `WARNING:` line means the entry was added, but something else needs the user, such as a broken line
already in the log. Do not try to fix it. Put the warning in the operations message.

Never fall back to `write` on a log. A missing entry can be added later; an overwritten log cannot be
recovered.
