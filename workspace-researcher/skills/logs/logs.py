#!/usr/bin/env python3
"""Add entries to the append-only logs and run notes, and read recent log entries.

Run `python -X utf8 logs.py --help` to see the commands. The agent's instructions are in SKILL.md,
next to this file.

What it is for
--------------
OpenClaw's `write` replaces a whole file and it has no append, so one mistake could erase a log.
This script only ever adds to the end of a file. Before adding, it checks each entry against the
field table in the log's readme, refuses duplicates, refuses a prediction once its session has
opened, and fills in `id` and `timestamp`. It writes everything or nothing, then reads the file back
to confirm. The gate skill (../gate/gate.py) borrows its path and log-reading functions.

Commands
--------
  append        add one entry, or a list of entries, to a .jsonl log
  append-notes  add text to a run notes file, creating the file and its folder if needed
  recent        print a log's entries, chosen by trading_date (--days, --since, --until, --last, --where)

Exit codes
----------
  0  success
  1  the entry or the command was wrong: fix it and run the command again
  2  a problem that is not the entry's fault: do not retry, report it

Layout of this file, top to bottom
----------------------------------
  now_shanghai     the current Shanghai time (tests can fix it)

Paths
  default_root     the OpenClaw folder, found from where this script sits
  load_paths       reads shared_files/paths.json
  resolve_key      turns a paths.json key into a real path; refuses anything outside shared_files
  resolve_log      the log a command works on: the key's file, or --path inside a folder key
  find_readme      the readme that owns a log: the nearest *_readme.md in its folder or above it
  resolve_input    checks the agent's entry file exists
  read_text_input  reads the entry file as UTF-8 and refuses an empty one

The readme
  split_row        splits one markdown table row into cells
  read_schema      finds the log's section (a heading naming its file) and reads its field table,
                   and the id prefix from the id row's example

The log file
  read_log         reads a log: the good entries, the numbers of broken lines, the line ending used
  json_type, type_ok, valid_date
                   small checks used by check_entry
  check_entry      checks one entry: unknown or missing fields, dates, timestamp, id, value types
  without_auto     an entry without id and timestamp, to compare entries
  duplicate_problems
                   the duplicate rules for each log (one outcome per prediction, one close per
                   session, one history entry per day, one prediction per target and horizon, and
                   so on). Each rule compares fields, not wording
  hindsight_problem
                   refuses a prediction once its session has opened (09:15)
  next_id          the next free id number for a prefix and date
  append_bytes     adds text to the end of a file; if the file is locked, waits and retries once,
                   but only if nothing was written the first time

Commands
  cmd_append, cmd_append_notes, cmd_recent
                   one function per command, using the pieces above

Command line
  Parser, build_parser
                   the command-line options; a bad option becomes an exit code 1 message
  main             runs a command and turns every problem into ERROR: lines and an exit code
"""
from __future__ import annotations

import argparse
import codecs
import difflib
import json
import os
import re
import sys
import time
import traceback
from datetime import date, datetime, time as clock, timedelta, timezone
from pathlib import Path

SHANGHAI = timezone(timedelta(hours=8))  # China has no daylight saving time
MARKET_OPEN = clock(9, 15)  # the opening auction starts; a prediction logged after this has hindsight
ROOT_PREFIX = "~/.openclaw/"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+08:00$")
AUTO_FIELDS = ("id", "timestamp")

OK, ENTRY_ERROR, SYSTEM_ERROR = 0, 1, 2

FOOTER = {
    ENTRY_ERROR: "Nothing was written. Fix the entry or the command, and run it again (at most twice).",
    SYSTEM_ERROR: (
        "Nothing was written. This is not a problem with the entry, so do not retry. Keep the entry "
        "in run notes, put this error in the operations message, and carry on."
    ),
}

JSON_TYPES = {"string": str, "number": (int, float), "boolean": bool, "array": list, "object": dict}


