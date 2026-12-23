"""Tests for workspace-researcher/skills/logs/logs.py, run against a temporary copy of the real
paths.json and logs_readme.md. Usage: python -I -X utf8 test_logs.py <repo root>"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(sys.argv[1])
SCRIPT = REPO / "workspace-researcher" / "skills" / "logs" / "logs.py"
results = []


def setup():
    root = Path(tempfile.mkdtemp(prefix="logs_test_"))
    (root / "shared_files" / "logs").mkdir(parents=True)
    shutil.copy(REPO / "shared_files" / "paths.json", root / "shared_files" / "paths.json")
    shutil.copy(REPO / "shared_files" / "logs" / "logs_readme.md", root / "shared_files" / "logs" / "logs_readme.md")
    (root / "shared_files" / "stock_profiles").mkdir()
    shutil.copy(REPO / "shared_files" / "stock_profiles" / "stock_profiles_readme.md",
                root / "shared_files" / "stock_profiles" / "stock_profiles_readme.md")
    (root / "tmp").mkdir()
    return root


NOW = "2026-12-07T20:00:00+08:00"  # the evening before the 2026-12-08 session the tests log for


def run(root, *args, now=NOW):
    p = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", str(SCRIPT), "--root", str(root), *args],
        capture_output=True, text=True, encoding="utf-8",
        env={**__import__("os").environ, "OPENCLAW_TEST_NOW": now},
    )
    return p.returncode, p.stdout + p.stderr


def entry_file(root, data, name="entry.json", raw=None):
    path = root / "tmp" / name
    path.write_text(raw if raw is not None else json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)


def check(name, condition, detail=""):
    results.append((name, bool(condition)))
    print(("PASS " if condition else "FAIL ") + name + ("" if condition else f"\n     {detail}"))


OUTCOME = {
    "trading_date": "2026-12-08", "target_type": "sector", "target_code": None, "target_name": "半导体",
    "horizon": "full_day", "actual_move": "半导体 −3.1%, 上证指数 −0.9%", "verdict": "hit", "thesis_held": "yes",
    "linked_prediction_id": "pred-20261208-001", "sources": ["东方财富, 2026-12-08"], "notes": None,
}
CLOSE = {
    "trading_date": "2026-12-08", "indices": [], "market": {}, "sectors": [], "stocks": [],
    "market_state": {"swings": {}, "consensus": {"their_words": "震荡调整", "agreement": "most agree",
                     "summary": "x", "quotes": []}, "working_hypothesis": "y"},
    "sources": [], "gaps": [], "corrects": None,
}

root = setup()
log = root / "shared_files" / "logs" / "market_outcomes.jsonl"

# 1. A valid outcome, pretty-printed, with Chinese text
f = entry_file(root, OUTCOME)
code, out = run(root, "append", "--key", "market outcomes", "--file", f)
lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
check("valid entry is added", code == 0 and len(lines) == 1, out)
check("id assigned", "out-20261208-001" in out and json.loads(lines[0])["id"] == "out-20261208-001", out)
check("Chinese kept as written", "半导体 −3.1%" in lines[0], lines[:1])
check("id and timestamp come first", list(json.loads(lines[0]))[:2] == ["id", "timestamp"], lines[:1])
check("scratch file deleted on success", not Path(f).exists())

# 2. A second outcome for the same prediction is refused
f = entry_file(root, OUTCOME | {"actual_move": "different"})
code, out = run(root, "append", "--key", "market outcomes", "--file", f)
check("second outcome refused", code == 1 and "already has an outcome" in out and "--correction" in out, out)
check("scratch file kept on failure", Path(f).exists())
check("log unchanged after refusal", len(log.read_text(encoding="utf-8").splitlines()) == 1)

# 3. ... unless it is a correction
code, out = run(root, "append", "--key", "market outcomes", "--file", f, "--correction")
check("correction allowed", code == 0 and "out-20261208-002" in out, out)

# 4. Missing field and a typo
bad = dict(OUTCOME)
bad.pop("verdict")
bad["thesis_hold"] = bad.pop("thesis_held")
f = entry_file(root, bad | {"linked_prediction_id": "pred-20261208-009"})
code, out = run(root, "append", "--key", "market outcomes", "--file", f)
check("missing field reported", code == 1 and 'missing field "verdict"' in out, out)
check("typo suggested", 'Did you mean "thesis_held"' in out, out)

# 5. Wrong type and bad date
f = entry_file(root, OUTCOME | {"linked_prediction_id": "pred-x", "sources": "东方财富", "trading_date": "2026-13-40"})
code, out = run(root, "append", "--key", "market outcomes", "--file", f)
check("wrong type reported", code == 1 and '"sources" should be array, not string' in out, out)
check("bad date reported", '"trading_date" must be a real date' in out, out)

# 6. Invalid JSON in the entry file
f = entry_file(root, None, raw='{"trading_date": "2026-12-08",')
code, out = run(root, "append", "--key", "market outcomes", "--file", f)
check("invalid JSON reported with position", code == 1 and "not valid JSON" in out and "line" in out, out)

# 7. Unknown key, with a suggestion
f = entry_file(root, OUTCOME)
code, out = run(root, "append", "--key", "market outcome", "--file", f)
check("unknown key suggested", code == 1 and "'market outcomes'" in out, out)

# 8. A key that is not a log
code, out = run(root, "append", "--key", "sectors", "--file", f)
check("non-log key refused", code == 1 and "not a .jsonl log" in out, out)

# 9. A broken last line: the entry is still added after it, with a warning
before = log.read_bytes()
log.write_bytes(before + '{"id": "out-2026'.encode("utf-8"))
broken_before = log.read_bytes()
f = entry_file(root, OUTCOME | {"linked_prediction_id": "pred-20261208-005"})
code, out = run(root, "append", "--key", "market outcomes", "--file", f)
lines = log.read_text(encoding="utf-8").splitlines()
check("added after a broken line, with a warning", code == 0 and "WARNING: line 3" in out and len(lines) == 4, out)
check("broken line left as it was", log.read_bytes().startswith(broken_before) and lines[2] == '{"id": "out-2026', lines)
check("new entry on its own line", json.loads(lines[3])["linked_prediction_id"] == "pred-20261208-005", lines)
code, out = run(root, "recent", "--key", "market outcomes")
check("recent still reads around a broken line", code == 0 and "3 entries" in out and "WARNING: lines 3" in out, out)
log.write_bytes(before)
f = entry_file(root, OUTCOME | {"linked_prediction_id": "pred-20261208-005"})

# 10. Missing final line break is repaired before adding
log.write_bytes(before.rstrip(b"\n"))
code, out = run(root, "append", "--key", "market outcomes", "--file", f)
lines = log.read_text(encoding="utf-8").splitlines()
check("missing line break handled", code == 0 and len(lines) == 3 and all(json.loads(l) for l in lines), out)

# 11. Windows line endings are kept
closes = root / "shared_files" / "logs" / "market_closes.jsonl"
first = json.dumps(CLOSE | {"id": "close-20261207-001", "timestamp": "2026-12-07T15:40:00+08:00", "trading_date": "2026-12-07"}, ensure_ascii=False)
closes.write_bytes((first + "\r\n").encode("utf-8"))
f = entry_file(root, CLOSE)
code, out = run(root, "append", "--key", "market closes", "--file", f)
raw = closes.read_bytes()
check("CRLF kept", code == 0 and raw.count(b"\r\n") == 2 and raw.count(b"\n") == 2, out)

# 12. Second close for a session refused; allowed with corrects
f = entry_file(root, CLOSE)
code, out = run(root, "append", "--key", "market closes", "--file", f)
check("second close refused", code == 1 and 'fill in "corrects"' in out, out)
f = entry_file(root, CLOSE | {"corrects": "close-20261208-001: wrong turnover"})
code, out = run(root, "append", "--key", "market closes", "--file", f)
check("correction close allowed", code == 0 and "close-20261208-002" in out, out)

# 13. A list where one entry is bad: nothing written
preds = root / "shared_files" / "logs" / "prediction_log.jsonl"
pred = {
    "trading_date": "2026-12-08", "check_date": "2026-12-08", "target_type": "index", "target_code": "000001.SH",
    "target_name": "上证指数", "horizon": "full_day", "context": "c", "thesis": "t", "evidence": [],
    "predicted_move": "up", "confidence": 0.6, "alternatives": [], "invalidation": "i",
    "what_to_check_later": "w", "self_directed": False, "tags": [],
}
f = entry_file(root, [pred, pred | {"target_name": "创业板指", "confidence": "high"}])
code, out = run(root, "append", "--key", "prediction log", "--file", f)
check("bad entry in a list blocks all", code == 1 and "Entry 2" in out and not preds.exists(), out)
f = entry_file(root, [pred, pred | {"target_name": "创业板指"}])
code, out = run(root, "append", "--key", "prediction log", "--file", f)
check("list added with consecutive ids", code == 0 and "pred-20261208-001" in out and "pred-20261208-002" in out, out)
f = entry_file(root, pred | {"thesis": "reworded"})
code, out = run(root, "append", "--key", "prediction log", "--file", f)
check("rerun prediction refused", code == 1 and "If an earlier attempt wrote it" in out, out)
f = entry_file(root, pred | {"predicted_move": "down"})
code, out = run(root, "append", "--key", "prediction log", "--file", f)
check("contradicting prediction refused", code == 1 and "would contradict" in out, out)
f = entry_file(root, pred | {"target_name": "科创50"})
code, out = run(root, "append", "--key", "prediction log", "--file", f, now="2026-12-08T09:15:00+08:00")
check("prediction refused at the open", code == 1 and "before it opens at 09:15" in out, out)
code, out = run(root, "append", "--key", "prediction log", "--file", f, now="2026-12-08T09:14:00+08:00")
check("prediction allowed just before the open", code == 0 and "pred-20261208-003" in out, out)
f = entry_file(root, pred | {"trading_date": "2026-12-04", "check_date": "2026-12-04", "target_name": "深证成指"})
code, out = run(root, "append", "--key", "prediction log", "--file", f)
check("prediction for a past session refused", code == 1 and "hindsight" in out, out)

# 14. Duplicates within one list
note = {"trading_date": "2026-12-08", "type": "summary", "kind": "observation", "subject": "close", "content": "c",
        "sources": [], "self_directed": False, "open_question": None, "linked_prediction_id": None}
f = entry_file(root, [note, note | {"content": "other"}])
code, out = run(root, "append", "--key", "daily market notes", "--file", f)
check("second summary in one list refused", code == 1 and "summary note" in out, out)

# 15. Run notes
f = entry_file(root, None, name="p1.md", raw="# Morning run 2026-12-08\n\n## Phase 1 — 宏观\n- Brent +5.2%\n")
code, out = run(root, "append-notes", "--path", "morning/2026-12-08.md", "--file", f)
notes = root / "shared_files" / "runs" / "morning" / "2026-12-08.md"
check("run notes created with folder", code == 0 and "Created" in out and notes.exists(), out)
f = entry_file(root, None, name="p2.md", raw="Next: Phase 2")
code, out = run(root, "append-notes", "--path", "morning/2026-12-08.md", "--file", f)
text = notes.read_text(encoding="utf-8")
check("run notes appended", code == 0 and "Added to" in out and text.endswith("- Brent +5.2%\nNext: Phase 2\n"), out + text)
code, out = run(root, "append-notes", "--path", "../logs/x.md", "--file", f)
check("run notes path outside refused", code == 1 and "inside run notes" in out, out)

# 16. recent options
code, out = run(root, "recent", "--key", "market closes", "--last", "1")
check("recent --last", code == 0 and "1 entry" in out and "close-20261208-002" in out, out)
code, out = run(root, "recent", "--key", "market closes", "--since", "2026-12-08", "--where", "corrects=None")
check("recent --since --where", code == 0 and "1 entry" in out and "close-20261208-001" in out, out)
code, out = run(root, "recent", "--key", "weekly reflections")
check("recent on a missing log", code == 0 and "does not exist yet" in out, out)
code, out = run(root, "recent", "--key", "market closes", "--since", "yesterday")
check("bad --since refused", code == 1 and "--since must be a date" in out, out)

# 16b. A stock's trading history, inside a folder key, checked against stock_profiles_readme.md
day = {"trading_date": "2026-12-08", "event_types": ["limit_up"], "price_move": "+9.98%", "level_context": None,
       "volume_note": "3x its 20-day average", "sector_context": "led 半导体", "likely_cause": "unknown",
       "cause_basis": "unknown", "follow_through": "held the next day", "note": None}
hist = root / "shared_files" / "stock_profiles" / "600519" / "trading_history.jsonl"
f = entry_file(root, day)
code, out = run(root, "append", "--key", "stock profiles", "--path", "600519/trading_history.jsonl", "--file", f)
check("history entry added with hist id", code == 0 and "hist-20261208-001" in out and hist.exists(), out)
f = entry_file(root, day | {"note": "again"})
code, out = run(root, "append", "--key", "stock profiles", "--path", "600519/trading_history.jsonl", "--file", f)
check("second history entry for a day refused", code == 1 and "already has an entry for 2026-12-08" in out, out)
f = entry_file(root, {k: v for k, v in day.items() if k != "trading_date"} | {"date": "2026-12-09"})
code, out = run(root, "append", "--key", "stock profiles", "--path", "600519/trading_history.jsonl", "--file", f)
check("old date field refused, readme named", code == 1 and 'unknown field "date"' in out
      and "stock_profiles_readme.md" in out, out)
code, out = run(root, "append", "--key", "stock profiles", "--file", f)
check("folder key without --path refused", code == 1 and "is a folder" in out, out)
code, out = run(root, "append", "--key", "market outcomes", "--path", "x.jsonl", "--file", f)
check("--path on a file key refused", code == 1 and "leave out --path" in out, out)
code, out = run(root, "append", "--key", "stock profiles", "--path", "../logs/market_outcomes.jsonl", "--file", f)
check("--path outside the folder refused", code == 1 and "must be a path inside" in out, out)
code, out = run(root, "recent", "--key", "stock profiles", "--path", "600519/trading_history.jsonl")
check("recent reads a history", code == 0 and "1 entry" in out, out)

# 16c. Run status
status = {"trading_date": "2026-12-08", "run": "post_close", "started": "scheduled", "outcome": "complete",
          "last_phase": "Phase 8: Report", "problems": [], "writes": ["market closes: close-20261208-001"],
          "sent": ["post-close report: group"], "next_step": None, "compacted": "no",
          "read_checks": ["RC-LOGS-H9V4"], "run_notes": "post_close/2026-12-08.md"}
f = entry_file(root, status)
code, out = run(root, "append", "--key", "run status", "--file", f)
check("run status entry added", code == 0 and "run-20261208-001" in out, out)
f = entry_file(root, status | {"outcome": "problems", "started": "rerun"})
code, out = run(root, "append", "--key", "run status", "--file", f)
check("a rerun adds its own status entry", code == 0 and "run-20261208-002" in out, out)

# 17. Missing option and help
code, out = run(root, "append", "--key", "market outcomes")
check("missing option reported", code == 1 and "--file" in out and "--help" in out, out)
code, out = run(root, "--help")
check("help works", code == 0 and "examples:" in out, out)

# 18. A locked file: one retry, and only when nothing was written
sys.path.insert(0, str(SCRIPT.parent))
import builtins
import logs as logs_module

logs_module.time.sleep = lambda s: None
real_open = builtins.open
target = root / "locked.jsonl"
target.write_text('{"a": 1}\n', encoding="utf-8")
calls = {"n": 0}

def locked_once(path, mode="r", *a, **k):
    if Path(path) == target and "a" in mode:
        calls["n"] += 1
        if calls["n"] == 1:
            raise PermissionError("[WinError 32] file in use")
    return real_open(path, mode, *a, **k)

builtins.open = locked_once
try:
    logs_module.append_bytes(target, '{"b": 2}\n')
    ok = target.read_text(encoding="utf-8") == '{"a": 1}\n{"b": 2}\n' and calls["n"] == 2
except Exception as e:
    ok = False
check("locked file retried once and written", ok, calls)

calls["n"] = -10  # always locked
def always_locked(path, mode="r", *a, **k):
    if Path(path) == target and "a" in mode:
        raise PermissionError("[WinError 32] file in use")
    return real_open(path, mode, *a, **k)
builtins.open = always_locked
try:
    logs_module.append_bytes(target, '{"c": 3}\n')
    ok, msg = False, "no error"
except logs_module.Refused as r:
    ok, msg = r.code == 2 and "even after waiting" in r.problems[0], r.problems
check("still locked gives code 2", ok, msg)
builtins.open = real_open

shutil.rmtree(root)
failed = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
