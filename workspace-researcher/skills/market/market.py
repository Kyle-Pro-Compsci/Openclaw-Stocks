#!/usr/bin/env python3
"""Fetch market figures, check them, work out comparisons, and flag days by fixed rules.

Run `python -X utf8 market.py --help` to see the commands. The agent's instructions are in SKILL.md,
next to this file.

What it is for
--------------
Web search is slow for prices, and it can pick up intraday or old figures by mistake. This script
gets the figures straight from the sources' data services, checks they are real and complete, and
does the arithmetic a model does badly: averages, ratios, ranges, and the starting-guide rules. It
reports facts and rule checks only. Whether a day is notable, which levels matter, and why anything
moved stay with the agent.

Sources
-------
  Tencent (腾讯行情)    A-share quotes and daily bars; US and Hong Kong indices
  Eastmoney (东方财富)  the market's breadth, the limit-up, failed limit-up and limit-down lists,
                        and sector boards
  Sina (新浪财经)       futures, the offshore yuan, and the dollar index, overnight

It never writes a shared file. It prints its findings, writes a draft log entry or a table of bars to
the scratch folder, and keeps daily bars in the market cache (outside git), which fills the gap until
market closes has enough sessions of its own.

Commands
--------
  quote --codes A,B        the latest figures for any stocks or indices, at any time, in one request.
                           Says plainly when the figures are intraday rather than a close
  bars --code C --from D1  daily bars for one code over a date range, with the change over the range
  close --date D           for the post-close run only. The closing figures for session D: one batch
                           quote request when D is the latest session, otherwise daily bars; then the
                           market's breadth, the limit lists, and each tracked sector's board. Prints
                           comparisons and rule checks, and writes a draft market closes entry
  history --code C         about a year of daily bars for one stock, when it is added: range, turning
                           points, typical trading, and candidate notable days
  index-history            about a year of daily bars for the tracked indices: weekly closes, turning
                           points, the move since the last one, and the swings reading
  board --find T           Eastmoney sector boards matching a name, or (--stock C) the boards a stock
                           belongs to, with the facts needed to choose a sector's price board
  overnight                for the morning run: US and Hong Kong indices, China ADRs, A50 futures,
                           the offshore yuan, the dollar index, oil and gold, each with its time

Requests
--------
Each source has its own pause between requests (SOURCES below), its own limit per 10 minutes, and
its own block. At most MAX_REQUESTS in one run, across all sources, and a stop at the first sign of a
block from a source, with no retry, except that an empty reply from Eastmoney is tried once more
after EMPTY_RETRY_SECONDS. Every run prints how many requests it made. The pauses and limits hold
between runs, through a request log in the market cache that every run shares. After a sign of a
block, no run makes a request to that source for 30 minutes; the other sources carry on.

Exit codes
----------
  0  success
  1  the command was wrong, or it was run too early: fix it and run it again
  2  not the command's fault: a source refused, could not be reached, or its format changed. Do
     not retry. Any figures that did arrive are still printed and in the draft

Layout of this file, top to bottom
----------------------------------
  Settings and problems    sources, request limits, addresses, the exception classes
  Codes                    600519.SH and Tencent's sh600519; which board a code is on
  RequestLog, Fetcher      every request goes through them: pauses, limits, block detection
  Tencent replies          parse_quotes, quote_record, parse_bars: read and check a reply
  Eastmoney replies        breadth, limit lists, boards
  Shared files             paths, calendar, tracked stocks and indices, sectors' price boards,
                           notable-day figures, market closes, the cache
  Calculations             averages, the comparison window, swings, turning points, weekly closes
  Formatting               numbers and percentages for printing
  Commands                 cmd_close (with eastmoney_close), cmd_history, cmd_index_history,
                           cmd_quote, cmd_bars, cmd_board, cmd_overnight
  Command line             build_parser, main
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import statistics
import sys
import time
import traceback
from datetime import date, datetime, time as clock, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "logs"))
import logs as L  # noqa: E402  (the logs skill's script, for paths, the time, and reading logs)

try:
    import requests
except ImportError:  # reported when a request is first needed
    requests = None

# --------------------------------------------------------------------------- settings and problems

OK, INPUT_ERROR, SOURCE_ERROR = 0, 1, 2

# Request safety. These are engineering limits, not guides to tune: change them only with the user.
# The pauses and the window limits hold across runs, through the request log in the market cache,
# since the agent may run the script many times in a row, or two runs may overlap. Eastmoney blocks
# quickly when pages are fetched in quick succession, so its pause is the longest.
SOURCES = {
    #             name for messages, Referer header,                pause (s),  requests per 10 min
    "tencent":   {"name": "Tencent",   "referer": "https://gu.qq.com/",           "pause": (2.0, 4.0), "window": 60},
    "eastmoney": {"name": "Eastmoney", "referer": "https://quote.eastmoney.com/", "pause": (6.0, 8.0), "window": 30},
    "sina":      {"name": "Sina",      "referer": "https://finance.sina.com.cn/", "pause": (2.0, 4.0), "window": 60},
}
MAX_REQUESTS = 40                 # in one run, across all sources
WINDOW_SECONDS = 600
BLOCK_WAIT_SECONDS = 1800         # after a sign of a block, no run makes a request to that source for this long
EMPTY_RETRY_SECONDS = 15          # an empty reply from Eastmoney is tried once more after this
LOCK_WAIT_SECONDS = 90            # how long a run waits for another run to finish its request
LOCK_STALE_SECONDS = 120          # a lock older than this was left by a run that crashed
TIMEOUT_SECONDS = 15

QUOTE_URL = "https://qt.gtimg.cn/q="
BARS_URL = "https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get"
EM_ULIST_URL = "https://push2.eastmoney.com/api/qt/ulist.np/get"    # quotes for a list of codes
EM_SLIST_URL = "https://push2.eastmoney.com/api/qt/slist/get"       # the boards one stock belongs to
EM_POOL_URL = "https://push2ex.eastmoney.com/"                      # + the list's name, below
EM_SEARCH_URL = "https://searchapi.eastmoney.com/api/suggest/get"
SINA_URL = "https://hq.sinajs.cn/list="
# Fixed values that Eastmoney's own web pages send with these requests
EM_POOL_UT = "7eea3edcaed734bea9cbfc24409ed989"
EM_SLIST_UT = "fa5fd1943c7b386f172d6893dbfba10b"
EM_SEARCH_TOKEN = "D43BF722C8E33BDC906FB84D85E326E8"
EM_QUOTE_FIELDS = "f2,f3,f12,f14,f104,f105,f106,f124"  # price, change %, code, name, up, down, unchanged, time
# The three limit lists, by date. Eastmoney keeps about the last 30 sessions of the second and third.
POOLS = {
    "limit_up": ("getTopicZTPool", "fbt:asc", "涨停股池"),
    "failed": ("getTopicZBPool", "fbt:asc", "炸板股池"),
    "limit_down": ("getTopicDTPool", "fund:asc", "跌停股池"),
}
# Breadth comes from these two indices' up/down counts: Shanghai, and all of Shenzhen.
BREADTH = (("上证指数", "1.000001", "000001.SH"), ("深证综指", "0.399106", "399106.SZ"))
MIN_BOARD_STOCKS = 10             # a board with fewer stocks moves with one or two of them
BOARD_RE = re.compile(r"^BK\d{4}$")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0 Safari/537.36",
}
SOURCE = "腾讯行情"
EM_SOURCE = "东方财富"

CLOSE_TIME = clock(15, 0)
HISTORY_CALENDAR_DAYS = 400       # about a year of sessions, well under the 640 bars one request returns
SEED_SESSIONS = 120               # history lists candidate notable days from about the last six months
WEEKS_SHOWN = 26                  # index-history prints about six months of weekly closes
STOCK_SWING_PCT = 10.0            # a turning point in a stock: a reversal of at least this much
INDEX_SWING_PCT = 5.0             # a turning point in an index's weekly closes
EX_RIGHTS_TOLERANCE = 0.011       # yuan: more than rounding between Tencent's 昨收 and our close
# 沪深两市 turnover is the 成交额 of these two composite indices together
MARKET_TOTAL = (("上证指数", "000001.SH"), ("深证综指", "399106.SZ"))

FOOTER = {
    INPUT_ERROR: "Fix the command as the error says, and run it again (at most twice).",
    SOURCE_ERROR: (
        "Do not retry, and do not call the source's address yourself. Use any figures printed above. Treat "
        "the rest as missing: null, listed in gaps, never estimated. Put this error in the operations message."
    ),
}


class Problem(Exception):
    """Something that stops a command. `code` is the exit code."""

    def __init__(self, message: str, code: int = INPUT_ERROR):
        super().__init__(message)
        self.message = message
        self.code = code


class SourceProblem(Problem):
    """The source refused, could not be reached, or sent something we cannot read."""

    def __init__(self, message: str):
        super().__init__(message, SOURCE_ERROR)


class FormatChanged(SourceProblem):
    pass


# --------------------------------------------------------------------------- codes

CODE_RE = re.compile(r"^(\d{6})\.(SH|SZ|BJ)$")


def check_code(code: str) -> str:
    code = code.strip().upper()
    if not CODE_RE.match(code):
        raise Problem(f'"{code}" is not a code like 600519.SH, 000001.SZ or 920099.BJ.')
    return code


def tencent_symbol(code: str) -> str:
    digits, exchange = CODE_RE.match(code).groups()
    return exchange.lower() + digits


def is_index_code(code: str) -> bool:
    """Shanghai indices start 000, Shenzhen 399, Beijing 899. No stock code does."""
    digits, exchange = CODE_RE.match(code).groups()
    return (exchange, digits[:3]) in {("SH", "000"), ("SZ", "399"), ("BJ", "899")}


def limit_pct_for(code: str, name: str | None) -> tuple[float, str]:
    """The daily price limit for a stock, from its board and name. Used only where the quote's exact
    limit prices are not available."""
    digits, exchange = CODE_RE.match(code).groups()
    if exchange == "BJ":
        return 30.0, "Beijing exchange, 30%"
    if digits.startswith(("688", "689")):
        return 20.0, "STAR market, 20%"
    if digits.startswith(("300", "301", "302")):
        return 20.0, "ChiNext, 20%"
    if name and "ST" in name.upper():
        return 5.0, "main board ST, 5%"
    if name:
        return 10.0, "main board, 10%"
    return 10.0, "main board, 10% (name not known, so ST status was not checked)"


def nearest_limit(pct: float) -> float:
    return min((5.0, 10.0, 20.0, 30.0), key=lambda x: abs(x - pct))


# --------------------------------------------------------------------------- fetcher


def clock_text(moment: float) -> str:
    return datetime.fromtimestamp(moment, L.SHANGHAI).strftime("%H:%M")


class RequestLog:
    """A small file in the market cache, shared by every run of the script. For each source: when the
    last request was made, how many were made in the last 10 minutes, and whether a block was seen. A
    lock file makes overlapping runs take turns."""

    def __init__(self, path: Path, now=time.time, sleep=time.sleep):
        self.path = path
        self.lock = path.with_suffix(".lock")
        self.now = now
        self.sleep = sleep

    def _acquire(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        deadline = self.now() + LOCK_WAIT_SECONDS
        while True:
            try:
                os.close(os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return
            except FileExistsError:
                try:
                    if time.time() - self.lock.stat().st_mtime > LOCK_STALE_SECONDS:
                        self.lock.unlink()
                        continue
                except OSError:
                    continue
                if self.now() > deadline:
                    raise SourceProblem("Another run of the script held the request lock for too long, so this run stopped.")
                time.sleep(0.5)

    def _release(self) -> None:
        try:
            self.lock.unlink()
        except OSError:
            pass

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = None  # a missing or broken log starts afresh
        sources = data.get("sources") if isinstance(data, dict) else None
        return {"sources": sources if isinstance(sources, dict) else {}}

    def _write(self, data: dict) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(tmp, self.path)

    def reserve(self, source: str, pause, window: int) -> None:
        """Wait for this request's turn, or refuse. Called just before each request to `source`."""
        name = SOURCES[source]["name"]
        self._acquire()
        try:
            data = self._read()
            state = data["sources"].setdefault(source, {})
            now = self.now()
            blocked_until = state.get("blocked_until") or 0
            if blocked_until > now:
                raise SourceProblem(
                    f"An earlier run saw signs of a block from {name} at {clock_text(state.get('blocked_at', now))} "
                    f"({state.get('block_reason', 'no detail')}). No requests are made to {name} until "
                    f"{clock_text(blocked_until)}, so the block is not made longer."
                )
            recent = [t for t in state.get("recent", []) if now - t < WINDOW_SECONDS]
            if len(recent) >= window:
                raise SourceProblem(
                    f"{len(recent)} requests were made to {name} in the last 10 minutes, the most allowed. More can be "
                    f"made from {clock_text(min(recent) + WINDOW_SECONDS)}."
                )
            wait = (state.get("last") or 0) + random.uniform(*pause) - now
            if wait > 0:
                self.sleep(wait)
                now = self.now()
            recent.append(now)
            state.update(recent=recent, last=now)
            self._write(data)
        finally:
            self._release()

    def mark_blocked(self, source: str, reason: str) -> None:
        self._acquire()
        try:
            data = self._read()
            now = self.now()
            data["sources"].setdefault(source, {}).update(
                blocked_at=now, blocked_until=now + BLOCK_WAIT_SECONDS, block_reason=reason)
            self._write(data)
        finally:
            self._release()