class Refused(Exception):
    """A problem found before anything was written."""

    def __init__(self, problems, code=ENTRY_ERROR):
        super().__init__(problems)
        self.problems = [problems] if isinstance(problems, str) else list(problems)
        self.code = code


def now_shanghai() -> datetime:
    """The current Shanghai time. Tests can fix it with the OPENCLAW_TEST_NOW environment variable."""
    fixed = os.environ.get("OPENCLAW_TEST_NOW")
    if fixed:
        return datetime.fromisoformat(fixed).astimezone(SHANGHAI)
    return datetime.now(SHANGHAI)


# --------------------------------------------------------------------------- paths


def default_root() -> Path:
    # This file lives in <root>/workspace-researcher/skills/logs/
    return Path(__file__).resolve().parent.parents[2]


def load_paths(root: Path) -> dict:
    path = root / "shared_files" / "paths.json"
    if not path.is_file():
        raise Refused(f"paths.json was not found at {path}.", SYSTEM_ERROR)
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise Refused(f"paths.json is not valid JSON ({e}).", SYSTEM_ERROR)


def resolve_key(root: Path, paths: dict, key: str) -> Path:
    if key not in paths:
        close = difflib.get_close_matches(key, list(paths), n=3)
        hint = f" Did you mean {' or '.join(repr(c) for c in close)}?" if close else ""
        raise Refused(f'"{key}" is not a key in paths.json.{hint}')
    raw = paths[key].get("path", "")
    if not raw.startswith(ROOT_PREFIX):
        raise Refused(f'The path for "{key}" in paths.json does not start with {ROOT_PREFIX}.', SYSTEM_ERROR)
    path = (root / raw[len(ROOT_PREFIX):]).resolve()
    shared = (root / "shared_files").resolve()
    if shared not in path.parents:
        raise Refused(f'"{key}" points outside shared_files. This script only works inside shared_files.')
    return path


def resolve_log(root: Path, paths: dict, key: str, rel: str | None) -> Path:
    """The log a command works on: the key's own file, or with --path, a file inside the key's folder."""
    base = resolve_key(root, paths, key)
    is_folder = paths[key]["path"].endswith("/")
    if rel is None:
        if is_folder:
            raise Refused(
                f'"{key}" is a folder. Add --path to name the log inside it, '
                'such as --path 600519/trading_history.jsonl.'
            )
        return base
    if not is_folder:
        raise Refused(f'"{key}" is a single file, so leave out --path.')
    rel = rel.replace("\\", "/")
    if rel.startswith("/") or ":" in rel or ".." in Path(rel).parts:
        raise Refused(f'--path "{rel}" must be a path inside {key}, such as 600519/trading_history.jsonl.')
    path = (base / rel).resolve()
    if base not in path.parents:
        raise Refused(f'--path "{rel}" points outside {key}.')
    return path


def find_readme(root: Path, log: Path) -> Path:
    """The readme that owns a log: the *_readme.md in its folder, or the nearest folder above it."""
    shared = (root / "shared_files").resolve()
    folder = log.parent
    while folder == shared or shared in folder.parents:
        found = sorted(folder.glob("*_readme.md"))
        if len(found) > 1:
            names = ", ".join(f.name for f in found)
            raise Refused(f"{folder.name} has more than one readme ({names}), so the format is unclear.", SYSTEM_ERROR)
        if found:
            return found[0]
        folder = folder.parent
    raise Refused(f"No readme was found for {log.name}, so the entry cannot be checked.", SYSTEM_ERROR)


def resolve_input(p: str) -> Path:
    path = Path(os.path.expanduser(p))
    if not path.is_file():
        raise Refused(f"The file {path} was not found. Write the entry to a file in the scratch folder first.")
    return path


