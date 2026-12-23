"""Tests for workspace-researcher/skills/gate/gate.py, run against a temporary copy of shared_files.
Usage: python -I -B -X utf8 test_gate.py <repo root>"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(sys.argv[1])
GATE = REPO / "workspace-researcher" / "skills" / "gate" / "gate.py"
results = []


def check(name, condition, detail=""):
    results.append((name, bool(condition)))
    print(("PASS " if condition else "FAIL ") + name + ("" if condition else f"\n     {detail}"))


def setup():
    root = Path(tempfile.mkdtemp(prefix="gate_test_"))
    shutil.copytree(REPO / "shared_files", root / "shared_files")
    (root / "workspace-researcher" / "programs").mkdir(parents=True)
    (root / "workspace-researcher" / "programs" / "p.md").write_text("# P\n", encoding="utf-8")
    return root


def gate(root, now, *args):
    p = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", str(GATE), "--root", str(root), *args],
        capture_output=True, text=True, encoding="utf-8", env={**os.environ, "OPENCLAW_TEST_NOW": now},
    )
    return p.returncode, p.stdout + p.stderr


def add(root, rel, obj):
    path = root / "shared_files" / rel
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def set_calendar(root, closed):
    path = root / "shared_files" / "market_calendar.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["closed_weekdays"] = closed
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


TUE_0730 = "2026-12-08T07:30:00+08:00"   # Tuesday 8 December 2026
runs = lambda root: root / "shared_files" / "runs"
backups = lambda root: [d for d in (root / "backups").iterdir() if d.is_dir() and d.name != "damaged"]

# --- morning
root = setup()
code, out = gate(root, TUE_0730, "start", "--run", "morning")
check("morning GO on a weekday", code == 0 and out.startswith("GO") and "session: 2026-12-08" in out, out)
bare = setup()
set_calendar(bare, {})
_, bare_out = gate(bare, TUE_0730, "start", "--run", "morning")
check("calendar year missing is warned", "market calendar has no 2026" in bare_out, bare_out)
check("backup made", len(backups(root)) == 1 and "backup: 2026-12-08_0730_morning" in out, out)
snap = backups(root)[0]
check("backup holds tracked stocks and market state",
      (snap / "shared_files/tracked_stocks/tracked_stocks.json").is_file()
      and (snap / "shared_files/market_state/market_state.md").is_file(), list(snap.rglob("*"))[:5])
check("backup leaves out logs", not list(snap.rglob("*.jsonl")))

code, out = gate(root, "2026-12-12T07:30:00+08:00", "start", "--run", "morning")
check("morning STOP on a Saturday", code == 1 and out.startswith("STOP: today, 2026-12-12, has no session"), out)
code, out = gate(root, "2026-12-08T08:50:00+08:00", "start", "--run", "morning")
check("morning STOP after the cutoff", code == 1 and "past the morning cutoff of 08:45" in out, out)

notes = runs(root) / "morning" / "2026-12-08.md"
notes.parent.mkdir(parents=True, exist_ok=True)
notes.write_text("# Morning run 2026-12-08, started 07:30\n## Phase 1\n", encoding="utf-8")
code, out = gate(root, TUE_0730, "start", "--run", "morning")
check("an attempt that did nothing visible is set aside",
      code == 0 and "2026-12-08.attempt1.md" in out and (notes.parent / "2026-12-08.attempt1.md").is_file()
      and not notes.exists(), out)
notes.write_text("# Morning\n## Research report\ntext\n", encoding="utf-8")
code, out = gate(root, TUE_0730, "start", "--run", "morning")
check("morning STOP once the research report exists", code == 1 and "research report" in out, out)
notes.unlink()
add(root, "logs/run_status.jsonl", {"run": "morning", "trading_date": "2026-12-08", "outcome": "stopped"})
code, out = gate(root, TUE_0730, "start", "--run", "morning")
check("a stopped morning entry does not block", code == 0, out)
add(root, "logs/prediction_log.jsonl", {"id": "pred-20261208-001", "trading_date": "2026-12-08", "check_date": "2026-12-08"})
code, out = gate(root, TUE_0730, "start", "--run", "morning")
check("morning STOP once a prediction is logged", code == 1 and "predictions are logged for today" in out, out)
shutil.rmtree(root)

# --- post-close
root = setup()
code, out = gate(root, "2026-12-08T15:40:00+08:00", "start", "--run", "post_close")
check("post-close after the close covers today", code == 0 and "session: 2026-12-08\n" in out, out)
check("post-close run notes use the session date", "run notes: post_close/2026-12-08.md" in out, out)
code, out = gate(root, "2026-12-08T10:00:00+08:00", "start", "--run", "post_close")
check("post-close before the close covers the previous session", "session: 2026-12-07 (a catch-up" in out, out)
code, out = gate(root, "2026-12-07T10:00:00+08:00", "start", "--run", "post_close")
check("Monday morning catch-up goes back to Friday", "session: 2026-12-04" in out, out)

add(root, "logs/market_closes.jsonl", {"id": "close-20261202-001", "trading_date": "2026-12-02"})
add(root, "logs/prediction_log.jsonl", {"id": "pred-20261208-001", "trading_date": "2026-12-08", "check_date": "2026-12-08"})
add(root, "logs/prediction_log.jsonl", {"id": "pred-20261207-001", "trading_date": "2026-12-07", "check_date": "2026-12-10"})
add(root, "logs/prediction_log.jsonl", {"id": "pred-20261204-001", "trading_date": "2026-12-04", "check_date": "2026-12-04"})
add(root, "logs/market_outcomes.jsonl", {"id": "out-20261204-001", "linked_prediction_id": "pred-20261204-001"})
code, out = gate(root, "2026-12-08T15:40:00+08:00", "start", "--run", "post_close")
check("predictions due listed, scored and later ones left out",
      "predictions due: pred-20261208-001\n" in out, out)
check("missing sessions listed", "sessions missing from market closes: 2026-12-03, 2026-12-04, 2026-12-07" in out, out)
check("morning run notes reported", "morning run notes for 2026-12-08: not found" in out, out)
add(root, "logs/market_closes.jsonl", {"id": "close-20261208-001", "trading_date": "2026-12-08"})
code, out = gate(root, "2026-12-08T15:40:00+08:00", "start", "--run", "post_close")
check("post-close STOP once the session is recorded", code == 1 and "market closes already has 2026-12-08" in out, out)

set_calendar(root, {"2026": ["2026-12-07"]})
code, out = gate(root, "2026-12-08T10:00:00+08:00", "start", "--run", "post_close")
check("a holiday is skipped when going back", "session: 2026-12-04" in out and "has no 2026" not in out, out)
code, out = gate(root, "2026-12-07T07:30:00+08:00", "start", "--run", "morning")
check("morning STOP on a holiday", code == 1 and "has no session" in out, out)
shutil.rmtree(root)

# --- weekly
root = setup()
code, out = gate(root, "2026-12-12T10:00:00+08:00", "start", "--run", "weekly_reflection")
check("Saturday reviews the week just ended", code == 0 and "week: 2026-12-07 to 2026-12-11, 5 sessions" in out
      and "run notes: weekly_reflection/2026-12-11.md" in out, out)
code, out = gate(root, "2026-12-09T20:00:00+08:00", "start", "--run", "weekly_reflection")
check("midweek reviews the previous week", "week: 2026-11-30 to 2026-12-04" in out, out)
code, out = gate(root, "2026-12-11T16:00:00+08:00", "start", "--run", "weekly_reflection")
check("Friday after the close reviews this week", "week: 2026-12-07 to 2026-12-11" in out, out)
add(root, "logs/weekly_reflections.jsonl", {"id": "refl-20261211-001", "trading_date": "2026-12-11"})
code, out = gate(root, "2026-12-12T10:00:00+08:00", "start", "--run", "weekly_reflection")
check("weekly STOP once reviewed", code == 1 and "already has the week ending 2026-12-11" in out, out)
shutil.rmtree(root)

# --- other runs
root = setup()
code, out = gate(root, TUE_0730, "start", "--run", "profile")
check("profile needs --stock", code == 1 and "--stock" in out, out)
code, out = gate(root, TUE_0730, "start", "--run", "profile", "--stock", "600519")
check("profile GO with its file name", code == 0 and "run notes: profile/2026-12-08_600519.md" in out, out)
code, out = gate(root, TUE_0730, "start", "--run", "tuning")
check("tuning GO", code == 0 and "run notes: tuning/2026-12-08.md" in out, out)
code, out = gate(root, TUE_0730, "start", "--run", "lunch")
check("unknown run refused", code == 2 and "invalid choice" in out, out)

# --- damage, restore, and stops
tracked = root / "shared_files" / "tracked_stocks" / "tracked_stocks.json"
good = tracked.read_text(encoding="utf-8")
tracked.write_text('{"600519": ', encoding="utf-8")
code, out = gate(root, "2026-12-08T07:31:00+08:00", "start", "--run", "morning")
check("damaged JSON restored from a backup, run goes ahead",
      code == 0 and "tracked_stocks.json was damaged (it is not valid JSON" in out
      and tracked.read_text(encoding="utf-8") == good, out)
check("damaged copy kept", list((root / "backups" / "damaged").rglob("tracked_stocks.json")), out)

state = root / "shared_files" / "market_state" / "market_state.md"
state.write_text("<<<<<<< HEAD\n# Market State\n=======\n# Other\n>>>>>>> origin\n", encoding="utf-8")
code, out = gate(root, "2026-12-08T07:32:00+08:00", "check")
check("conflict markers in an edited file are restored", code == 0 and "market_state.md was damaged (it contains git conflict" in out, out)

(root / "workspace-researcher" / "programs" / "p.md").write_text("# P\n<<<<<<< HEAD\nx\n>>>>>>> b\n", encoding="utf-8")
code, out = gate(root, "2026-12-08T07:33:00+08:00", "start", "--run", "tuning")
check("conflict markers in a program are a STOP", code == 1 and "p.md contains git conflict markers" in out, out)
(root / "workspace-researcher" / "programs" / "p.md").write_text("# P\n", encoding="utf-8")

shutil.rmtree(root / "backups")
tracked.write_text("", encoding="utf-8")
code, out = gate(root, "2026-12-08T07:34:00+08:00", "start", "--run", "tuning")
check("damage with no backup is a STOP", code == 1 and "no backup holds a good copy" in out, out)
tracked.write_text(good, encoding="utf-8")

log = root / "shared_files" / "logs" / "daily_market_notes.jsonl"
log.write_text('{"id": "note-1"}\n{"id": \n', encoding="utf-8")
code, out = gate(root, "2026-12-08T07:35:00+08:00", "start", "--run", "tuning")
check("a broken log line is only a warning", code == 0 and "WARNING: line 2 of shared_files/logs/daily_market_notes.jsonl" in out, out)

# --- pruning
settings = root / "shared_files" / "gate_settings.json"
data = json.loads(settings.read_text(encoding="utf-8"))
data["snapshots_to_keep"] = 2
settings.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
for minute in ("40", "41", "42"):
    gate(root, f"2026-12-08T07:{minute}:00+08:00", "start", "--run", "tuning")
names = sorted(d.name for d in backups(root))
check("old backups pruned", names == ["2026-12-08_0741_tuning", "2026-12-08_0742_tuning"], names)

data["morning_cutoff"] = "quarter to nine"
settings.write_text(json.dumps(data), encoding="utf-8")
code, out = gate(root, TUE_0730, "start", "--run", "morning")
check("bad setting is a STOP with the reason", code == 1 and '"morning_cutoff" in gate settings' in out, out)
shutil.rmtree(root)

failed = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