class Fetcher:
    """Every request goes through here: the pause, the limits, and the stop at the first sign of trouble.
    A problem with one source stops further requests to that source only."""

    def __init__(self, cap: int = MAX_REQUESTS, pause=None, http=None, sleep=time.sleep,
                 log: RequestLog | None = None):
        self.cap = cap
        self.pause = pause  # None: each source's own pause, from SOURCES. Tests set (0, 0)
        self.http = http
        self.sleep = sleep
        self.log = log  # set by main from the market cache folder, if not given
        self.count = 0
        self.stopped: dict[str, str] = {}  # source, or "all" when the run's limit is reached: the reason

    def stopped_for(self, source: str) -> str | None:
        return self.stopped.get("all") or self.stopped.get(source)

    def _stop(self, source: str, reason: str, blocked: bool) -> SourceProblem:
        self.stopped[source] = reason
        if blocked and self.log:
            self.log.mark_blocked(source, reason)
        name = SOURCES[source]["name"]
        return SourceProblem(reason + (f". No run will make a request to {name} for the next {BLOCK_WAIT_SECONDS // 60} "
                                       "minutes, since retrying would make a block last longer" if blocked else ""))

    def get(self, url: str, params: dict | None = None, encoding: str | None = None, source: str = "tencent") -> str:
        info = SOURCES[source]
        name = info["name"]
        reason = self.stopped_for(source)
        if reason:
            raise SourceProblem(f"No more requests to {name} this run: {reason}")
        http = self.http
        if http is None:
            if requests is None:
                raise Problem("The requests library is not installed, so nothing can be fetched.", SOURCE_ERROR)
            http = requests.get
        pause = self.pause or info["pause"]
        attempts = 2 if source == "eastmoney" else 1
        for attempt in range(attempts):
            if self.count >= self.cap:
                self.stopped["all"] = f"the limit of {self.cap} requests in one run was reached"
                raise SourceProblem(f"Stopped: {self.stopped['all']}.")
            if self.log:
                try:
                    self.log.reserve(source, pause, info["window"])
                except SourceProblem as e:
                    self.stopped[source] = e.message
                    raise
            elif self.count:
                self.sleep(random.uniform(*pause))
            self.count += 1
            try:
                reply = http(url, params=params, headers={**HEADERS, "Referer": info["referer"]}, timeout=TIMEOUT_SECONDS)
            except Exception as e:  # requests raises many kinds; all mean the same here
                raise self._stop(source, f"{name} could not be reached ({type(e).__name__}). It may be down, or blocked "
                                         "on this network", blocked=False)
            status = getattr(reply, "status_code", None)
            if status in (403, 418, 429) or (status is not None and status >= 500):
                raise self._stop(source, f"{name} refused the request (HTTP {status}), which may be a block", blocked=True)
            if status != 200:
                raise self._stop(source, f"{name} answered HTTP {status}", blocked=False)
            if encoding:
                reply.encoding = encoding
            text = reply.text or ""
            if not text.strip():
                if attempt + 1 < attempts:
                    self.sleep(EMPTY_RETRY_SECONDS)  # Eastmoney sometimes sends one empty reply, then answers
                    continue
                raise self._stop(source, f"{name} sent an empty reply{' twice' if attempts > 1 else ''}, which may be "
                                         "a block", blocked=True)
            if "<html" in text[:500].lower():
                raise self._stop(source, f"{name} sent a web page instead of data, which may be a block or a check",
                                 blocked=True)
            return text
        raise AssertionError("unreachable")


def save_raw(scratch: Path, label: str, text: str) -> Path:
    scratch.mkdir(parents=True, exist_ok=True)
    stamp = L.now_shanghai().strftime("%Y%m%d_%H%M%S")
    path = scratch / f"market_raw_{label}_{stamp}.txt"
    path.write_text(text, encoding="utf-8")
    return path


# --------------------------------------------------------------------------- Tencent replies

# Positions in a quote reply, split by "~". Checked against each other in quote_record, so a shifted
# field is caught rather than read as the wrong figure.
Q_NAME, Q_CODE, Q_PRICE, Q_PREV, Q_OPEN, Q_VOLUME = 1, 2, 3, 4, 5, 6
Q_TIME, Q_CHANGE_PCT, Q_HIGH, Q_LOW, Q_AMOUNT_WAN, Q_TURNOVER_RATE = 30, 32, 33, 34, 37, 38
Q_LIMIT_UP, Q_LIMIT_DOWN = 47, 48
Q_MIN_FIELDS = 49


def number(text) -> float | None:
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    return value if value == value else None  # drop NaN


def parse_quotes(text: str) -> dict[str, list[str]]:
    return {sym: payload.split("~") for sym, payload in re.findall(r'v_([A-Za-z0-9_]+)="(.*?)";', text, re.S)}


def quote_record(code: str, fields: list[str], is_index: bool) -> dict:
    """One code's figures from a quote reply, after checking that the fields agree with each other.
    Returns {"suspended": True} for a stock that did not trade. Raises FormatChanged otherwise."""
    problems = []
    if len(fields) < Q_MIN_FIELDS:
        raise FormatChanged(f"the quote for {code} has {len(fields)} fields, fewer than the {Q_MIN_FIELDS} expected")
    digits = CODE_RE.match(code).group(1)
    if fields[Q_CODE] != digits:
        problems.append(f"field {Q_CODE} is {fields[Q_CODE]!r}, not the code {digits}")
    stamp = fields[Q_TIME]
    if not re.fullmatch(r"\d{14}", stamp or ""):
        problems.append(f"field {Q_TIME} is {stamp!r}, not a time like 20261210150003")
    price, prev, open_ = number(fields[Q_PRICE]), number(fields[Q_PREV]), number(fields[Q_OPEN])
    high, low, volume = number(fields[Q_HIGH]), number(fields[Q_LOW]), number(fields[Q_VOLUME])
    change_pct, amount = number(fields[Q_CHANGE_PCT]), number(fields[Q_AMOUNT_WAN])
    if problems:
        raise FormatChanged(f"the quote for {code}: " + "; ".join(problems))

    if not is_index and volume == 0 and (not open_ or not price):
        return {"suspended": True, "name": fields[Q_NAME], "quote_time": stamp}

    for label, value in (("price", price), ("previous close", prev), ("open", open_), ("high", high),
                         ("low", low), ("change %", change_pct), ("turnover", amount)):
        if value is None:
            problems.append(f"the {label} is not a number")
    if not problems:
        if min(price, prev, open_, high, low) <= 0:
            problems.append("a price is zero or negative")
        elif not (low - 0.001 <= min(open_, price) and max(open_, price) <= high + 0.001):
            problems.append(f"open {open_} and price {price} are not between low {low} and high {high}")
        elif abs(change_pct - (price / prev - 1) * 100) > 0.06:
            problems.append(f"change {change_pct}% does not match price {price} against previous close {prev}")
    record = {
        "name": fields[Q_NAME], "quote_time": stamp, "close": price, "prev_close": prev, "open": open_,
        "high": high, "low": low, "change_pct": change_pct,
        "turnover_yi": amount / 10000 if amount is not None else None,
        "turnover_rate": None, "limit_up": None, "limit_down": None, "limit_pct": None,
    }
    if not is_index and not problems:
        rate, up, down = number(fields[Q_TURNOVER_RATE]), number(fields[Q_LIMIT_UP]), number(fields[Q_LIMIT_DOWN])
        if rate is None or not 0 <= rate <= 100:
            problems.append(f"换手率 {fields[Q_TURNOVER_RATE]!r} is not a percentage")
        if up is None or down is None or not (down < prev < up):
            problems.append(f"the limit prices {fields[Q_LIMIT_UP]!r} and {fields[Q_LIMIT_DOWN]!r} do not surround the previous close")
        elif not 4 <= (up / prev - 1) * 100 <= 31:
            problems.append(f"the limit-up price {up} is not 5–30% above the previous close {prev}")
        if not problems:
            record.update(turnover_rate=rate, limit_up=up, limit_down=down,
                          limit_pct=nearest_limit((up / prev - 1) * 100))
    if problems:
        raise FormatChanged(f"the quote for {code}: " + "; ".join(problems))
    return record


def parse_bars(text: str, symbol: str) -> list[dict]:
    """Daily bars from a Tencent bars reply, oldest first, with each day's change worked out."""
    start = text.find("{")
    try:
        data = json.loads(text[start:]) if start >= 0 else None
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("data"), dict):
        raise FormatChanged("the bars reply is not the JSON expected")
    item = data["data"].get(symbol)
    if not isinstance(item, dict):
        return []
    rows = next((item[k] for k in ("qfqday", "day", "hfqday") if isinstance(item.get(k), list)), None)
    if rows is None:
        return []
    bars, problems = [], []
    for row in rows:
        if not isinstance(row, list) or len(row) < 6 or not L.valid_date(row[0]):
            problems.append(f"a row does not start with a date and five figures: {str(row)[:80]}")
            break
        o, c, h, lo = (number(x) for x in row[1:5])
        if None in (o, c, h, lo) or not (lo - 0.001 <= min(o, c) and max(o, c) <= h + 0.001):
            problems.append(f"the row for {row[0]} has prices that do not fit together: {row[1:5]}")
            break
        rate = number(row[7]) if len(row) > 7 else None
        amount = number(row[8]) if len(row) > 8 else None
        bars.append({"date": row[0], "open": o, "close": c, "high": h, "low": lo,
                     "turnover_rate": rate, "turnover_yi": amount / 10000 if amount is not None else None})
    if problems:
        raise FormatChanged("the bars reply: " + problems[0])
    bars.sort(key=lambda b: b["date"])
    for before, bar in zip(bars, bars[1:]):
        bar["change_pct"] = (bar["close"] / before["close"] - 1) * 100
    if bars:
        bars[0]["change_pct"] = None
    return bars


def fetch_bars(fetcher: Fetcher, scratch: Path, code: str, start: date, end: date, adjusted: bool) -> list[dict]:
    symbol = tencent_symbol(code)
    adjust = "qfq" if adjusted else ""
    params = {"param": f"{symbol},day,{start.isoformat()},{end.isoformat()},640,{adjust}"}
    text = fetcher.get(BARS_URL, params=params)
    try:
        bars = parse_bars(text, symbol)
    except FormatChanged as e:
        path = save_raw(scratch, f"bars_{symbol}", text)
        raise FormatChanged(f"Tencent's format may have changed: {e.message}. The reply was saved to {path} for the user.")
    # Tencent returns up to 640 bars whatever the dates asked for, so keep only those asked for
    return [b for b in bars if start.isoformat() <= b["date"] <= end.isoformat()]


# --------------------------------------------------------------------------- Eastmoney replies


def em_json(text: str, scratch: Path, label: str) -> dict:
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if not isinstance(data, dict):
        path = save_raw(scratch, f"eastmoney_{label}", text)
        raise FormatChanged(f"Eastmoney's {label} reply is not the JSON expected, so its format may have changed. "
                            f"The reply was saved to {path} for the user.")
    return data