def read_text_input(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise Refused(f"The file {path} is not UTF-8 text.")
    if not text.strip():
        raise Refused(f"The file {path} is empty.")
    return text


# --------------------------------------------------------------------------- the readme


def split_row(line: str) -> list[str]:
    cells = re.split(r"(?<!\\)\|", line.strip())
    return [c.strip().replace("\\|", "|") for c in cells[1:-1]]


def read_schema(readme: Path, log_name: str):
    """Return ({field: (types, description)} in readme order, id prefix) for one log. The log's
    section is the heading that names its file, at any level, e.g. "## prediction_log.jsonl"."""
    lines = readme.read_text(encoding="utf-8-sig").splitlines()
    heading = re.compile(r"^(#{2,6})\s+`?" + re.escape(log_name) + r"`?\s*$")
    start, level = None, 0
    for i, line in enumerate(lines):
        if match := heading.match(line.strip()):
            start, level = i, len(match.group(1))
            break
    if start is None:
        raise Refused(f'{readme.name} has no section headed "{log_name}", so the entry cannot be checked.', SYSTEM_ERROR)

    fields: dict[str, tuple[set[str], str]] = {}
    in_table = False
    for line in lines[start + 1:]:
        if (match := re.match(r"^(#{1,6})\s", line)) and len(match.group(1)) <= level:
            break
        stripped = line.strip()
        if not stripped.startswith("|"):
            if in_table:
                break
            continue
        cells = split_row(stripped)
        if not in_table:
            in_table = bool(cells) and cells[0].lower() == "field"
            continue
        if not cells or re.fullmatch(r"[-: ]+", cells[0]):
            continue
        types = {t.strip() for t in cells[1].split("|")} if len(cells) > 1 else set()
        fields[cells[0].strip("`")] = (types, cells[2] if len(cells) > 2 else "")

    if not fields:
        raise Refused(f'The field table for {log_name} in {readme.name} could not be read.', SYSTEM_ERROR)
    match = re.search(r"`([a-z]+)-\d{8}-\d{3}`", fields.get("id", (set(), ""))[1])
    if not match:
        raise Refused(f'The id example for {log_name} in {readme.name} could not be read.', SYSTEM_ERROR)
    return fields, match.group(1)


# --------------------------------------------------------------------------- the log file


def read_log(path: Path):
    """Return (entries, broken line numbers, line ending, ends with a line break)."""
    if not path.exists():
        return [], [], "\n", True
    data = path.read_bytes()
    if data.startswith(codecs.BOM_UTF8):
        data = data[len(codecs.BOM_UTF8):]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Refused(f"{path.name} is not UTF-8 text.", SYSTEM_ERROR)
    ending = "\r\n" if "\r\n" in text else "\n"
    entries, broken = [], []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            broken.append(number)
            continue
        if isinstance(obj, dict):
            entries.append(obj)
        else:
            broken.append(number)
    return entries, broken, ending, text == "" or text.endswith("\n")


def json_type(value) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    for name, kind in JSON_TYPES.items():
        if isinstance(value, kind):
            return name
    return type(value).__name__


def type_ok(value, types: set[str]) -> bool:
    known = [t for t in types if t in JSON_TYPES]
    if value is None or not known:
        return True
    return json_type(value) in known


def valid_date(text) -> bool:
    if not isinstance(text, str) or not DATE_RE.match(text):
        return False
    try:
        date.fromisoformat(text)
        return True
    except ValueError:
        return False


def check_entry(obj, fields, prefix, where, label) -> list[str]:
    if not isinstance(obj, dict):
        return [f"{label} must be a JSON object, {{ ... }}, not {json_type(obj)}."]
    problems = []
    for key in obj:
        if key not in fields:
            close = difflib.get_close_matches(key, list(fields), n=1)
            hint = f' Did you mean "{close[0]}"?' if close else ""
            problems.append(f'{label}: unknown field "{key}".{hint} The fields are listed in {where}.')
    for key in fields:
        if key not in obj and key not in AUTO_FIELDS:
            problems.append(f'{label}: missing field "{key}" ({where}). If it is genuinely unknown, use null.')
    if "trading_date" in fields and "trading_date" in obj and not valid_date(obj["trading_date"]):
        problems.append(f'{label}: "trading_date" must be a real date written like "2026-12-08".')
    stamp = obj.get("timestamp")
    if stamp is not None and not (isinstance(stamp, str) and TIMESTAMP_RE.match(stamp)):
        problems.append(
            f'{label}: "timestamp" must look like "2026-12-08T15:41:00+08:00". Leave it out to use the current time.'
        )
    given_id = obj.get("id")
    if given_id is not None:
        expected = f"{prefix}-{str(obj.get('trading_date', '')).replace('-', '')}-"
        if not (isinstance(given_id, str) and re.fullmatch(re.escape(expected) + r"\d{3}", given_id)):
            problems.append(f'{label}: "id" must look like "{expected}001". Leave it out and the script assigns one.')
    for key, value in obj.items():
        if key in fields and key not in ("trading_date", "timestamp", "id") and not type_ok(value, fields[key][0]):
            wanted = " or ".join(sorted(t for t in fields[key][0] if t in JSON_TYPES or t == "null"))
            problems.append(f'{label}: "{key}" should be {wanted}, not {json_type(value)}.')
    return problems


def without_auto(entry: dict) -> dict:
    return {k: v for k, v in entry.items() if k not in AUTO_FIELDS}


def duplicate_problems(entry, existing, log_name, correction, label) -> list[str]:
    problems = []
    day = entry.get("trading_date")
    same_day = [e for e in existing if e.get("trading_date") == day]

    if entry.get("id") is not None and any(e.get("id") == entry["id"] for e in existing):
        problems.append(f'{label}: the id "{entry["id"]}" is already used. Leave "id" out and the script assigns one.')

    if log_name == "market_outcomes.jsonl" and not correction:
        linked = entry.get("linked_prediction_id")
        earlier = [e.get("id") for e in existing if e.get("linked_prediction_id") == linked]
        if linked and earlier:
            problems.append(
                f"{label}: prediction {linked} already has an outcome ({', '.join(map(str, earlier))}). "
                "If an earlier attempt wrote it, skip this entry. Only to fix a wrong outcome, add "
                '--correction to the command and say what it corrects in "notes".'
            )
    elif log_name == "market_closes.jsonl" and same_day and not entry.get("corrects"):
        problems.append(
            f"{label}: market closes already has an entry for {day} ({same_day[-1].get('id')}). "
            'If an earlier attempt wrote it, skip this entry. Only to fix a wrong entry, fill in "corrects".'
        )
    elif log_name == "weekly_reflections.jsonl" and same_day:
        problems.append(f"{label}: weekly reflections already has an entry for the week ending {day}.")
    elif log_name == "trading_history.jsonl" and same_day:
        problems.append(f"{label}: this stock's trading history already has an entry for {day}.")
    elif log_name == "daily_market_notes.jsonl" and entry.get("type") == "summary":
        if any(e.get("type") == "summary" for e in same_day):
            problems.append(f"{label}: daily market notes already has a summary note for {day}.")
    elif log_name == "prediction_log.jsonl":
        same = [
            e.get("id") for e in same_day
            if (e.get("target_name"), e.get("horizon")) == (entry.get("target_name"), entry.get("horizon"))
        ]
        if same:
            problems.append(
                f"{label}: a prediction for {entry.get('target_name')}, horizon {entry.get('horizon')}, on {day} "
                f"is already logged ({', '.join(map(str, same))}). If an earlier attempt wrote it, skip this entry. "
                "Do not log a second call on the same target and horizon: it would contradict the first."
            )

    core = without_auto(entry)
    if not problems and any(without_auto(e) == core for e in existing):
        problems.append(f"{label}: an identical entry is already in the log.")
    return problems


def hindsight_problem(entry, log_name, now, label) -> list[str]:
    """A prediction may only be logged before its session opens. After that it would be scored with
    hindsight, which would corrupt the record the weekly review learns from."""
    if log_name != "prediction_log.jsonl" or not valid_date(entry.get("trading_date")):
        return []
    opens = datetime.combine(date.fromisoformat(entry["trading_date"]), MARKET_OPEN, tzinfo=SHANGHAI)
    if now < opens:
        return []
    return [
        f"{label}: predictions for the {entry['trading_date']} session can only be logged before it opens at "
        f"{MARKET_OPEN:%H:%M}, and it is now {now:%Y-%m-%d %H:%M}. Do not log it: it would be scored with "
        "hindsight. Say in the report that it was not logged, and why."
    ]


def next_id(prefix: str, day: str, used: set) -> str:
    stamp = day.replace("-", "")
    pattern = re.compile(rf"^{re.escape(prefix)}-{stamp}-(\d{{3}})$")
    numbers = [int(m.group(1)) for i in used if isinstance(i, str) and (m := pattern.match(i))]
    return f"{prefix}-{stamp}-{max(numbers, default=0) + 1:03d}"


def append_bytes(path: Path, text: str) -> None:
    """Add text to the end of a file. If the file is locked, wait and try once more, but only if
    nothing was written the first time."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    for attempt in (1, 2):
        size_before = path.stat().st_size if path.exists() else 0
        try:
            with open(path, "ab") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            return
        except OSError as e:
            size_after = path.stat().st_size if path.exists() else 0
            if size_after != size_before:
                raise Refused(
                    f"Writing to {path.name} failed partway ({e}). Part of the entry may be in the file. "
                    "Do not retry; the user must look at it.",
                    SYSTEM_ERROR,
                )
            if attempt == 2:
                raise Refused(
                    f"{path.name} could not be written, even after waiting ({e}). It may be open in another program.",
                    SYSTEM_ERROR,
                )
            time.sleep(2)


# --------------------------------------------------------------------------- commands


def cmd_append(args, root, paths) -> int:
    path = resolve_log(root, paths, args.key, args.path)
    if path.suffix != ".jsonl":
        raise Refused(f'"{args.key}" is not a .jsonl log. For run notes, use the append-notes command.')
    entry_file = resolve_input(args.file)
    text = read_text_input(entry_file)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise Refused(f"The entry file is not valid JSON: {e.msg} at line {e.lineno}, column {e.colno}.")
    batch = data if isinstance(data, list) else [data]
    if not batch:
        raise Refused("The entry file holds an empty list.")

    readme = find_readme(root, path)
    fields, prefix = read_schema(readme, path.name)
    existing, broken, ending, ends_with_break = read_log(path)

    problems = []
    for n, obj in enumerate(batch, 1):
        label = f"Entry {n}" if len(batch) > 1 else "The entry"
        problems += check_entry(obj, fields, prefix, f"{readme.name} → {path.name}", label)
    if problems:
        raise Refused(problems)

    moment = now_shanghai()
    now = moment.isoformat(timespec="seconds")
    used = {e.get("id") for e in existing}
    accepted: list[dict] = []
    for n, obj in enumerate(batch, 1):
        label = f"Entry {n}" if len(batch) > 1 else "The entry"
        problems += hindsight_problem(obj, path.name, moment, label)
        problems += duplicate_problems(obj, existing + accepted, path.name, args.correction, label)
        entry = dict(obj)
        if entry.get("id") is None:
            entry["id"] = next_id(prefix, entry["trading_date"], used)
        if entry.get("timestamp") is None:
            entry["timestamp"] = now
        used.add(entry["id"])
        accepted.append({k: entry[k] for k in fields if k in entry})
    if problems:
        raise Refused(problems)

    lines = [json.dumps(e, ensure_ascii=False) for e in accepted]
    append_bytes(path, ("" if ends_with_break else ending) + "".join(line + ending for line in lines))

    after, _, _, _ = read_log(path)
    if after[-len(accepted):] != accepted:
        print(f"ERROR: the write to {path.name} could not be confirmed. Check it with the recent command and tell the user.")
        return SYSTEM_ERROR

    if not args.keep:
        try:
            entry_file.unlink()
        except OSError:
            pass
    where = f"{args.key} ({args.path})" if args.path else f"{args.key} ({path.name})"
    print(f"Added {len(accepted)} entr{'y' if len(accepted) == 1 else 'ies'} to {where}:")
    for e in accepted:
        print(f"  {e['id']}  trading_date {e.get('trading_date')}")
    if broken:
        print(
            f"WARNING: line {', '.join(map(str, broken))} of {path.name} is not valid JSON. It was left as it is, "
            "and the new entries were added after it. Do not try to repair it. Report it, so the user can look at it."
        )
    return OK


def cmd_append_notes(args, root, paths) -> int:
    runs = resolve_key(root, paths, "run notes")
    rel = args.path.replace("\\", "/")
    if rel.startswith("/") or ":" in rel or ".." in Path(rel).parts or not rel.endswith(".md"):
        raise Refused(f'"{args.path}" must be a .md file inside run notes, such as "morning/2026-12-08.md".')
    target = (runs / rel).resolve()
    if runs.resolve() not in target.parents:
        raise Refused(f'"{args.path}" points outside run notes.')
    text = read_text_input(resolve_input(args.file))

    existed = target.exists()
    current = ""
    if existed:
        try:
            current = target.read_bytes().decode("utf-8-sig")
        except UnicodeDecodeError:
            raise Refused(f"{rel} is not UTF-8 text.", SYSTEM_ERROR)
    ending = "\r\n" if "\r\n" in current else "\n"
    body = text.replace("\r\n", "\n").replace("\n", ending)
    if not body.endswith(ending):
        body += ending
    prefix = ending if current and not current.endswith("\n") else ""
    append_bytes(target, prefix + body)

    if not target.read_bytes().decode("utf-8-sig").endswith(body):
        print(f"ERROR: the write to {rel} could not be confirmed. Tell the user.")
        return SYSTEM_ERROR
    if not args.keep:
        try:
            Path(os.path.expanduser(args.file)).unlink()
        except OSError:
            pass
    total = len(target.read_text(encoding="utf-8-sig").splitlines())
    added = len(body.splitlines())
    print(f"{'Added to' if existed else 'Created'} run notes {rel}: {added} lines added, {total} lines in the file.")
    return OK


def cmd_recent(args, root, paths) -> int:
    path = resolve_log(root, paths, args.key, args.path)
    if path.suffix != ".jsonl":
        raise Refused(f'"{args.key}" is not a .jsonl log.')
    if args.since and not valid_date(args.since):
        raise Refused('--since must be a date written like "2026-12-08".')
    if args.until and not valid_date(args.until):
        raise Refused('--until must be a date written like "2026-12-08".')
    if not path.exists():
        print(f"# {args.key}: the log does not exist yet, so there are no entries.")
        return OK

    entries, broken, _, _ = read_log(path)
    since = args.since
    if args.days is not None:
        since = (now_shanghai().date() - timedelta(days=args.days)).isoformat()
    chosen = [
        e for e in entries
        if (not since or str(e.get("trading_date", "")) >= since)
        and (not args.until or str(e.get("trading_date", "")) <= args.until)
    ]
    for condition in args.where or []:
        if "=" not in condition:
            raise Refused(f'--where needs field=value, such as type=summary, not "{condition}".')
        field, value = condition.split("=", 1)
        chosen = [e for e in chosen if field in e and (str(e[field]) == value or json.dumps(e[field], ensure_ascii=False) == value)]
    if args.last is not None:
        chosen = chosen[-args.last:] if args.last > 0 else []

    span = f"trading_date {since or 'start'} to {args.until or 'now'}"
    print(f"# {len(chosen)} entr{'y' if len(chosen) == 1 else 'ies'} from {args.key}, {span}")
    for e in chosen:
        print(json.dumps(e, ensure_ascii=False))
    if broken:
        print(f"# WARNING: lines {', '.join(map(str, broken))} of {path.name} are not valid JSON and were skipped. Report this.")
    return OK


# --------------------------------------------------------------------------- command line


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused(f"{message}. Run with --help to see the commands and their options.")


EXAMPLES = """examples:
  python -X utf8 logs.py append --key "market outcomes" --file ~/.openclaw/tmp/outcome.json
  python -X utf8 logs.py append --key "market outcomes" --file ~/.openclaw/tmp/fix.json --correction
  python -X utf8 logs.py append-notes --path morning/2026-12-08.md --file ~/.openclaw/tmp/phase1.md
  python -X utf8 logs.py recent --key "prediction log" --days 14
  python -X utf8 logs.py recent --key "market closes" --last 1
  python -X utf8 logs.py recent --key "daily market notes" --since 2026-12-07 --where type=summary
  python -X utf8 logs.py append --key "stock profiles" --path 600519/trading_history.jsonl --file ~/.openclaw/tmp/day.json
  python -X utf8 logs.py recent --key "run status" --days 7
"""


def build_parser() -> Parser:
    parser = Parser(
        prog="logs.py",
        description="Add to the append-only logs and run notes, and read recent log entries.",
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--root", help="the OpenClaw folder (default: found from where this script is)")
    sub = parser.add_subparsers(dest="command", required=True, parser_class=Parser, metavar="command")

    p = sub.add_parser("append", help="add one entry, or a list of entries, to a log")
    p.add_argument("--key", required=True, help='the log\'s key in paths.json, e.g. "market outcomes"')
    p.add_argument("--path", help="for a key that is a folder: the log inside it, e.g. 600519/trading_history.jsonl")
    p.add_argument("--file", required=True, help="a file holding the entry as JSON, or a list of entries")
    p.add_argument("--correction", action="store_true", help="allow a second outcome for a prediction, to correct it")
    p.add_argument("--keep", action="store_true", help="keep the entry file afterwards (default: delete it on success)")
    p.set_defaults(func=cmd_append)

    p = sub.add_parser("append-notes", help="add text to a run notes file, creating it if needed")
    p.add_argument("--path", required=True, help="the file inside run notes, e.g. morning/2026-12-08.md")
    p.add_argument("--file", required=True, help="a file holding the text to add")
    p.add_argument("--keep", action="store_true", help="keep the text file afterwards (default: delete it on success)")
    p.set_defaults(func=cmd_append_notes)

    p = sub.add_parser("recent", help="print log entries, selected by trading_date")
    p.add_argument("--key", required=True, help='the log\'s key in paths.json, e.g. "prediction log"')
    p.add_argument("--path", help="for a key that is a folder: the log inside it, e.g. 600519/trading_history.jsonl")
    p.add_argument("--days", type=int, help="entries from this many days ago onward")
    p.add_argument("--since", help="entries on or after this date, e.g. 2026-12-01")
    p.add_argument("--until", help="entries on or before this date")
    p.add_argument("--last", type=int, help="only the newest N of the entries selected")
    p.add_argument("--where", action="append", help="only entries where field=value; may be repeated")
    p.set_defaults(func=cmd_recent)
    return parser


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    try:
        args = build_parser().parse_args(argv)
        root = Path(os.path.expanduser(args.root)).resolve() if args.root else default_root()
        return args.func(args, root, load_paths(root))
    except Refused as refusal:
        for problem in refusal.problems:
            print(f"ERROR: {problem}")
        print(FOOTER[refusal.code])
        return refusal.code
    except Exception:
        print(
            "ERROR: logs.py failed unexpectedly. Do not retry. Check the log with the recent command to see "
            "whether anything was written, keep the entry in run notes, and put this in the operations message."
        )
        print("Technical detail, for the user:")
        traceback.print_exc(file=sys.stdout)
        return SYSTEM_ERROR


if __name__ == "__main__":
    sys.exit(main())
