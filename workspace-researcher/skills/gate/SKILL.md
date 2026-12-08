---
name: gate
description: Start every program run with this, in Phase 0, before anything else. It checks and backs up the shared files, says whether the run should go ahead (GO, or STOP with the reason), works out the session the run covers, and sets aside the run notes of an earlier failed attempt.
---

# Gate

One script, `{baseDir}/gate.py`, run through `exec`:

```
python -X utf8 {baseDir}/gate.py start --run post_close
```

`--run` is the program's run name: `morning`, `post_close`, `weekly_reflection`, `profile`, or
`tuning`. The profile run also needs the stock's bare code: `--run profile --stock 600519`.

## Reading the answer

* **First line `GO`:** go ahead. The lines after it are facts for the run, such as `session:` and
  `run notes:`. Use them instead of working these things out yourself, and make them the first thing
  you add to `run notes`.
* **First line `STOP: <reason>`:** do not do the run. End it as `research_playbook.md` →
  *Operations message* says, with the outcome `stopped` and the gate's reason, then stop.
* **Anything else,** such as an error: treat it as `STOP`, and quote the output in the operations
  message.
* **`WARNING:` lines,** after either answer: put each one in the operations message. A warning that a
  file was restored is the most important thing in that message.

Run the gate once, at the start of the run. Do not run it again to get a different answer, and never
change `gate settings` or anything in the backups folder.

`check` (`python -X utf8 {baseDir}/gate.py check`) only checks the files. It is for the user.