def em_rows(data: dict, scratch: Path, label: str) -> list[dict]:
    """The rows of a quote list reply. `diff` comes as a list, or as an object keyed "0", "1", ..."""
    body = data.get("data")
    if body is None:
        return []
    diff = body.get("diff") if isinstance(body, dict) else "bad"
    if isinstance(diff, dict):
        diff = [diff[k] for k in sorted(diff, key=lambda k: int(k) if str(k).isdigit() else 0)]
    if diff is None:
        return []
    if not isinstance(diff, list) or not all(isinstance(r, dict) for r in diff):
        path = save_raw(scratch, f"eastmoney_{label}", json.dumps(data, ensure_ascii=False))
        raise FormatChanged(f"Eastmoney's {label} reply does not hold a list of quotes, so its format may have changed. "
                            f"The reply was saved to {path} for the user.")
    return diff


def em_quote(row: dict, scratch: Path, label: str) -> dict:
    """One row of a quote list reply, checked. Raises FormatChanged if the fields do not fit together."""
    counts = [row.get(k) for k in ("f104", "f105", "f106")]
    stamp = row.get("f124")
    change = number(row.get("f3"))
    problems = []
    if not isinstance(row.get("f12"), str) or not isinstance(row.get("f14"), str):
        problems.append("the code or name is missing")
    if not all(isinstance(c, int) and c >= 0 for c in counts):
        problems.append(f"the up, down and unchanged counts are {counts}, not whole numbers")
    if not isinstance(stamp, int) or stamp < 1_500_000_000:
        problems.append(f"the time {stamp!r} is not a timestamp")
    if change is None or abs(change) > 35:
        problems.append(f"the change {row.get('f3')!r} is not a likely percentage")
    if problems:
        path = save_raw(scratch, f"eastmoney_{label}", json.dumps(row, ensure_ascii=False))
        raise FormatChanged(f"Eastmoney's {label} reply: {'; '.join(problems)}, so its format may have changed. "
                            f"The reply was saved to {path} for the user.")
    return {"code": row["f12"], "name": row["f14"], "price": number(row.get("f2")), "change_pct": change,
            "up": counts[0], "down": counts[1], "unchanged": counts[2], "stocks": sum(counts),
            "day": datetime.fromtimestamp(stamp, L.SHANGHAI).date()}


def em_quotes(fetcher: Fetcher, scratch: Path, secids: list[str], label: str) -> dict[str, dict]:
    """Quotes for Eastmoney ids such as 1.000001 or 90.BK1036, in one request, by code."""
    text = fetcher.get(EM_ULIST_URL, params={"fltt": "2", "secids": ",".join(secids), "fields": EM_QUOTE_FIELDS},
                       source="eastmoney")
    rows = em_rows(em_json(text, scratch, label), scratch, label)
    quotes = [em_quote(r, scratch, label) for r in rows]
    return {q["code"]: q for q in quotes}


def fetch_pool(fetcher: Fetcher, scratch: Path, kind: str, day: date) -> tuple[int, list[dict]]:
    """One of the three limit lists for `day`: (the count, the stocks). A date with no list, such as a
    holiday, comes back as a count of 0, the same as a day with none: the caller tells them apart."""
    page, sort, label = POOLS[kind]
    text = fetcher.get(EM_POOL_URL + page, source="eastmoney", params={
        "ut": EM_POOL_UT, "dpt": "wz.ztzt", "Pageindex": "0", "pagesize": "10000", "sort": sort,
        "date": day.strftime("%Y%m%d")})
    data = em_json(text, scratch, label)
    body = data.get("data")
    if body is None:
        return 0, []
    pool = body.get("pool") if isinstance(body, dict) else "bad"
    count = body.get("tc") if isinstance(body, dict) else None
    pool = pool or []
    good = (isinstance(count, int) and isinstance(pool, list) and len(pool) <= count
            and all(isinstance(p, dict) and re.fullmatch(r"\d{6}", str(p.get("c", ""))) and isinstance(p.get("n"), str)
                    for p in pool))
    if not good:
        path = save_raw(scratch, f"eastmoney_{label}", text)
        raise FormatChanged(f"Eastmoney's {label} reply is not in the expected form, so its format may have changed. "
                            f"The reply was saved to {path} for the user.")
    return count, pool


# --------------------------------------------------------------------------- shared files


def resolve_anywhere(root: Path, paths: dict, key: str) -> Path:
    """A paths.json key that may sit outside shared_files, such as scratch or the market cache."""
    if key not in paths:
        raise Problem(f'"{key}" is not a key in paths.json.', SOURCE_ERROR)
    raw = paths[key].get("path", "")
    if not raw.startswith(L.ROOT_PREFIX):
        raise Problem(f'The path for "{key}" in paths.json does not start with {L.ROOT_PREFIX}.', SOURCE_ERROR)
    path = (root / raw[len(L.ROOT_PREFIX):]).resolve()
    if root.resolve() not in path.parents:
        raise Problem(f'"{key}" points outside the OpenClaw folder.', SOURCE_ERROR)
    return path


def read_json(path: Path, what: str):
    if not path.is_file():
        raise Problem(f"{what} was not found at {path}.", SOURCE_ERROR)
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise Problem(f"{what} could not be read ({e}).", SOURCE_ERROR)


class Shared:
    """Everything the commands read from the OpenClaw folder."""

    def __init__(self, root: Path):
        self.root = root
        try:
            self.paths = L.load_paths(root)
        except L.Refused as e:
            raise Problem(e.problems[0], SOURCE_ERROR)
        self.scratch = resolve_anywhere(root, self.paths, "scratch")
        self.cache = resolve_anywhere(root, self.paths, "market cache")

    def file(self, key: str) -> Path:
        try:
            return L.resolve_key(self.root, self.paths, key)
        except L.Refused as e:
            raise Problem(e.problems[0], SOURCE_ERROR)

    # The calendar

    def closed_days(self) -> tuple[set[date], set[str]]:
        data = read_json(self.file("market calendar"), "market calendar")
        closed = {date.fromisoformat(d) for days in (data.get("closed_weekdays") or {}).values() for d in days}
        return closed, set((data.get("closed_weekdays") or {}).keys())

    def is_session(self, day: date) -> bool:
        closed, _ = self.closed_days()
        return day.weekday() < 5 and day not in closed

    def sessions_before(self, day: date, n: int) -> list[str]:
        closed, _ = self.closed_days()
        found, d = [], day
        while len(found) < n:
            d -= timedelta(days=1)
            if d.weekday() < 5 and d not in closed:
                found.append(d.isoformat())
        return list(reversed(found))

    # Data files

    def tracked_stocks(self) -> list[dict]:
        data = read_json(self.file("tracked stocks"), "tracked stocks")
        stocks = []
        for group in (data or {}).values():
            for sector, items in (group or {}).items():
                for s in items or []:
                    if isinstance(s, dict) and s.get("tracking") in ("active", "passive") and s.get("code"):
                        stocks.append({"code": str(s["code"]).strip().upper(), "name": s.get("name"),
                                       "tracking": s["tracking"], "sector": sector})
        return stocks

    def sector_boards(self) -> tuple[list[dict], str | None]:
        """Each active sector in sectors.md with its price board, read from its `- Price board:` line:
        ([{"sector", "board_name", "board_code"}], a problem reading the file or None). A sector with no
        such line has board_code None."""
        path = self.file("sectors")
        if not path.is_file():
            return [], f"sectors was not found at {path}"
        sectors, current = [], None
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line.startswith("## "):
                current = {"sector": line[3:].strip(), "board_name": None, "board_code": None, "active": True}
                sectors.append(current)
            elif current is not None:
                status = re.match(r"^-\s*Status:\s*(\w+)", line)
                if status:
                    current["active"] = status.group(1).lower() != "inactive"
                board = re.match(r"^-\s*Price board:\s*(.*?)\s*\((BK\d{4})\)\s*$", line)
                if board:
                    current["board_name"], current["board_code"] = board.group(1) or None, board.group(2)
        return [{k: s[k] for k in ("sector", "board_name", "board_code")} for s in sectors if s["active"]], None

    def tracked_indices(self) -> list[dict]:
        data = read_json(self.file("tracked indices"), "tracked indices")
        return [i for i in data.get("indices", []) if isinstance(i, dict) and i.get("code")]

    def notable_guide(self) -> dict:
        data = read_json(self.file("notable days"), "notable days")
        guide = {k: data.get(k) for k in ("move_share_of_limit", "turnover_multiple", "comparison_sessions")}
        if not all(isinstance(v, (int, float)) and v > 0 for v in guide.values()):
            raise Problem("notable days is missing one of its three figures, or one is not a positive number.", SOURCE_ERROR)
        guide["comparison_sessions"] = int(guide["comparison_sessions"])
        return guide

    def recorded(self) -> dict[str, dict[str, dict]]:
        """Figures from market closes, by code and then by date. Where a session has a correction, the
        latest entry stands."""
        path = self.file("market closes")
        try:
            entries, _, _, _ = L.read_log(path)
        except L.Refused as e:
            raise Problem(e.problems[0], SOURCE_ERROR)
        latest = {}
        for e in entries:
            if L.valid_date(e.get("trading_date")):
                latest[e["trading_date"]] = e
        by_code: dict[str, dict[str, dict]] = {}
        for day, e in latest.items():
            for item in (e.get("indices") or []) + (e.get("stocks") or []):
                if isinstance(item, dict) and item.get("code"):
                    by_code.setdefault(str(item["code"]).upper(), {})[day] = item
        return by_code

    # The cache

    def cache_path(self, code: str) -> Path:
        return self.cache / f"{code}.json"

    def read_cache(self, code: str) -> dict | None:
        path = self.cache_path(code)
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data.get("bars"), list) else None
        except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
            return None  # a broken cache is simply fetched again

    def write_cache(self, code: str, bars: list[dict], adjusted: bool, fetched_on: date) -> None:
        self.cache.mkdir(parents=True, exist_ok=True)
        path = self.cache_path(code)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"code": code, "adjusted": adjusted, "fetched_on": fetched_on.isoformat(),
                                   "bars": bars}, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)


# --------------------------------------------------------------------------- calculations


def mean(values) -> float | None:
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def median(values) -> float | None:
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def ratio(a, b) -> float | None:
    return a / b if a is not None and b else None


def merge_window(recorded: dict[str, dict], cache: dict | None, before: str) -> dict[str, dict]:
    """The sessions before `before`, from market closes and the cache together. Price levels come from
    the cache up to its last day, so a stock's prices are all adjusted the same way; after that, from
    market closes. Turnover comes from market closes where it has the day, otherwise from the cache."""
    cache_bars = {b["date"]: b for b in (cache or {}).get("bars", [])}
    cache_end = max(cache_bars) if cache_bars else ""
    days = sorted(d for d in set(recorded) | set(cache_bars) if d < before)
    merged = {}
    for d in days:
        rec, bar = recorded.get(d), cache_bars.get(d)
        price_from = bar if bar and d <= cache_end else rec
        if price_from is None:
            price_from = bar or rec
        turnover_from = rec if rec and rec.get("turnover_yi") is not None else bar
        merged[d] = {
            "close": price_from.get("close"), "high": price_from.get("high"), "low": price_from.get("low"),
            "change_pct": (rec or {}).get("change_pct", (bar or {}).get("change_pct")),
            "turnover_yi": (turnover_from or {}).get("turnover_yi"),
            "turnover_rate": (rec if rec and rec.get("turnover_rate") is not None else bar or {}).get("turnover_rate"),
        }
    return merged


def swings_reading(moves: list[float | None], turbulent: float, calm: float) -> tuple[str | None, str]:
    """The market state readme's starting guide. `moves` is oldest first and ends with the session
    being read. Returns (calm | normal | turbulent | None, how it was decided)."""
    moves = [m for m in moves if m is not None]
    last5, last10 = moves[-5:], moves[-10:]
    big = sum(1 for m in last5 if abs(m) >= turbulent)
    over = sum(1 for m in last10 if abs(m) >= calm)
    if big >= 2:
        return "turbulent", f"{big} of the last {len(last5)} sessions moved {turbulent}% or more"
    if len(last5) >= 5 and over:
        return "normal", (f"{big} of the last 5 moved {turbulent}% or more; {over} of the last {len(last10)} "
                          f"moved {calm}% or more")
    if len(last10) >= 10:
        return "calm", f"none of the last 10 sessions moved {calm}% or more"
    return None, f"only {len(moves)} sessions of moves are available, and the rule needs 10"


