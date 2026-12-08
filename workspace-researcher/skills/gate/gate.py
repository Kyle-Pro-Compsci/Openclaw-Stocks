#!/usr/bin/env python3
"""Start a program run: check and back up the shared files, decide GO or STOP, and prepare the run.

Run `python -X utf8 gate.py --help` to see the commands. The agent's instructions are in SKILL.md,
next to this file.

What it is for
--------------
Every program starts by running this. It moves the decisions a model handles badly out of the
programs and into code: which session a run covers, whether the run is already done, whether it is
too late, and what an earlier failed attempt left behind. It also keeps the system running when the
user is away: a damaged file is restored from the last good backup, and the run is told about it.

Commands
--------
  start --run <name>   the full gate for one run: check, decide, back up, prepare run notes
  check                only check the files, restoring any that are damaged (for the user)

The runs are morning, post_close, weekly_reflection, profile (with --stock <code>), and tuning.

What `start` does, in order
---------------------------
1. Check. paths.json, gate_settings.json, and the files named by `snapshot_keys` in gate settings
   must be readable UTF-8, free of git conflict markers, not empty, valid JSON for .json files, and
   start with a "# " title for .md files. A damaged one is restored from the newest backup that
   holds a good copy; the damaged copy is kept under backups/damaged/. With no good copy: STOP.
   Programs, readmes, and other files under workspace-researcher/ and shared_files/ are checked for
   conflict markers only; one found there is a STOP, since only the user can fix it. Broken lines in
   the logs are reported as warnings, because they block nothing.
2. Decide.
     morning            STOP if today has no session, if it is past the morning cutoff, or if
                        today's morning already did something others can see: the research report
                        in run notes, a prediction or note logged for today, or a run status entry
     post_close         the session is today's after the close time, otherwise the previous one.
                        STOP if market closes already has it
     weekly_reflection  the week is the most recent one whose sessions are all over.
                        STOP if weekly reflections already has its last session
     profile, tuning    always GO
3. Back up (GO only). Copy the checked files to backups/<date>_<time>_<run>/, and delete the oldest
   backups beyond `snapshots_to_keep`.
4. Prepare run notes (GO only). If the run's file already exists, an earlier attempt failed:
   move it aside to <name>.attempt1.md (or attempt2, ...), so this attempt starts a fresh file.

Output: the first line is `GO` or `STOP: <reason>`. The lines after it are facts for the run, then
any `WARNING:` lines. Exit codes: 0 GO, 1 STOP, 2 the gate itself failed (treat it as STOP).

Layout of this file, top to bottom
----------------------------------
  Stop, Gate          a STOP decision, and what one run of the gate collects
  Calendar            which days have a session, from market calendar
  problem_with        what, if anything, is wrong with one file
  repair              check one file, restoring it from a backup if it is damaged
  watched_files       the files named by snapshot_keys, expanded
  check_all           step 1 for every file
  decide_morning, decide_post_close, decide_weekly, decide_other
                      step 2, one function per kind of run
  back_up             step 3
  set_aside           step 4
  cmd_start, cmd_check, build_parser, main
                      the commands and the command line
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import traceback
from datetime import date, datetime, time as clock, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "logs"))
import logs as L  # noqa: E402  (the logs skill's script, for paths and reading logs)

GO, STOP, FAILED = 0, 1, 2
RUNS = ("morning", "post_close", "weekly_reflection", "profile", "tuning")
CONFLICT = re.compile(r"^(<{7}|>{7})(?: |$)", re.M)
SCANNED_SUFFIXES = {".md", ".json", ".py"}


class Stop(Exception):
    """The run must not go ahead. The message is the reason, written for the operations message."""


class Gate:
    def __init__(self, root: Path, now: datetime):
        self.root = root
        self.now = now
        self.backups = root / "backups"
        self.stamp = now.strftime("%Y-%m-%d_%H%M")
        self.warnings: list[str] = []
        self.facts: list[str] = []


# --------------------------------------------------------------------------- calendar


class Calendar:
    def __init__(self, path: Path, gate: Gate):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        self.closed = {
            str(year): {date.fromisoformat(d) for d in days}
            for year, days in (data.get("closed_weekdays") or {}).items()
        }
        self.gate = gate
        self.warned: set[str] = set()

    def is_session(self, day: date) -> bool:
        if day.weekday() >= 5:
            return False
        year = str(day.year)
        if year not in self.closed:
            if year not in self.warned:
                self.warned.add(year)
                self.gate.warnings.append(
                    f"market calendar has no {year}, so every weekday in {year} was treated as a session."
                )
            return True
        return day not in self.closed[year]

    def previous(self, day: date) -> date:
        for _ in range(60):
            day -= timedelta(days=1)
            if self.is_session(day):
                return day
        raise Stop("no session was found in the 60 days before today. Check market calendar.")


# --------------------------------------------------------------------------- step 1: check


def problem_with(path: Path) -> str | None:
    if not path.is_file():
        return "it is missing"
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        return "it is not UTF-8 text"
    if CONFLICT.search(text):
        return "it contains git conflict markers"
    if not text.strip():
        return "it is empty"
    if path.suffix == ".json":
        try:
            json.loads(text)
        except json.JSONDecodeError as e:
            return f"it is not valid JSON ({e.msg} at line {e.lineno})"
    elif path.suffix == ".md":
        first = next(line for line in text.splitlines() if line.strip())
        if not first.startswith("# "):
            return 'its first line is no longer a "# " title'
    return None


def snapshots(gate: Gate) -> list[Path]:
    """Backup folders, oldest first. Their names start with the date and time, so names sort in time order."""
    if not gate.backups.is_dir():
        return []
    return sorted(d for d in gate.backups.iterdir() if d.is_dir() and d.name != "damaged")


def repair(gate: Gate, path: Path) -> None:
    problem = problem_with(path)
    if problem is None:
        return
    rel = path.relative_to(gate.root)
    for snap in reversed(snapshots(gate)):
        good = snap / rel
        if good.is_file() and problem_with(good) is None:
            kept = ""
            if path.exists():
                dest = gate.backups / "damaged" / gate.stamp / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, dest)
                kept = f" The damaged copy is in backups/damaged/{gate.stamp}/."
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(good, path)
            gate.warnings.append(
                f"{rel.as_posix()} was damaged ({problem}). It was restored from the backup {snap.name}, "
                f"so any change made to it since then is lost.{kept} Tell the user: this needs looking at."
            )
            return
    raise Stop(f"{rel.as_posix()} is damaged ({problem}), and no backup holds a good copy. The user must fix it.")


def watched_files(gate: Gate, paths: dict, settings: dict) -> list[Path]:
    files: list[Path] = []
    for key in settings.get("snapshot_keys", []):
        target = L.resolve_key(gate.root, paths, key)
        if paths[key]["path"].endswith("/"):
            if target.is_dir():
                files += sorted(f for f in target.rglob("*") if f.is_file() and f.suffix != ".jsonl")
        else:
            files.append(target)
    unique: list[Path] = []
    for f in files:
        if f not in unique:
            unique.append(f)
    return unique


def check_all(gate: Gate):
    """Step 1. Returns (paths, settings, the checked files)."""
    shared = gate.root / "shared_files"
    repair(gate, shared / "paths.json")
    paths = L.load_paths(gate.root)
    settings_path = L.resolve_key(gate.root, paths, "gate settings")
    repair(gate, settings_path)
    settings = json.loads(settings_path.read_text(encoding="utf-8-sig"))

    files = [shared / "paths.json", settings_path] + watched_files(gate, paths, settings)
    for f in files[2:]:
        repair(gate, f)

    checked = set(files)
    backups = gate.backups.resolve()
    for folder in (gate.root / "workspace-researcher", shared):
        for f in sorted(folder.rglob("*")):
            if f in checked or not f.is_file() or backups in f.resolve().parents:
                continue
            if f.suffix in SCANNED_SUFFIXES:
                try:
                    text = f.read_bytes().decode("utf-8-sig", errors="replace")
                except OSError:
                    continue
                if CONFLICT.search(text):
                    raise Stop(
                        f"{f.relative_to(gate.root).as_posix()} contains git conflict markers. "
                        "The user must resolve them."
                    )
            elif f.suffix == ".jsonl":
                try:
                    _, broken, _, _ = L.read_log(f)
                except L.Refused as r:
                    gate.warnings.append(f"{f.relative_to(gate.root).as_posix()}: {r.problems[0]}")
                    continue
                if broken:
                    gate.warnings.append(
                        f"line {', '.join(map(str, broken))} of {f.relative_to(gate.root).as_posix()} is not "
                        "valid JSON. New entries can still be added; the user should look at it."
                    )
    return paths, settings, files


# --------------------------------------------------------------------------- step 2: decide


def hhmm(text: str, name: str) -> clock:
    try:
        return clock.fromisoformat(text)
    except (TypeError, ValueError):
        raise Stop(f'"{name}" in gate settings must be a time written like "08:45", not {text!r}.')


def entries(gate: Gate, paths: dict, key: str) -> list[dict]:
    return L.read_log(L.resolve_key(gate.root, paths, key))[0]


def decide_morning(gate, paths, settings, cal, runs):
    today = gate.now.date()
    gate.facts.append(f"session: {today}")
    if not cal.is_session(today):
        raise Stop(f"today, {today}, has no session.")
    cutoff = hhmm(settings.get("morning_cutoff"), "morning_cutoff")
    if gate.now.time() >= cutoff:
        raise Stop(
            f"it is {gate.now:%H:%M}, past the morning cutoff of {cutoff:%H:%M} in gate settings. The run could "
            "not log its predictions before the 09:15 open, so it is skipped. The next morning run covers what "
            "was missed."
        )
    day = str(today)
    done = []
    notes = runs / "morning" / f"{day}.md"
    if notes.is_file() and re.search(r"^## Research report", notes.read_text(encoding="utf-8-sig"), re.M):
        done.append("its research report is in today's run notes")
    if any(e.get("trading_date") == day for e in entries(gate, paths, "prediction log")):
        done.append("predictions are logged for today")
    if any(e.get("trading_date") == day for e in entries(gate, paths, "daily market notes")):
        done.append("notes are logged for today")
    if any(
        e.get("run") == "morning" and e.get("trading_date") == day and e.get("outcome") != "stopped"
        for e in entries(gate, paths, "run status")
    ):
        done.append("run status already has a morning entry for today")
    if done:
        raise Stop(
            "this morning's run already got partway or further: " + "; ".join(done) + ". A morning run is "
            "never repeated once anything has been logged or sent, so nothing is logged twice and the team "
            "gets no second report."
        )
    return f"morning/{day}.md"


def decide_post_close(gate, paths, settings, cal, runs):
    today = gate.now.date()
    close = hhmm(settings.get("close_time"), "close_time")
    if cal.is_session(today) and gate.now.time() >= close:
        session = today
    else:
        session = cal.previous(today)
    day = str(session)
    gate.facts.append(f"session: {day}" + ("" if session == today else " (a catch-up: today's session is not over, or today has none)"))
    closes = entries(gate, paths, "market closes")
    if any(e.get("trading_date") == day for e in closes):
        raise Stop(f"market closes already has {day}, so that session is recorded.")

    scored = {o.get("linked_prediction_id") for o in entries(gate, paths, "market outcomes")}
    due = [
        p.get("id") for p in entries(gate, paths, "prediction log")
        if isinstance(p.get("check_date"), str) and p["check_date"] <= day and p.get("id") not in scored
    ]
    gate.facts.append("predictions due: " + (", ".join(map(str, due)) if due else "none"))

    recorded = sorted(str(e.get("trading_date")) for e in closes if L.valid_date(e.get("trading_date")))
    if recorded:
        missing, d = [], date.fromisoformat(recorded[-1])
        while (d := d + timedelta(days=1)) < session:
            if cal.is_session(d):
                missing.append(str(d))
        shown = ", ".join(missing[:10]) + (f", and {len(missing) - 10} more" if len(missing) > 10 else "")
        gate.facts.append("sessions missing from market closes: " + (shown or "none"))
    else:
        gate.facts.append("sessions missing from market closes: none known (the log is empty)")

    found = (runs / "morning" / f"{day}.md").is_file()
    gate.facts.append(f"morning run notes for {day}: {'found' if found else 'not found'}")
    return f"post_close/{day}.md"


def decide_weekly(gate, paths, settings, cal, runs):
    today = gate.now.date()
    close = hhmm(settings.get("close_time"), "close_time")
    monday = today - timedelta(days=today.weekday())
    for _ in range(8):
        sessions = [monday + timedelta(days=i) for i in range(5) if cal.is_session(monday + timedelta(days=i))]
        if sessions and (sessions[-1] < today or (sessions[-1] == today and gate.now.time() >= close)):
            break
        monday -= timedelta(days=7)
    else:
        raise Stop("no finished week with sessions was found in the last eight weeks. Check market calendar.")
    first, last = str(sessions[0]), str(sessions[-1])
    gate.facts.append(f"week: {first} to {last}, {len(sessions)} sessions")
    gate.facts.append(f"session: {last}")
    if any(e.get("trading_date") == last for e in entries(gate, paths, "weekly reflections")):
        raise Stop(f"weekly reflections already has the week ending {last}, so that week is reviewed.")
    return f"weekly_reflection/{last}.md"


def decide_other(gate, run, stock):
    today = str(gate.now.date())
    gate.facts.append(f"date: {today}")
    if run == "profile":
        return f"profile/{today}_{stock}.md"
    return f"tuning/{today}.md"


# --------------------------------------------------------------------------- steps 3 and 4


def back_up(gate: Gate, files: list[Path], run: str, keep: int) -> str:
    folder = gate.backups / f"{gate.stamp}_{run}"
    n = 2
    while folder.exists():
        folder = gate.backups / f"{gate.stamp}_{run}_{n}"
        n += 1
    for f in files:
        dest = folder / f.relative_to(gate.root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dest)
    for old in snapshots(gate)[:-keep] if keep > 0 else []:
        shutil.rmtree(old, ignore_errors=True)
    return f"backup: {folder.name}, {len(files)} files"


def set_aside(runs: Path, rel: str) -> str:
    path = runs / rel
    if not path.exists():
        return f"run notes: {rel}"
    n = 1
    while (dest := path.with_name(f"{path.stem}.attempt{n}{path.suffix}")).exists():
        n += 1
    path.rename(dest)
    moved = dest.relative_to(runs).as_posix()
    return f"run notes: {rel} (an earlier attempt's file was moved to {moved}; do not use it)"


# --------------------------------------------------------------------------- commands


def report(first: str, gate: Gate) -> None:
    print(first)
    for line in gate.facts:
        print(line)
    for w in gate.warnings:
        print(f"WARNING: {w}")


def cmd_start(args, gate: Gate) -> int:
    if args.run == "profile" and not (args.stock and re.fullmatch(r"[0-9A-Za-z.]+", args.stock)):
        raise Stop("the profile run needs --stock with the stock's bare code, such as --stock 600519.")
    gate.facts.append(f"run: {args.run}")
    try:
        paths, settings, files = check_all(gate)
        runs = L.resolve_key(gate.root, paths, "run notes")
        cal = Calendar(L.resolve_key(gate.root, paths, "market calendar"), gate)
        if args.run == "morning":
            notes = decide_morning(gate, paths, settings, cal, runs)
        elif args.run == "post_close":
            notes = decide_post_close(gate, paths, settings, cal, runs)
        elif args.run == "weekly_reflection":
            notes = decide_weekly(gate, paths, settings, cal, runs)
        else:
            notes = decide_other(gate, args.run, args.stock)
    except Stop as stop:
        report(f"STOP: {stop}", gate)
        return STOP
    keep = int(settings.get("snapshots_to_keep", 30))
    gate.facts.append(back_up(gate, files, args.run, keep))
    gate.facts.append(set_aside(runs, notes))
    report("GO", gate)
    return GO


def cmd_check(args, gate: Gate) -> int:
    try:
        check_all(gate)
    except Stop as stop:
        report(f"PROBLEM: {stop}", gate)
        return STOP
    report("OK: every checked file is readable.", gate)
    return GO


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise L.Refused(f"{message}. Run with --help to see the commands and their options.")


def build_parser() -> Parser:
    parser = Parser(
        prog="gate.py",
        description="Start a program run: check and back up the shared files, decide GO or STOP, prepare run notes.",
        epilog="examples:\n  python -X utf8 gate.py start --run post_close\n"
               "  python -X utf8 gate.py start --run profile --stock 600519\n  python -X utf8 gate.py check\n",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--root", help="the OpenClaw folder (default: found from where this script is)")
    sub = parser.add_subparsers(dest="command", required=True, parser_class=Parser, metavar="command")
    p = sub.add_parser("start", help="the gate for one run")
    p.add_argument("--run", required=True, choices=RUNS, help="the program's run name")
    p.add_argument("--stock", help="for the profile run: the stock's bare code")
    p.set_defaults(func=cmd_start)
    p = sub.add_parser("check", help="only check the files, restoring any that are damaged")
    p.set_defaults(func=cmd_check)
    return parser


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    try:
        args = build_parser().parse_args(argv)
        root = Path(args.root).expanduser().resolve() if args.root else L.default_root()
        gate = Gate(root, L.now_shanghai())
        return args.func(args, gate)
    except Stop as stop:
        print(f"STOP: {stop}")
        return STOP
    except L.Refused as refusal:
        print("STOP: the gate could not run: " + " ".join(refusal.problems))
        return FAILED
    except Exception:
        print("STOP: the gate failed unexpectedly. Do not do the run; put this output in the operations message.")
        print("Technical detail, for the user:")
        traceback.print_exc(file=sys.stdout)
        return FAILED


if __name__ == "__main__":
    sys.exit(main())