def turning_points(points: list[tuple[str, float, float]], pct: float):
    """A zigzag: the highs and lows between which the price moved at least `pct`. `points` are
    (date, high, low), oldest first. Returns (confirmed [(kind, date, price)], the latest extreme, not
    yet confirmed, or None)."""
    if not points:
        return [], None
    pivots, trend, ext = [], None, 0
    hi = lo = 0
    for i, (_, h, low) in enumerate(points):
        if trend is None:
            if h > points[hi][1]:
                hi = i
            if low < points[lo][2]:
                lo = i
            if points[hi][1] >= points[lo][2] * (1 + pct / 100):
                if lo < hi:
                    pivots.append(("low", lo))
                    trend, ext = "up", hi
                else:
                    pivots.append(("high", hi))
                    trend, ext = "down", lo
        elif trend == "up":
            if h >= points[ext][1]:
                ext = i
            elif low <= points[ext][1] * (1 - pct / 100):
                pivots.append(("high", ext))
                trend, ext = "down", i
        else:
            if low <= points[ext][2]:
                ext = i
            elif h >= points[ext][2] * (1 + pct / 100):
                pivots.append(("low", ext))
                trend, ext = "up", i

    def as_point(kind, i):
        return kind, points[i][0], points[i][1] if kind == "high" else points[i][2]

    confirmed = [as_point(k, i) for k, i in pivots]
    latest = as_point("high" if trend == "up" else "low", ext) if trend else None
    return confirmed, latest


def drop_unfinished(bars: list[dict]) -> list[dict]:
    """Leave out today's bar if the session has not closed: it holds intraday prices."""
    now = L.now_shanghai()
    if bars and bars[-1]["date"] == now.date().isoformat() and now.time() < CLOSE_TIME:
        return bars[:-1]
    return bars


def weekly_closes(bars: list[dict]) -> list[dict]:
    weeks: dict[tuple, dict] = {}
    for b in bars:
        year, week, _ = date.fromisoformat(b["date"]).isocalendar()
        weeks[(year, week)] = b  # bars are oldest first, so the last one in a week stays
    return [{"date": b["date"], "close": b["close"]} for _, b in sorted(weeks.items())]


# --------------------------------------------------------------------------- formatting


def fmt(value, digits: int = 2, unit: str = "") -> str:
    return "n/a" if value is None else f"{value:,.{digits}f}{unit}"


def pct(value, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    return f"{round(value, digits) + 0.0:+.{digits}f}%"  # + 0.0 turns -0.0 into 0.0


def times(value) -> str:
    return "n/a" if value is None else f"{value:.1f}×"


def r2(value):
    return None if value is None else round(value, 2)


def span(days: list[str]) -> str:
    if not days:
        return "no sessions"
    return f"{len(days)} session{'s' if len(days) != 1 else ''}, {days[0]} to {days[-1]}"


# --------------------------------------------------------------------------- the close command


def parse_day(text: str, option: str) -> date:
    if not L.valid_date(text):
        raise Problem(f'{option} must be a date written like "2026-12-10".')
    return date.fromisoformat(text)


def get_window(shared: Shared, fetcher: Fetcher, code: str, day: date, recorded: dict, expected: list[str],
               adjusted: bool, notes: list[str], force: bool = False) -> dict[str, dict]:
    """The sessions before `day` for one code. Fetches a year of bars into the cache when market closes
    and the cache together do not have every expected session, or when `force` is set (after an
    ex-rights day)."""
    cache = shared.read_cache(code)
    window = merge_window(recorded, cache, day.isoformat())
    missing = [d for d in expected if d not in window]
    if missing or force:
        try:
            bars = fetch_bars(fetcher, shared.scratch, code, day - timedelta(days=HISTORY_CALENDAR_DAYS),
                              day - timedelta(days=1), adjusted)
        except SourceProblem as e:
            notes.append(f"{code}: the comparison bars could not be fetched ({e.message})")
            return window
        if bars:
            shared.write_cache(code, bars, adjusted, day)
            window = merge_window(recorded, {"bars": bars}, day.isoformat())
    return window


def compare_stock(today: dict, window: dict[str, dict], n: int) -> dict:
    days = sorted(window)[-n:]
    rows = [window[d] for d in days]
    last5 = rows[-5:]
    high_day = max(days, key=lambda d: window[d]["high"] or float("-inf"), default=None)
    low_day = min(days, key=lambda d: window[d]["low"] or float("inf"), default=None)
    out = {
        "days": days,
        "avg_turnover": mean(r["turnover_yi"] for r in rows),
        "avg_rate": mean(r["turnover_rate"] for r in rows),
        "avg_rate_5": mean(r["turnover_rate"] for r in last5),
        "avg_turnover_5": mean(r["turnover_yi"] for r in last5),
        "high": window[high_day]["high"] if high_day else None, "high_day": high_day,
        "low": window[low_day]["low"] if low_day else None, "low_day": low_day,
    }
    out["turnover_x"] = ratio(today.get("turnover_yi"), out["avg_turnover"])
    out["rate_x"] = ratio(today.get("turnover_rate"), out["avg_rate"])
    out["ratio_5"], out["ratio_5_basis"] = ratio(today.get("turnover_rate"), out["avg_rate_5"]), "换手率"
    if out["ratio_5"] is None:
        out["ratio_5"], out["ratio_5_basis"] = ratio(today.get("turnover_yi"), out["avg_turnover_5"]), "turnover"
    if out["high"] is not None and out["low"] is not None and out["high"] > out["low"] and today.get("close") is not None:
        out["position"] = (today["close"] - out["low"]) / (out["high"] - out["low"]) * 100
    else:
        out["position"] = None
    return out


def rule_checks(today: dict, cmp: dict, guide: dict, limit_pct: float, limit_note: str) -> tuple[list[str], list[str]]:
    """The notable-day starting guide, checked mechanically. Returns (rules met, rules not checked)."""
    met, unchecked = [], []
    move_bar = guide["move_share_of_limit"] * limit_pct
    if today.get("change_pct") is not None and abs(today["change_pct"]) >= move_bar:
        met.append(f"moved {pct(today['change_pct'])}, at least {guide['move_share_of_limit']:.0%} of the {limit_note} limit ({move_bar:.1f}%)")
    if today.get("limit_up") is not None:
        if today["close"] >= today["limit_up"] - 0.001:
            met.append(f"closed at the limit-up price {fmt(today['limit_up'])}")
        elif today["high"] >= today["limit_up"] - 0.001:
            met.append(f"touched the limit-up price {fmt(today['limit_up'])} but closed below it")
        if today["close"] <= today["limit_down"] + 0.001:
            met.append(f"closed at the limit-down price {fmt(today['limit_down'])}")
        elif today["low"] <= today["limit_down"] + 0.001:
            met.append(f"touched the limit-down price {fmt(today['limit_down'])} but closed above it")
    multiple = cmp["turnover_x"] if cmp["turnover_x"] is not None else cmp["rate_x"]
    if len(cmp["days"]) < 5 or multiple is None:
        unchecked.append(f"turnover against its norm: only {len(cmp['days'])} earlier sessions are available")
    elif multiple >= guide["turnover_multiple"]:
        met.append(f"turnover {times(multiple)} its average over the last {len(cmp['days'])} sessions (rule: {guide['turnover_multiple']}×)")
    unchecked.append("a break of a known level, and divergence from its sector: for you to judge")
    return met, unchecked


LARGE_CAPS = ("上证50", "000016.SH")
SMALL_CAPS = ("中证1000", "000852.SH")
INDUSTRIES_SHOWN = 8


def eastmoney_close(shared: Shared, fetcher: Fetcher, day: date, use_latest: bool, shanghai_close: float | None) -> dict:
    """The part of the close that Tencent does not have: breadth, the three limit lists, and the board
    of each active sector. Prints its findings. A problem here never stops the Tencent figures: each
    figure not obtained is left null and listed in gaps."""
    market = {"advancers": None, "decliners": None, "unchanged": None, "limit_up": None, "limit_down": None,
              "failed_limit_up": None, "highest_streak": None, "limit_up_by_industry": None}
    gaps: list[str] = []
    failures: list[str] = []
    sources: list[str] = []
    scratch = shared.scratch

    def attempt(label: str, fetch):
        if fetcher.stopped_for("eastmoney"):
            gaps.append(f"{label}: not fetched, after an earlier problem with Eastmoney")
            return None
        try:
            return fetch()
        except SourceProblem as e:
            failures.append(e.message)
            gaps.append(f"{label}: could not be fetched from Eastmoney")
            return None

    print()
    print(f"MARKET — source {EM_SOURCE} (Eastmoney)")

    # Breadth. Eastmoney gives it for the latest session only, so its date and its 上证指数 are checked.
    breadth_label = "market.advancers, decliners and unchanged"
    if not use_latest:
        gaps.append(f"{breadth_label}: Eastmoney gives these only for the latest session, after its close")
    else:
        quotes = attempt(breadth_label, lambda: em_quotes(fetcher, scratch, [secid for _, secid, _ in BREADTH], "breadth"))
        if quotes is not None:
            rows = [quotes.get(code[:6]) for _, _, code in BREADTH]
            problem = None
            if None in rows:
                problem = "Eastmoney's reply did not include both 上证指数 and 深证综指"
            elif any(r["day"] != day for r in rows):
                problem = f"Eastmoney's figures are from {rows[0]['day']}, not {day}"
            elif shanghai_close is None:
                problem = "there was no Tencent close for 上证指数 to check Eastmoney's figures against"
            elif rows[0]["price"] is None or abs(rows[0]["price"] - shanghai_close) > 0.011:
                problem = (f"Eastmoney's 上证指数 is {fmt(rows[0]['price'])} but Tencent's close is {fmt(shanghai_close)}, "
                           "so its counts may not be from the close")
            if problem:
                gaps.append(f"{breadth_label}: {problem}")
            else:
                up, down, flat = (sum(r[k] for r in rows) for k in ("up", "down", "unchanged"))
                market.update(advancers=up, decliners=down, unchanged=flat)
                sources.append(f"market breadth: {EM_SOURCE}, 上证指数 + 深证综指 counts (沪深两市, without Beijing)")
                print(f"  advancers {up:,}, decliners {down:,}, unchanged {flat:,} (Shanghai and Shenzhen, without Beijing)")

    # The limit lists, by date. The limit-up list comes first: an empty one means there is no list for
    # this date, and then an empty failed or limit-down list cannot be read as "none" either.
    found = attempt("market.limit_up, highest_streak and limit_up_by_industry", lambda: fetch_pool(fetcher, scratch, "limit_up", day))
    if found is not None and found[0] == 0:
        gaps.append(f"market.limit_up and the other limit figures: Eastmoney has no limit-up list for {day}")
    elif found is None:
        gaps.append("market.limit_down and failed_limit_up: not fetched, since the limit-up list was missing")
    else:
        count, pool = found
        streak = lambda p: p["lbc"] if isinstance(p.get("lbc"), int) else 1  # noqa: E731
        market["limit_up"] = count
        sources.append(f"limit-up, failed limit-up and limit-down lists: {EM_SOURCE} 涨停股池, 炸板股池, 跌停股池")
        print(f"  limit-up {count}")
        if pool:
            market["highest_streak"] = max(streak(p) for p in pool)
            leaders = [p["n"] for p in pool if streak(p) == market["highest_streak"]]
            print(f"  longest limit-up streak (连板高度): {market['highest_streak']} — {', '.join(leaders[:3])}"
                  + (f" and {len(leaders) - 3} more" if len(leaders) > 3 else ""))
        groups: dict[str, list[dict]] = {}
        for p in pool:
            groups.setdefault(p.get("hybk") or "(no industry given)", []).append(p)
        ranked = sorted(groups.items(), key=lambda kv: -len(kv[1]))
        market["limit_up_by_industry"] = [{"industry": k, "count": len(v)} for k, v in ranked if len(v) >= 2]

        failed = attempt("market.failed_limit_up", lambda: fetch_pool(fetcher, scratch, "failed", day))
        if failed is not None:
            market["failed_limit_up"] = failed[0]
            print(f"  failed limit-up (炸板) {failed[0]}: 炸板率 {failed[0] / (count + failed[0]):.0%} of the "
                  f"{count + failed[0]} that reached the limit")
        down_list = attempt("market.limit_down", lambda: fetch_pool(fetcher, scratch, "limit_down", day))
        if down_list is not None:
            market["limit_down"] = down_list[0]
            print(f"  limit-down {down_list[0]}")
        print("  LIMIT-UPS BY INDUSTRY (Eastmoney's industry names; industries with at least two)")
        for industry, stocks in [r for r in ranked if len(r[1]) >= 2][:INDUSTRIES_SHOWN]:
            names = ", ".join(p["n"] + (f" ({streak(p)}连板)" if streak(p) > 1 else "")
                              for p in sorted(stocks, key=streak, reverse=True)[:3])
            print(f"    {industry} {len(stocks)}: {names}" + (" ..." if len(stocks) > 3 else ""))
        if not market["limit_up_by_industry"]:
            print("    none: the limit-ups were spread over different industries")

    # Each active sector's price board, all in one request.
    print()
    print("SECTORS (each one's price board in sectors)")
    boards, problem = shared.sector_boards()
    if problem:
        gaps.append(f"sectors: {problem}")
    with_board = [b for b in boards if b["board_code"]]
    quotes = None  # stays None when the boards were not asked for, or the request failed
    if with_board and not use_latest:
        gaps.append("sectors' figures: Eastmoney gives board figures only for the latest session, after its close")
    elif with_board:
        ids = [f"90.{code}" for code in dict.fromkeys(b["board_code"] for b in with_board)]
        quotes = attempt("sectors' figures", lambda: em_quotes(fetcher, scratch, ids, "boards"))
        if quotes:
            sources.append(f"sectors: {EM_SOURCE} sector boards, named in index_used")
    sectors = []
    for b in boards:
        name, code = b["sector"], b["board_code"]
        entry = {"name": name, "index_used": None, "change_pct": None, "advancers": None, "decliners": None, "note": None}
        sectors.append(entry)
        if not code:
            gaps.append(f"sectors, {name}: no price board chosen yet")
            print(f"  {name}: no price board yet. Choose one with: board --find {name}")
            continue
        entry["index_used"] = f"{EM_SOURCE} {b['board_name'] or ''} ({code})".replace("  ", " ")
        q = (quotes or {}).get(code)
        if q is None:
            if quotes is not None:
                gaps.append(f"sectors, {name}: Eastmoney has no board {code} any more. Choose another with board --find")
            print(f"  {name}: no figures for board {code}")
            continue
        if q["day"] != day:
            gaps.append(f"sectors, {name}: the figures for board {code} are from {q['day']}, not {day}")
            print(f"  {name}: no figures for {day}")
            continue
        entry.update(index_used=f"{EM_SOURCE} {q['name']} ({code})", change_pct=r2(q["change_pct"]),
                     advancers=q["up"], decliners=q["down"])
        print(f"  {name}: {pct(q['change_pct'])}, {q['up']} up and {q['down']} down — board {q['name']} ({code}), {q['stocks']} stocks"
              + (f". Fewer than {MIN_BOARD_STOCKS} stocks, so one or two decide its move: choose a wider board"
                 if q["stocks"] < MIN_BOARD_STOCKS else ""))
        if b["board_name"] and b["board_name"] != q["name"]:
            print(f"    note: sectors calls this board {b['board_name']}, but Eastmoney now calls {code} {q['name']}. "
                  "Check that it is still the right board")
    if not boards and not problem:
        print("  none: sectors has no active entries")
    return {"market": market, "sectors": sectors, "gaps": gaps, "failures": failures, "sources": sources}


def cmd_close(args, shared: Shared, fetcher: Fetcher) -> int:
    day = parse_day(args.date, "--date")
    now = L.now_shanghai()
    if day > now.date():
        raise Problem(f"{day} is in the future.")
    if not shared.is_session(day):
        raise Problem(f"{day} is not a trading session in market calendar, so it has no closing figures.")
    if day == now.date() and now.time() < CLOSE_TIME:
        raise Problem(f"The {day} session has not closed yet (it is {now:%H:%M}). Run this after 15:00.")

    guide = shared.notable_guide()
    n = guide["comparison_sessions"]
    indices = shared.tracked_indices()
    stocks = shared.tracked_stocks()
    recorded = shared.recorded()
    expected = shared.sessions_before(day, n)
    expected_10 = expected[-10:]
    gaps: list[str] = []
    notes: list[str] = []
    source_failures: list[str] = []
    for s in list(stocks):
        if not CODE_RE.match(s["code"]):
            gaps.append(f"{s['code']} {s['name']}: not a code like 600519.SH in tracked stocks, so it was skipped")
            stocks.remove(s)
    for i in list(indices):
        if not CODE_RE.match(str(i["code"]).upper()):
            gaps.append(f"{i['code']}: not a code like 000001.SH in tracked indices, so it was skipped")
            indices.remove(i)
    extra_totals = [(name, code) for name, code in MARKET_TOTAL if code not in {i["code"] for i in indices}]

    figures: dict[str, dict] = {}
    quote_time = None
    all_codes = [i["code"] for i in indices] + [c for _, c in extra_totals] + [s["code"] for s in stocks]
    index_codes = {i["code"] for i in indices} | {c for _, c in extra_totals}

    # 1. One batch quote for everything. The quote holds only the latest session, so it is used only
    #    when `day` is that session and trading is not under way; otherwise, and for any code whose
    #    quote is from another day, the day's figures come from daily bars.
    today = now.date()
    trading_now = shared.is_session(today) and clock(9, 15) <= now.time() < CLOSE_TIME
    latest = today if shared.is_session(today) and now.time() >= CLOSE_TIME else date.fromisoformat(shared.sessions_before(today, 1)[0])
    quoted: dict[str, list[str]] = {}
    use_latest = day == latest and not trading_now  # also decides whether Eastmoney's latest figures fit
    if use_latest:
        try:
            text = fetcher.get(QUOTE_URL + ",".join(tencent_symbol(c) for c in all_codes), encoding="gbk")
            quoted = parse_quotes(text)
            if not quoted:
                path = save_raw(shared.scratch, "quote", text)
                raise FormatChanged(f"Tencent's quote reply had no quotes in the expected form. It was saved to {path}.")
        except FormatChanged:
            raise
        except SourceProblem as e:
            source_failures.append(e.message)
    for code in all_codes:
        fields = quoted.get(tencent_symbol(code))
        if fields is None or len(fields) < 10:
            continue  # Tencent has no quote for it, perhaps a wrong code: tried from bars below
        try:
            rec = quote_record(code, fields, code in index_codes)
        except FormatChanged as e:
            path = save_raw(shared.scratch, "quote", "~".join(fields))
            raise FormatChanged(f"Tencent's format may have changed: {e.message}. The reply was saved to {path} for the user.")
        if rec["quote_time"][:8] != day.strftime("%Y%m%d"):
            continue  # not this session: fetched from bars below
        if code in index_codes and rec["quote_time"][8:] < "150000":
            raise Problem(
                f"Tencent's quote for {code} is from {rec['quote_time'][8:10]}:{rec['quote_time'][10:12]}, before the "
                "close, so the closing figures are not final yet. Wait five minutes and run this again."
            )
        if code in index_codes:
            quote_time = quote_time or rec["quote_time"]
        figures[code] = rec

    for code in all_codes:
        if code in figures or fetcher.stopped_for("tencent"):
            continue
        try:
            bars = fetch_bars(fetcher, shared.scratch, code, day - timedelta(days=45), day, adjusted=False)
        except FormatChanged:
            raise
        except SourceProblem as e:
            source_failures.append(e.message)
            break
        bar = next((b for b in bars if b["date"] == day.isoformat()), None)
        if bar is None:
            gaps.append(f"{code}: no bar for {day} (suspended, or not yet published)")
            continue
        figures[code] = {**bar, "name": None, "from_bars": True, "limit_up": None, "limit_down": None,
                         "limit_pct": None, "prev_close": None}
        if code in index_codes:
            figures[code]["turnover_rate"] = None
        # these bars also serve as the comparison window
        shared_window = {b["date"]: b for b in bars if b["date"] < day.isoformat()}
        figures[code]["bars_window"] = shared_window

    for code in all_codes:
        if code not in figures and not any(code in g for g in gaps):
            gaps.append(f"{code}: no figures (the source stopped before it was reached)")

    # 2. Indices: figures and the swings reading.
    print(f"CLOSE {day} — source {SOURCE}" + (
        f", quote time {quote_time[8:10]}:{quote_time[10:12]}:{quote_time[12:]}" if quote_time else ", from daily bars"))
    print(f"Comparisons use up to the last {n} sessions before {day}, from market closes and the market cache.")
    print()
    print("INDICES")
    draft_indices, swings = [], {}
    shanghai = figures.get("000001.SH")
    for idx in indices:
        code, name = idx["code"], idx.get("name") or idx["code"]
        f = figures.get(code)
        if not f or f.get("suspended"):
            print(f"  {name} ({code}): no figures")
            draft_indices.append({"name": name, "code": code, "open": None, "high": None, "low": None, "close": None, "change_pct": None})
            continue
        draft_indices.append({"name": name, "code": code, "open": r2(f["open"]), "high": r2(f["high"]),
                              "low": r2(f["low"]), "close": r2(f["close"]), "change_pct": r2(f["change_pct"])})
        line = (f"  {name} ({code}): close {fmt(f['close'])}, {pct(f['change_pct'])}; "
                f"open {fmt(f['open'])}, high {fmt(f['high'])}, low {fmt(f['low'])}")
        print(line)
        rule = idx.get("swings")
        if idx.get("in_market_state") and isinstance(rule, dict):
            if f.get("bars_window") is not None:
                window = f["bars_window"]
            else:
                window = get_window(shared, fetcher, code, day, recorded.get(code, {}), expected_10, False, notes)
            moves = [window[d].get("change_pct") for d in sorted(window)[-9:]] + [f["change_pct"]]
            reading, why = swings_reading(moves, rule["turbulent_move_pct"], rule["calm_move_pct"])
            swings[name] = reading
            shown = ", ".join(pct(m, 1) for m in moves)
            print(f"    swings: {reading or 'not decided'} — {why}. Moves, oldest first, ending {day}: {shown}")
            if reading is None:
                gaps.append(f"market_state.swings for {name}: {why}")

    totals = [figures.get(code) for _, code in MARKET_TOTAL]
    market_turnover = None
    if all(t and t.get("turnover_yi") is not None for t in totals):
        market_turnover = sum(t["turnover_yi"] for t in totals)
        if not 500 <= market_turnover <= 80000:
            raise FormatChanged(
                f"沪深两市 turnover came to {fmt(market_turnover)}亿, outside any likely range, so the units in "
                "Tencent's reply may have changed."
            )
        print(f"  沪深两市 turnover (上证指数 + 深证综指 成交额): {fmt(market_turnover)}亿")
    else:
        gaps.append("market.turnover_yi: the 上证指数 or 深证综指 turnover was not available")
    large, small = figures.get(LARGE_CAPS[1]), figures.get(SMALL_CAPS[1])
    if large and small and large.get("change_pct") is not None and small.get("change_pct") is not None:
        lead = small["change_pct"] - large["change_pct"]
        print(f"  large against small caps: {LARGE_CAPS[0]} {pct(large['change_pct'])}, {SMALL_CAPS[0]} {pct(small['change_pct'])}: "
              + (f"{'small' if lead > 0 else 'large'} caps ahead by {abs(lead):.2f} points" if abs(lead) >= 0.005 else "level"))

    # 3. Eastmoney: the market's breadth, the limit lists, and each tracked sector's board.
    em = eastmoney_close(shared, fetcher, day, use_latest, (shanghai or {}).get("close"))
    gaps.extend(em["gaps"])
    source_failures.extend(em["failures"])

    # 4. Stocks: figures, comparisons and rule checks.
    print()
    print("STOCKS" if stocks else "STOCKS: none are active or passive in tracked stocks")
    draft_stocks = []
    for s in stocks:
        code = s["code"]
        f = figures.get(code)
        base = {"code": code, "name": s["name"], "tracking": s["tracking"]}
        empty = {"open": None, "high": None, "low": None, "close": None, "change_pct": None,
                 "turnover_yi": None, "turnover_rate": None, "notable": None}
        if not f:
            print(f"  {code} {s['name']} ({s['tracking']}): no figures")
            draft_stocks.append({**base, **empty})
            continue
        if f.get("suspended"):
            print(f"  {code} {s['name']} ({s['tracking']}): did not trade on {day} (suspended)")
            gaps.append(f"{code}: did not trade on {day} (suspended)")
            draft_stocks.append({**base, **empty})
            continue

        name = s["name"] or f.get("name")
        if f.get("limit_pct"):
            limit_pct, limit_note = f["limit_pct"], f"{f['limit_pct']:.0f}%"
        else:
            limit_pct, limit_note = limit_pct_for(code, name)

        # The comparison window, with the ex-rights check: Tencent's 昨收 against our last close.
        if f.get("bars_window") is not None:
            window = f["bars_window"]
            ex_rights = None
        else:
            window = get_window(shared, fetcher, code, day, recorded.get(code, {}), expected, True, notes)
            ex_rights = None
            last_day = max(window) if window else None
            if f.get("prev_close") and last_day and window[last_day].get("close") is not None:
                stored = window[last_day]["close"]
                if abs(stored - f["prev_close"]) > EX_RIGHTS_TOLERANCE:
                    ex_rights = (f"Tencent's previous close is {fmt(f['prev_close'])} but the stored close for "
                                 f"{last_day} is {fmt(stored)}: probably an ex-rights or ex-dividend day (除权除息)")
                    window = get_window(shared, fetcher, code, day, recorded.get(code, {}), expected, True, notes, force=True)

        cmp = compare_stock(f, window, n)
        met, unchecked = rule_checks(f, cmp, guide, limit_pct, limit_note)
        vs = None
        if shanghai and shanghai.get("change_pct") is not None:
            vs = f["change_pct"] - shanghai["change_pct"]

        print(f"  {code} {name} ({s['tracking']}, sector {s['sector']})")
        print(f"    close {fmt(f['close'])}, {pct(f['change_pct'])}"
              + (f" ({pct(vs)} against 上证指数)" if vs is not None else "")
              + f"; open {fmt(f['open'])}, high {fmt(f['high'])}, low {fmt(f['low'])}")
        period = f"its average over {span(cmp['days'])}"
        print(f"    turnover {fmt(f['turnover_yi'])}亿 = {times(cmp['turnover_x'])} {period} ({fmt(cmp['avg_turnover'])}亿)")
        if f.get("turnover_rate") is not None:
            print(f"    换手率 {fmt(f['turnover_rate'])}% = {times(cmp['rate_x'])} its average over the same sessions ({fmt(cmp['avg_rate'])}%)")
        print(f"    {cmp['ratio_5_basis']} against its average over the last 5 sessions (量比 at the close): {times(cmp['ratio_5'])}")
        if cmp["high"] is not None:
            position = cmp["position"]
            if position is None:
                where = "not placed, as the range is flat"
            elif position > 100:
                where = "above that range's high"
            elif position < 0:
                where = "below that range's low"
            else:
                where = f"{position:.0f}% of the way up that range"
            print(f"    range over those sessions: high {fmt(cmp['high'])} on {cmp['high_day']}, low {fmt(cmp['low'])} "
                  f"on {cmp['low_day']}; today's close is {where}")
            if f["high"] > cmp["high"]:
                print(f"    today's high {fmt(f['high'])} is above that range's high")
            if f["low"] < cmp["low"]:
                print(f"    today's low {fmt(f['low'])} is below that range's low")
        if ex_rights:
            print(f"    EX-RIGHTS: {ex_rights}. Earlier prices were fetched again, adjusted (前复权), for the comparisons.")
        print(f"    rule checks met: {'; '.join(met) if met else 'none'}")
        print(f"    not checked: {'; '.join(unchecked)}")

        draft_stocks.append({**base, "open": r2(f["open"]), "high": r2(f["high"]), "low": r2(f["low"]),
                             "close": r2(f["close"]), "change_pct": r2(f["change_pct"]),
                             "turnover_yi": r2(f["turnover_yi"]), "turnover_rate": r2(f.get("turnover_rate")),
                             "notable": None})
        if f.get("turnover_rate") is None:
            gaps.append(f"{code}: turnover_rate was not in the source's reply")

    # 5. The draft entry.
    fetched_at = now.strftime("%Y-%m-%d %H:%M")
    sources = [f"{SOURCE} (qt.gtimg.cn quote and daily bars), fetched {fetched_at}"
               + (f", quote time {quote_time[8:10]}:{quote_time[10:12]}" if quote_time else ""),
               "turnover_rate: 腾讯行情 换手率", "market.turnover_yi: 上证指数 + 深证综指 成交额 (沪深两市), 腾讯行情"]
    sources.extend(f"{s}, fetched {fetched_at}" for s in em["sources"])
    draft = {
        "trading_date": day.isoformat(),
        "indices": draft_indices,
        "market": {"turnover_yi": r2(market_turnover), **em["market"]},
        "sectors": em["sectors"],
        "stocks": draft_stocks,
        "market_state": {"swings": swings, "consensus": None, "working_hypothesis": None},
        "sources": sources,
        "gaps": gaps,
        "corrects": None,
    }
    shared.scratch.mkdir(parents=True, exist_ok=True)
    draft_path = shared.scratch / f"market_close_{day.isoformat()}.json"
    draft_path.write_text(json.dumps(draft, ensure_ascii=False, indent=2), encoding="utf-8")

    print()
    print(f"DRAFT market closes entry: {draft_path}")
    print("  Filled in: indices, market, sectors' figures, stocks' figures, market_state.swings, sources, gaps.")
    print("  For you to fill in: each sector's note; market_state consensus and working_hypothesis; each stock's "
          "notable; and any gap you find. A figure listed below as a gap stays null.")
    for g in gaps:
        print(f"  GAP: {g}")
    for note in notes:
        print(f"  NOTE: {note}")
    print(f"Requests: {fetcher.count} (limit {fetcher.cap})")
    if source_failures:
        for failure in source_failures:
            print(f"ERROR: {failure}")
        return SOURCE_ERROR
    return OK


# --------------------------------------------------------------------------- the history command


def cmd_history(args, shared: Shared, fetcher: Fetcher) -> int:
    code = check_code(args.code)
    end = parse_day(args.date, "--date") if args.date else L.now_shanghai().date()
    tracked = {s["code"]: s for s in shared.tracked_stocks()}
    name = args.name or (tracked.get(code) or {}).get("name")
    guide = shared.notable_guide()
    n = guide["comparison_sessions"]

    bars = drop_unfinished(fetch_bars(fetcher, shared.scratch, code, end - timedelta(days=HISTORY_CALENDAR_DAYS), end, adjusted=True))
    if not bars:
        raise Problem(f"Tencent returned no daily bars for {code}. Check the code. If it is right, tell the user: "
                      "the source may have changed.")
    shared.write_cache(code, bars, True, end)
    limit_pct, limit_note = limit_pct_for(code, name)

    table = shared.scratch / f"history_{code}_{end.isoformat()}.csv"
    shared.scratch.mkdir(parents=True, exist_ok=True)
    lines = ["date,open,high,low,close,change_pct,turnover_yi,turnover_rate"]
    for b in bars:
        lines.append(",".join(str(x) for x in (b["date"], b["open"], b["high"], b["low"], b["close"],
                                                 "" if b["change_pct"] is None else round(b["change_pct"], 2),
                                                 "" if b["turnover_yi"] is None else round(b["turnover_yi"], 3),
                                                 "" if b["turnover_rate"] is None else b["turnover_rate"])))
    table.write_text("\n".join(lines) + "\n", encoding="utf-8")

    last = bars[-1]
    print(f"HISTORY {code} {name or '(name not known)'} — {SOURCE} daily bars, adjusted (前复权) to {last['date']} prices, "
          f"{span([b['date'] for b in bars])}")
    print(f"All bars: {table}")
    print(f"Daily limit used for the rules: {limit_note}")
    print()
    year = bars[-250:]
    hi = max(year, key=lambda b: b["high"])
    lo = min(year, key=lambda b: b["low"])
    print("RANGE")
    print(f"  over the last {len(year)} sessions: high {fmt(hi['high'])} on {hi['date']}, low {fmt(lo['low'])} on {lo['date']}. "
          f"Last close {fmt(last['close'])} on {last['date']}.")
    print()
    pivots, latest = turning_points([(b["date"], b["high"], b["low"]) for b in bars], STOCK_SWING_PCT)
    print(f"TURNING POINTS (reversals of {STOCK_SWING_PCT:.0f}% or more, by daily high and low)")
    previous = None
    for kind, d, price in pivots:
        change = f" ({pct((price / previous - 1) * 100, 1)} from the one before)" if previous else ""
        print(f"  {d} {kind} {fmt(price)}{change}")
        previous = price
    if latest:
        kind, d, price = latest
        direction = "rising" if kind == "high" else "falling"
        print(f"  since then: {direction}; the {'highest' if kind == 'high' else 'lowest'} point so far is {fmt(price)} on {d} "
              "(not yet a turning point)")
    if not pivots and not latest:
        print(f"  none: the price stayed within a {STOCK_SWING_PCT:.0f}% band")
    print()
    print("TYPICAL TRADING (medians)")
    for k in (20, 60):
        chunk = bars[-k:]
        ranges = [(bars[i]["high"] - bars[i]["low"]) / bars[i - 1]["close"] * 100
                  for i in range(max(1, len(bars) - k), len(bars)) if bars[i - 1]["close"]]
        print(f"  last {len(chunk)} sessions: daily move {fmt(median(abs(b['change_pct']) for b in chunk if b['change_pct'] is not None))}%, "
              f"daily range (high − low) {fmt(median(ranges))}% of the previous close, "
              f"turnover {fmt(median(b['turnover_yi'] for b in chunk))}亿, 换手率 {fmt(median(b['turnover_rate'] for b in chunk))}%")
    print()
    seed = bars[-SEED_SESSIONS:]
    print(f"CANDIDATE NOTABLE DAYS, last {len(seed)} sessions (rule checks only: research each one and decide)")
    found = 0
    start = len(bars) - len(seed)
    for i in range(start, len(bars)):
        b = bars[i]
        if b["change_pct"] is None:
            continue
        reasons = []
        if abs(b["change_pct"]) >= guide["move_share_of_limit"] * limit_pct:
            reasons.append(f"move at least {guide['move_share_of_limit']:.0%} of the limit")
        if abs(b["change_pct"]) >= limit_pct - 0.15:
            reasons.append("at or near the limit (worked out from adjusted prices, so approximate)")
        prior = bars[max(0, i - n):i]
        multiple = ratio(b["turnover_yi"], mean(p["turnover_yi"] for p in prior)) if len(prior) >= 5 else None
        if multiple is not None and multiple >= guide["turnover_multiple"]:
            reasons.append(f"turnover {times(multiple)} its prior {len(prior)}-session average")
        if reasons:
            found += 1
            print(f"  {b['date']}  {pct(b['change_pct'])}  turnover {fmt(b['turnover_yi'])}亿"
                  f" ({times(multiple)} average)  [{'; '.join(reasons)}]")
    if not found:
        print("  none met the rules")
    print("  Not checked: breaks of known levels, and divergence from the sector.")
    print(f"Requests: {fetcher.count} (limit {fetcher.cap})")
    return OK


# --------------------------------------------------------------------------- the index-history command


def cmd_index_history(args, shared: Shared, fetcher: Fetcher) -> int:
    end = parse_day(args.date, "--date") if args.date else L.now_shanghai().date()
    indices = shared.tracked_indices()
    if args.code:
        code = check_code(args.code)
        chosen = [i for i in indices if i["code"] == code] or [{"name": code, "code": code}]
    else:
        chosen = [i for i in indices if i.get("in_market_state")]
    failures = []
    print(f"INDEX HISTORY to {end} — {SOURCE} daily bars")
    for idx in chosen:
        code, name = idx["code"], idx.get("name") or idx["code"]
        print()
        try:
            bars = drop_unfinished(fetch_bars(fetcher, shared.scratch, code, end - timedelta(days=HISTORY_CALENDAR_DAYS), end, adjusted=False))
        except FormatChanged:
            raise
        except SourceProblem as e:
            failures.append(e.message)
            print(f"{name} ({code}): not fetched")
            break
        if not bars:
            print(f"{name} ({code}): Tencent returned no bars")
            continue
        shared.write_cache(code, bars, False, end)
        weeks = weekly_closes(bars)
        print(f"{name} ({code}): {span([b['date'] for b in bars])}")
        shown = weeks[-WEEKS_SHOWN:]
        print(f"  WEEKLY CLOSES, last {len(shown)} weeks (each week's last session):")
        for i in range(0, len(shown), 6):
            print("    " + "; ".join(f"{w['date']} {fmt(w['close'])}" for w in shown[i:i + 6]))
        pivots, latest = turning_points([(w["date"], w["close"], w["close"]) for w in weeks], INDEX_SWING_PCT)
        print(f"  TURNING POINTS in weekly closes over {len(weeks)} weeks (reversals of {INDEX_SWING_PCT:.0f}% or more):")
        previous = None
        for kind, d, price in pivots:
            change = f" ({pct((price / previous - 1) * 100, 1)} from the one before)" if previous else ""
            print(f"    {d} {kind} {fmt(price)}{change}")
            previous = price
        last = bars[-1]
        if pivots:
            kind, d, price = pivots[-1]
            print(f"  move since the last turning point ({d} {kind}, {fmt(price)}): "
                  f"{pct((last['close'] / price - 1) * 100, 1)} to {fmt(last['close'])} on {last['date']}")
        if latest:
            kind, d, price = latest
            print(f"  since then: {'rising' if kind == 'high' else 'falling'}, the {'highest' if kind == 'high' else 'lowest'} "
                  f"weekly close so far {fmt(price)} on {d} (not yet a turning point)")
        rule = idx.get("swings")
        moves = [b["change_pct"] for b in bars[-10:]]
        print(f"  last 10 daily moves, oldest first: {', '.join(pct(m, 1) for m in moves)}")
        if isinstance(rule, dict):
            reading, why = swings_reading(moves, rule["turbulent_move_pct"], rule["calm_move_pct"])
            print(f"  swings on {last['date']}: {reading or 'not decided'} — {why}")
    print()
    print(f"Requests: {fetcher.count} (limit {fetcher.cap})")
    if failures:
        for failure in failures:
            print(f"ERROR: {failure}")
        return SOURCE_ERROR
    return OK


# --------------------------------------------------------------------------- the quote command

MAX_QUOTE_CODES = 60  # keeps the address short enough for Tencent


def cmd_quote(args, shared: Shared, fetcher: Fetcher) -> int:
    codes = list(dict.fromkeys(check_code(c) for c in args.codes.split(",") if c.strip()))
    if not codes:
        raise Problem("--codes needs at least one code, such as 600519.SH.")
    if len(codes) > MAX_QUOTE_CODES:
        raise Problem(f"--codes has {len(codes)} codes; at most {MAX_QUOTE_CODES} fit in one request. Split them.")
    now = L.now_shanghai()
    text = fetcher.get(QUOTE_URL + ",".join(tencent_symbol(c) for c in codes), encoding="gbk")
    quoted = parse_quotes(text)
    if not quoted:
        path = save_raw(shared.scratch, "quote", text)
        raise FormatChanged(f"Tencent's quote reply had no quotes in the expected form. It was saved to {path}.")

    print(f"QUOTE — source {SOURCE}, fetched {now:%Y-%m-%d %H:%M} Shanghai time")
    for code in codes:
        fields = quoted.get(tencent_symbol(code))
        if fields is None or len(fields) < 10:
            print(f"  {code}: Tencent has no quote for this code. Check that it is right.")
            continue
        try:
            rec = quote_record(code, fields, is_index_code(code))
        except FormatChanged as e:
            path = save_raw(shared.scratch, "quote", "~".join(fields))
            raise FormatChanged(f"Tencent's format may have changed: {e.message}. The reply was saved to {path} for the user.")
        stamp = rec["quote_time"]
        day, hhmm = f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}", f"{stamp[8:10]}:{stamp[10:12]}"
        if rec.get("suspended"):
            print(f"  {code} {rec['name']}: did not trade on {day} (suspended)")
            continue
        final = day < now.date().isoformat() or (stamp[8:] >= "150000" and now.time() >= CLOSE_TIME)
        status = f"closing figures for {day}" if final else f"INTRADAY, as of {hhmm} on {day}: not a close"
        print(f"  {code} {rec['name']} — {status}")
        price_word = "close" if final else "price"
        print(f"    {price_word} {fmt(rec['close'])}, {pct(rec['change_pct'])} on the previous close {fmt(rec['prev_close'])}; "
              f"open {fmt(rec['open'])}, high {fmt(rec['high'])}, low {fmt(rec['low'])}")
        extra = f"    turnover {fmt(rec['turnover_yi'])}亿" + ("" if final else " so far")
        if rec.get("turnover_rate") is not None:
            extra += f", 换手率 {fmt(rec['turnover_rate'])}%"
        if rec.get("limit_up") is not None:
            extra += f"; limit prices {fmt(rec['limit_up'])} up, {fmt(rec['limit_down'])} down ({rec['limit_pct']:.0f}%)"
        print(extra)
    print(f"Requests: {fetcher.count}")
    return OK


# --------------------------------------------------------------------------- the bars command

BARS_SHOWN = 30  # longer ranges go to a file, with only their summary printed


def cmd_bars(args, shared: Shared, fetcher: Fetcher) -> int:
    code = check_code(args.code)
    start = parse_day(args.start, "--from")
    end = parse_day(args.end, "--to") if args.end else L.now_shanghai().date()
    if start > end:
        raise Problem("--from must be on or before --to.")
    adjusted = args.adjusted and not is_index_code(code)
    # one session before --from as well, so the first day's change and the change over the range are known
    bars = fetch_bars(fetcher, shared.scratch, code, start - timedelta(days=15), end, adjusted)
    complete = drop_unfinished(bars)
    unfinished = len(complete) < len(bars)
    before = [b for b in complete if b["date"] < start.isoformat()]
    chosen = [b for b in complete if b["date"] >= start.isoformat()]
    kind = "adjusted (前复权) to the latest prices" if adjusted else "actual traded prices"
    print(f"BARS {code} — {SOURCE} daily bars, {kind}, {start} to {end}")
    if not chosen:
        if bars and bars[0]["date"] > start.isoformat():
            print(f"  No bars in this range. Tencent's bars start at {bars[0]['date']} for this request; older dates "
                  "are not available from this source.")
        else:
            print("  No bars in this range: no sessions, or the code has no data. Check the code and dates.")
    else:
        if complete and chosen[0]["date"] > start.isoformat() and not before:
            print(f"  Note: the bars start at {chosen[0]['date']}; earlier dates are not available from this source.")
        rows = ["  date        open      high      low       close     change   turnover(亿)  换手率"]
        for b in chosen:
            rows.append(f"  {b['date']}  {fmt(b['open']):>8}  {fmt(b['high']):>8}  {fmt(b['low']):>8}  {fmt(b['close']):>8}  "
                        f"{pct(b['change_pct']):>7}  {fmt(b['turnover_yi']):>11}  "
                        f"{'n/a' if b['turnover_rate'] is None or is_index_code(code) else fmt(b['turnover_rate']) + '%'}")
        if len(chosen) <= BARS_SHOWN:
            print("\n".join(rows))
        else:
            shared.scratch.mkdir(parents=True, exist_ok=True)
            table = shared.scratch / f"bars_{code}_{start}_{end}.txt"
            table.write_text("\n".join(r.strip() for r in rows) + "\n", encoding="utf-8")
            print(f"  {len(chosen)} sessions, more than {BARS_SHOWN}, so the table is in {table}. Read it only for the dates you need.")
        hi = max(chosen, key=lambda b: b["high"])
        lo = min(chosen, key=lambda b: b["low"])
        print(f"  over {span([b['date'] for b in chosen])}: high {fmt(hi['high'])} on {hi['date']}, "
              f"low {fmt(lo['low'])} on {lo['date']}, average turnover {fmt(mean(b['turnover_yi'] for b in chosen))}亿")
        if before:
            base = before[-1]
            change = (chosen[-1]["close"] / base["close"] - 1) * 100
            print(f"  change over the range: {pct(change)}, from the close of {fmt(base['close'])} on {base['date']} "
                  f"to {fmt(chosen[-1]['close'])} on {chosen[-1]['date']}")
            if not adjusted and not is_index_code(code):
                print("  (actual prices: if a dividend or share issue fell in the range, this change is wrong; "
                      "run again with --adjusted for the true change)")
    if unfinished:
        print("  Today's session has not closed, so today is left out. For today's figures so far, use quote.")
    print(f"Requests: {fetcher.count}")
    return OK


# --------------------------------------------------------------------------- the board command

MEMBER_STOCKS_CHECKED = 5  # each tracked stock looked up costs one request


def stock_boards(fetcher: Fetcher, scratch: Path, code: str) -> dict[str, dict]:
    """The Eastmoney boards one stock belongs to, by board code, in one request."""
    digits, exchange = CODE_RE.match(code).groups()
    text = fetcher.get(EM_SLIST_URL, source="eastmoney", params={
        "fltt": "2", "spt": "3", "secid": f"{'1' if exchange == 'SH' else '0'}.{digits}", "pi": "0", "pz": "100",
        "po": "1", "fid": "f3", "ut": EM_SLIST_UT, "fields": EM_QUOTE_FIELDS})
    rows = em_rows(em_json(text, scratch, "stock boards"), scratch, "stock boards")
    boards = [em_quote(r, scratch, "stock boards") for r in rows if BOARD_RE.match(str(r.get("f12", "")))]
    return {b["code"]: b for b in boards}


def board_line(b: dict) -> str:
    small = f" — FEWER THAN {MIN_BOARD_STOCKS}: too small to stand for a sector" if b["stocks"] < MIN_BOARD_STOCKS else ""
    return f"  {b['name']} ({b['code']}): {b['stocks']} stocks, {pct(b['change_pct'])} on {b['day']}{small}"


def cmd_board(args, shared: Shared, fetcher: Fetcher) -> int:
    if args.stock:
        code = check_code(args.stock)
        boards = stock_boards(fetcher, shared.scratch, code)
        print(f"BOARDS that {code} belongs to — source {EM_SOURCE}, widest first")
        if not boards:
            print("  none: check the code")
        for b in sorted(boards.values(), key=lambda b: -b["stocks"]):
            print(board_line(b))
        print("  The list mixes industries, themes, regions and index memberships. Judge by the name which is which.")
        print(f"Requests: {fetcher.count}")
        return OK

    wanted = args.find.strip()
    if not wanted:
        raise Problem("--find needs a name, such as 半导体.")
    sector = args.sector or wanted
    text = fetcher.get(EM_SEARCH_URL, source="eastmoney",
                       params={"input": wanted, "type": "14", "token": EM_SEARCH_TOKEN, "count": "30"})
    table = em_json(text, shared.scratch, "search").get("QuotationCodeTable")
    if not isinstance(table, dict):
        path = save_raw(shared.scratch, "eastmoney_search", text)
        raise FormatChanged(f"Eastmoney's search reply has no results table, so its format may have changed. "
                            f"The reply was saved to {path} for the user.")
    codes = [str(r.get("Code")) for r in (table.get("Data") or []) if isinstance(r, dict) and BOARD_RE.match(str(r.get("Code")))]
    print(f"BOARDS matching {wanted} — source {EM_SOURCE}")
    if not codes:
        print("  none. Try a shorter or different name, or list one of the sector's stocks' boards with: board --stock <code>")
        print(f"Requests: {fetcher.count}")
        return OK
    boards = em_quotes(fetcher, shared.scratch, [f"90.{c}" for c in dict.fromkeys(codes)], "boards")
    members = [s for s in shared.tracked_stocks() if s["sector"] == sector and CODE_RE.match(s["code"])]
    checked = []
    failure = None
    for s in members[:MEMBER_STOCKS_CHECKED]:
        try:
            checked.append((s, set(stock_boards(fetcher, shared.scratch, s["code"]))))
        except SourceProblem as e:
            failure = e.message
            break
    for b in boards.values():
        print(board_line(b))
        if checked:
            inside = [f"{s['name']}" for s, belongs in checked if b["code"] in belongs]
            outside = [f"{s['name']}" for s, belongs in checked if b["code"] not in belongs]
            print(f"    tracked stocks in it: {', '.join(inside) or 'NONE'}" + (f"; not in it: {', '.join(outside)}" if outside else ""))
    if not members:
        print(f"  Membership not checked: no active or passive stock in tracked stocks has the sector {sector}.")
    elif len(members) > MEMBER_STOCKS_CHECKED:
        print(f"  Membership checked for the first {MEMBER_STOCKS_CHECKED} of {len(members)} tracked stocks.")
    print("  To choose one, follow sectors readme, Price board. Write it in the sector's entry as: - Price board: <name> (<code>)")
    print(f"Requests: {fetcher.count}")
    if failure:
        print(f"ERROR: the membership check stopped: {failure}")
        return SOURCE_ERROR
    return OK


# --------------------------------------------------------------------------- the overnight command

# Tencent's symbols, with the market whose clock the quote's time is on
OVERNIGHT_INDICES = (
    ("US MARKETS (New York time)", "US", (("usDJI", "道琼斯"), ("usINX", "标普500"), ("usIXIC", "纳斯达克"))),
    ("CHINESE COMPANIES LISTED IN THE US (New York time)", "US", (
        ("usHXC", "纳斯达克中国金龙指数"), ("usKWEB", "KWEB, China internet ETF"), ("usFXI", "FXI, China large-cap ETF"))),
    ("HONG KONG (its latest session)", "HK", (
        ("hkHSI", "恒生指数"), ("hkHSTECH", "恒生科技指数"))),
)
# Sina's symbols. "hf" is the layout of its futures replies, "fx" of its currency replies.
OVERNIGHT_SINA = (
    ("hf_CHA50CFD", "hf", "富时中国A50期货", 2), ("fx_susdcnh", "fx", "离岸人民币 USD/CNH (up = a weaker yuan)", 4),
    ("DINIW", "fx", "美元指数", 2), ("hf_OIL", "hf", "布伦特原油", 2), ("hf_CL", "hf", "纽约原油 WTI", 2),
    ("hf_GC", "hf", "纽约黄金", 2),
)


def foreign_quote(symbol: str, fields: list[str]) -> dict:
    """A US or Hong Kong quote from Tencent, checked."""
    if len(fields) < 33:
        raise FormatChanged(f"the quote for {symbol} has {len(fields)} fields, fewer than the 33 expected")
    price, prev, change = number(fields[Q_PRICE]), number(fields[Q_PREV]), number(fields[Q_CHANGE_PCT])
    stamp = re.fullmatch(r"(\d{4})[-/](\d{2})[-/](\d{2}) (\d{2}):(\d{2}):\d{2}", fields[Q_TIME] or "")
    if not price or not prev or change is None or not stamp:
        raise FormatChanged(f"the quote for {symbol} has no usable price, previous close, change or time")
    if abs(change - (price / prev - 1) * 100) > 0.06:
        raise FormatChanged(f"the quote for {symbol}: change {change}% does not match price {price} against previous close {prev}")
    y, m, d, hh, mm = (int(x) for x in stamp.groups())
    return {"price": price, "change_pct": change, "time": datetime(y, m, d, hh, mm)}


def sina_quote(symbol: str, layout: str, payload: str) -> dict:
    """A futures or currency quote from Sina, checked. Its times are Beijing time."""
    f = payload.split(",")
    places = {"hf": (0, 7, 4, 5, 6), "fx": (8, 3, 6, 7, 0)}[layout]  # price, previous, high, low, time
    days = [x for x in f if re.fullmatch(r"\d{4}-\d{2}-\d{2}", x)]
    if len(f) <= max(places) or not days:
        raise FormatChanged(f"the quote for {symbol} is shorter than expected, or has no date")
    price, prev, high, low = (number(f[i]) for i in places[:4])
    if not all((price, prev, high, low)) or not low * 0.9999 <= price <= high * 1.0001 or abs(price / prev - 1) > 0.25:
        raise FormatChanged(f"the quote for {symbol}: price {price}, previous {prev}, high {high} and low {low} do not fit together")
    if not re.fullmatch(r"\d{2}:\d{2}:\d{2}", f[places[4]]):
        raise FormatChanged(f"the quote for {symbol} has no time")
    when = datetime.strptime(f"{days[-1]} {f[places[4]]}", "%Y-%m-%d %H:%M:%S")
    return {"price": price, "change_pct": (price / prev - 1) * 100, "time": when}


def cmd_overnight(args, shared: Shared, fetcher: Fetcher) -> int:
    now = L.now_shanghai().replace(tzinfo=None)
    expected = now.date() - timedelta(days=1)
    while expected.weekday() >= 5:
        expected -= timedelta(days=1)
    failures: list[str] = []
    missing: list[str] = []

    def old(day: date) -> str:
        return f" — OLD: not from {expected} or later, perhaps a holiday there" if day < expected else ""

    print(f"OVERNIGHT — sources {SOURCE} and 新浪财经, fetched {now:%Y-%m-%d %H:%M} Beijing time")
    quoted: dict[str, list[str]] = {}
    symbols = [s for _, _, items in OVERNIGHT_INDICES for s, _ in items]
    text = ""
    try:
        text = fetcher.get(QUOTE_URL + ",".join(symbols), encoding="gbk")
        quoted = parse_quotes(text)
    except SourceProblem as e:
        failures.append(e.message)
    bad = []
    for title, market, items in OVERNIGHT_INDICES:
        print()
        print(title)
        # New York is 12 or 13 hours behind. 13 is safe: it never calls a session finished too early.
        there = now - timedelta(hours=13) if market == "US" else now
        for symbol, name in items:
            if symbol not in quoted:
                missing.append(name)
                print(f"  {name}: not available")
                continue
            try:
                q = foreign_quote(symbol, quoted[symbol])
            except FormatChanged as e:
                bad.append(e.message)
                missing.append(name)
                print(f"  {name}: not available")
                continue
            t = q["time"]
            final = t.date() < there.date() or t.time() >= clock(16, 0) or there.time() >= clock(16, 30)
            status = f"close of {t:%Y-%m-%d}" if final else f"STILL TRADING, as of {t:%H:%M} on {t:%Y-%m-%d}"
            print(f"  {name}: {fmt(q['price'])}, {pct(q['change_pct'])} — {status}{old(t.date())}")
    if bad:
        path = save_raw(shared.scratch, "overnight_tencent", text)
        failures.append(f"Tencent's format may have changed: {bad[0]}. The reply was saved to {path} for the user.")

    print()
    print("FUTURES, CURRENCIES AND COMMODITIES (Beijing time; change against the previous settlement or close)")
    payloads: dict[str, str] = {}
    try:
        text = fetcher.get(SINA_URL + ",".join(s for s, _, _, _ in OVERNIGHT_SINA), encoding="gbk", source="sina")
        payloads = dict(re.findall(r'hq_str_(\w+)="(.*?)"', text))
    except SourceProblem as e:
        failures.append(e.message)
    bad = []
    for symbol, layout, name, digits in OVERNIGHT_SINA:
        if not payloads.get(symbol):
            missing.append(name)
            print(f"  {name}: not available")
            continue
        try:
            q = sina_quote(symbol, layout, payloads[symbol])
        except FormatChanged as e:
            bad.append(e.message)
            missing.append(name)
            print(f"  {name}: not available")
            continue
        print(f"  {name}: {fmt(q['price'], digits)}, {pct(q['change_pct'])} — as of {q['time']:%H:%M} on {q['time']:%Y-%m-%d}"
              f"{old(q['time'].date())}")
    if bad:
        path = save_raw(shared.scratch, "overnight_sina", text)
        failures.append(f"Sina's format may have changed: {bad[0]}. The reply was saved to {path} for the user.")

    print()
    print("Not covered: the US 10-year yield. Take it from the news, with its source and date.")
    if missing:
        print(f"MISSING: {'; '.join(missing)}")
    print(f"Requests: {fetcher.count}")
    if failures:
        for failure in failures:
            print(f"ERROR: {failure}")
        print(FOOTER[SOURCE_ERROR])
        return SOURCE_ERROR
    return OK


# --------------------------------------------------------------------------- command line


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Problem(f"{message}. Run with --help to see the commands and their options.")


EXAMPLES = """examples:
  python -X utf8 market.py quote --codes 600519.SH,300750.SZ,000001.SH
  python -X utf8 market.py bars --code 600519.SH --from 2026-12-01 --to 2026-12-09
  python -X utf8 market.py close --date 2026-12-10
  python -X utf8 market.py history --code 600519.SH
  python -X utf8 market.py index-history
  python -X utf8 market.py index-history --code 399006.SZ
  python -X utf8 market.py board --find 半导体
  python -X utf8 market.py board --stock 688981.SH
  python -X utf8 market.py overnight
"""


def build_parser() -> Parser:
    parser = Parser(
        prog="market.py",
        description="Fetch market figures, check them, and work out comparisons and rule checks.",
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--root", help="the OpenClaw folder (default: found from where this script is)")
    sub = parser.add_subparsers(dest="command", required=True, parser_class=Parser, metavar="command")

    p = sub.add_parser("quote", help="the latest figures for any stocks or indices, at any time")
    p.add_argument("--codes", required=True, help="codes separated by commas, e.g. 600519.SH,000001.SH")
    p.set_defaults(func=cmd_quote)

    p = sub.add_parser("bars", help="daily bars for one stock or index over a date range")
    p.add_argument("--code", required=True, help="the code, e.g. 600519.SH")
    p.add_argument("--from", dest="start", required=True, help="the first day, e.g. 2026-12-01")
    p.add_argument("--to", dest="end", help="the last day (default: today)")
    p.add_argument("--adjusted", action="store_true", help="prices adjusted (前复权) for dividends and share issues")
    p.set_defaults(func=cmd_bars)

    p = sub.add_parser("close", help="the post-close run only: closing figures for one session, and a draft market closes entry")
    p.add_argument("--date", required=True, help="the session, e.g. 2026-12-10 (the gate gives it)")
    p.set_defaults(func=cmd_close)

    p = sub.add_parser("history", help="about a year of daily bars for one stock, summarised")
    p.add_argument("--code", required=True, help="the stock's code, e.g. 600519.SH")
    p.add_argument("--name", help="the stock's name, if it is not in tracked stocks yet (used for the ST check)")
    p.add_argument("--date", help="the last day to include (default: today)")
    p.set_defaults(func=cmd_history)

    p = sub.add_parser("index-history", help="about a year of daily bars for the tracked indices, summarised")
    p.add_argument("--code", help="one index only, e.g. 399006.SZ (default: those in market state)")
    p.add_argument("--date", help="the last day to include (default: today)")
    p.set_defaults(func=cmd_index_history)

    p = sub.add_parser("board", help="find Eastmoney sector boards, to choose a sector's price board")
    which = p.add_mutually_exclusive_group(required=True)
    which.add_argument("--find", help="part of a board's name, e.g. 半导体")
    which.add_argument("--stock", help="list the boards this stock belongs to, e.g. 600519.SH")
    p.add_argument("--sector", help="with --find: the sector's name in sectors, if it differs from --find")
    p.set_defaults(func=cmd_board)

    p = sub.add_parser("overnight", help="US and Hong Kong markets, A50 futures, currencies, oil and gold")
    p.set_defaults(func=cmd_overnight)
    return parser


def main(argv=None, fetcher: Fetcher | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    fetcher = fetcher or Fetcher()
    try:
        args = build_parser().parse_args(argv)
        root = Path(os.path.expanduser(args.root)).resolve() if args.root else L.default_root()
        shared = Shared(root)
        if fetcher.log is None:
            fetcher.log = RequestLog(shared.cache / "request_log.json", sleep=fetcher.sleep)
        return args.func(args, shared, fetcher)
    except Problem as problem:
        print(f"ERROR: {problem.message}")
        if fetcher.count:
            print(f"Requests: {fetcher.count} (limit {fetcher.cap})")
        print(FOOTER[problem.code])
        return problem.code
    except Exception:
        print("ERROR: market.py failed unexpectedly. Do not retry. Put this in the operations message.")
        print("Technical detail, for the user:")
        traceback.print_exc(file=sys.stdout)
        return SOURCE_ERROR


if __name__ == "__main__":
    sys.exit(main())
