"""Offline tests for market.py: a temporary OpenClaw folder, and Tencent, Eastmoney and Sina replaced by
made-up replies. Usage: python -X utf8 test_market.py"""
import io
import json
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from datetime import date, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "workspace-researcher" / "skills" / "market"))
sys.dont_write_bytecode = True
import market as M  # noqa: E402
import logs as L  # noqa: E402

PASSED, FAILED = [], []


def check(name, condition, detail=""):
    (PASSED if condition else FAILED).append(name)
    if not condition:
        print(f"FAIL: {name} {detail}")


# --------------------------------------------------------------------------- a fake root

CLOSED = set(json.loads((REPO / "shared_files" / "market_calendar.json").read_text(encoding="utf-8"))["closed_weekdays"]["2026"])


def sessions_before(day: date, n: int):
    out, d = [], day
    while len(out) < n:
        d -= timedelta(days=1)
        if d.weekday() < 5 and d.isoformat() not in CLOSED:
            out.append(d.isoformat())
    return list(reversed(out))


STOCKS = {
    "消费": {"白酒": [{"name": "贵州茅台", "code": "600519.SH", "notes": [], "tracking": "active"}]},
    "科技": {"半导体": [
        {"name": "中芯国际", "code": "688981.SH", "notes": [], "tracking": "passive"},
        {"name": "旧股", "code": "000002.SZ", "notes": [], "tracking": "off"},
    ]},
}


SECTORS = """# Board

## 半导体

### Current sector state
- Status: active
- Price board: 半导体 (BK1036)

## 白酒

### Current sector state
- Status: active

## 黄金

### Current sector state
- Status: inactive
- Price board: 贵金属 (BK0732)
"""


def make_root(stocks=STOCKS, closes=None, sectors=SECTORS):
    root = Path(tempfile.mkdtemp(prefix="mkt_"))
    sf = root / "shared_files"
    for rel in ("paths.json", "market_calendar.json", "market_state/tracked_indices.json",
                "stock_profiles/notable_days.json", "logs/logs_readme.md"):
        (sf / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / "shared_files" / rel, sf / rel)
    (sf / "tracked_stocks").mkdir(parents=True, exist_ok=True)
    (sf / "tracked_stocks" / "tracked_stocks.json").write_text(json.dumps(stocks, ensure_ascii=False), encoding="utf-8")
    (sf / "sectors").mkdir(parents=True, exist_ok=True)
    (sf / "sectors" / "sectors.md").write_text(sectors, encoding="utf-8")
    lines = "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in (closes or []))
    (sf / "logs" / "market_closes.jsonl").write_text(lines, encoding="utf-8")
    return root


# --------------------------------------------------------------------------- fake Tencent

NAMES = {"sh000001": "上证指数", "sz399001": "深证成指", "sz399006": "创业板指", "sh000688": "科创50",
         "sz399106": "深证综指", "sh600519": "贵州茅台", "sh688981": "中芯国际",
         "sh000016": "上证50", "sh000852": "中证1000"}
TODAY_PRICES = {  # price, prev close, open, high, low, amount in 万元, 换手率
    "sh000001": (3401.48, 3387.26, 3385.12, 3408.90, 3379.55, 52000000, None),
    "sz399001": (10500.00, 10450.00, 10440.00, 10520.00, 10430.00, 40000000, None),
    "sz399006": (2150.00, 2120.00, 2118.00, 2155.00, 2110.00, 20000000, None),
    "sh000688": (1000.00, 990.00, 991.00, 1004.00, 989.00, 3000000, None),
    "sz399106": (2000.00, 1990.00, 1991.00, 2004.00, 1989.00, 60000000, None),
    "sh000016": (2800.00, 2800.00, 2801.00, 2810.00, 2790.00, 9000000, None),
    "sh000852": (6120.00, 6000.00, 6010.00, 6130.00, 6000.00, 25000000, None),
    "sh600519": (1500.00, 1400.00, 1410.00, 1520.00, 1405.00, 600000, 0.56),
    "sh688981": (90.00, 88.00, 88.50, 91.00, 87.50, 300000, 1.20),
}


def quote_fields(sym, day, time="150003", override=None, suspended=False):
    price, prev, open_, high, low, amount, rate = TODAY_PRICES[sym]
    if override:
        price, prev, open_, high, low, amount, rate = override
    f = [""] * 60
    f[0] = "1"
    f[M.Q_NAME], f[M.Q_CODE] = NAMES[sym], sym[2:]
    f[M.Q_PRICE], f[M.Q_PREV], f[M.Q_OPEN] = str(price), str(prev), str(open_)
    f[M.Q_VOLUME] = "0" if suspended else "123456"
    f[M.Q_TIME] = day.strftime("%Y%m%d") + time
    f[M.Q_CHANGE_PCT] = f"{(price / prev - 1) * 100:.2f}"
    f[M.Q_HIGH], f[M.Q_LOW], f[M.Q_AMOUNT_WAN] = str(high), str(low), str(amount)
    if rate is not None:
        limit = 0.2 if sym.startswith(("sh688", "sz300")) else 0.1
        f[M.Q_TURNOVER_RATE] = str(rate)
        f[M.Q_LIMIT_UP], f[M.Q_LIMIT_DOWN] = f"{prev * (1 + limit):.2f}", f"{prev * (1 - limit):.2f}"
    if suspended:
        f[M.Q_OPEN] = "0.00"
    return f


def quote_reply(syms, day, **kw):
    return "".join(f'v_{s}="{"~".join(quote_fields(s, day, **kw.get(s, {})))}";\n' for s in syms)


def bar_rows(day: date, n: int, base: float, step=0.0, amount=500000.0, rate=0.25, big_day=None):
    rows, price = [], base
    for i, d in enumerate(sessions_before(day, n)):
        prev = price
        price = base + step * i
        if big_day == i:
            price = prev * 1.08
        rows.append([d, f"{prev:.2f}", f"{price:.2f}", f"{max(prev, price) * 1.01:.2f}", f"{min(prev, price) * 0.99:.2f}",
                     "1000.000", {}, f"{rate}", f"{amount * (3 if big_day == i else 1):.2f}"])
    return rows


class Reply:
    def __init__(self, text, status=200):
        self.text, self.status_code, self.encoding = text, status, None


def at(day, hh, mm=0):
    return int(datetime(day.year, day.month, day.day, hh, mm, tzinfo=L.SHANGHAI).timestamp())


BOARDS = {"BK1036": ("半导体", -2.99, 14, 173, 2), "BK1325": ("半导体材料", -3.15, 3, 28, 1), "BK1575": ("小板块", 1.0, 3, 1, 0)}
STOCK_BOARDS = {"1.688981": ["BK1036"], "1.600519": ["BK1575"]}
SINA = {
    "hf_CHA50CFD": "12605.890,,12606.000,12608.000,12715.000,12605.000,05:14:19,12667.000,12662.000,1000232,43,47,2026-12-10,富时中国A50期货,62775",
    "fx_susdcnh": "07:20:08,6.681400,6.681500,6.673400,122,6.674300,6.681900,6.669700,6.681400,离岸人民币（香港）,0.12,0.008,0.0018,,6.9957,6.6427,,2026-12-10",
    "DINIW": "07:20:42,105.5915,105.5915,105.6770,1677,105.6844,105.7132,105.5455,105.5915,美元指数,2026-12-10",
    "hf_OIL": "90.176,,90.080,90.100,90.870,88.950,07:20:18,89.700,89.890,0,10,5,2026-12-10,布伦特原油,212159",
    "hf_CL": "82.065,,82.160,82.170,83.110,81.210,07:20:20,82.010,82.360,0,8,3,2026-12-10,纽约原油,0",
    "hf_GC": "3741.020,,3741.300,3741.600,3867.100,3736.700,07:20:20,3801.800,3857.700,0,1,2,2026-12-10,纽约黄金,0",
}


def foreign(sym, price, prev, stamp):
    f = [""] * 40
    f[1], f[3], f[4], f[30], f[32] = sym, str(price), str(prev), stamp, f"{(price / prev - 1) * 100:.2f}"
    return f'v_{sym}="{"~".join(f)}";\n'


def pool(n, industry="半导体", streak=1):
    return [{"c": f"{600000 + i}", "n": f"股{i}", "hybk": industry, "lbc": streak} for i in range(n)]


class FakeTencent:
    """Answers quote and bars requests from tables the test sets up, and records every request."""

    def __init__(self, day, quotes=None, bars=None, status=None, quote_kw=None, em=None, sina=None, em_day=None):
        self.day, self.calls = day, []
        self.quotes = quotes
        self.bars = bars or {}
        self.status = status or {}
        self.quote_kw = quote_kw or {}
        self.em = em or {}          # overrides, by kind: breadth, boards, search, slist, limit_up, failed, limit_down
        self.sina = SINA if sina is None else sina
        self.em_day = em_day or day

    def tencent(self):
        return [c for c in self.calls if "eastmoney" not in c[0] and "sinajs" not in c[0]]

    def eastmoney(self):
        return [c for c in self.calls if "eastmoney" in c[0]]

    def answer_em(self, url, params):
        if url == M.EM_ULIST_URL:
            kind = "boards" if params["secids"].startswith("90.") else "breadth"
        elif url == M.EM_SLIST_URL:
            kind = "slist"
        elif url == M.EM_SEARCH_URL:
            kind = "search"
        else:
            kind = next(k for k, v in M.POOLS.items() if url.endswith(v[0]))
        if kind in self.em:
            given = self.em[kind]
            given = given.pop(0) if isinstance(given, list) else given
            if isinstance(given, int):
                return Reply("", given)
            if given is not None:
                return Reply(given)
        stamp = at(self.em_day, 15, 40)

        def row(c):
            n, chg, u, d, e = BOARDS[c]
            return {"f2": 1000.0, "f3": chg, "f12": c, "f14": n, "f104": u, "f105": d, "f106": e, "f124": stamp}
        if kind == "breadth":
            rows = [{"f2": 3401.48, "f3": 0.42, "f12": "000001", "f14": "上证指数", "f104": 1500, "f105": 700, "f106": 50, "f124": stamp},
                    {"f2": 2000.0, "f3": 0.5, "f12": "399106", "f14": "深证综指", "f104": 2000, "f105": 800, "f106": 60, "f124": stamp}]
            return Reply(json.dumps({"data": {"total": 2, "diff": rows}}))
        if kind == "boards":
            return Reply(json.dumps({"data": {"diff": [row(s[3:]) for s in params["secids"].split(",") if s[3:] in BOARDS]}}))
        if kind == "slist":
            return Reply(json.dumps({"data": {"diff": {str(i): row(c) for i, c in enumerate(STOCK_BOARDS[params["secid"]])}}}))
        if kind == "search":
            return Reply(json.dumps({"QuotationCodeTable": {"Data": [{"Code": c, "Name": "x"} for c in ("BK1036", "512480", "BK1325", "BK1575")]}}))
        stocks = {"limit_up": pool(6) + pool(3, "白酒", 4) + pool(1, "钢铁"), "failed": pool(5), "limit_down": pool(2)}[kind]
        return Reply(json.dumps({"data": {"tc": len(stocks), "qdate": 20261211, "pool": stocks}}))

    def __call__(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, params))
        if "eastmoney" in url:
            return self.answer_em(url, params)
        if "sinajs" in url:
            if isinstance(self.sina, int):
                return Reply("", self.sina)
            return Reply("".join(f'var hq_str_{s}="{self.sina.get(s, "")}";\n' for s in url.split("list=")[1].split(",")))
        kind = "quote" if url.startswith(M.QUOTE_URL) else "bars"
        if kind in self.status:
            return Reply("", self.status[kind])
        if kind == "quote":
            syms = url[len(M.QUOTE_URL):].split(",")
            if self.quotes is not None:
                return Reply(self.quotes)
            return Reply(quote_reply([s for s in syms if s in TODAY_PRICES], self.day, **self.quote_kw))
        sym, _, start, end, _, adjust = params["param"].split(",")
        rows = self.bars.get(sym)
        if rows is None:
            # flat at today's previous close, so it agrees with the quote; stocks trade a twelfth of today
            _, prev, _, _, _, amount, _ = TODAY_PRICES[sym]
            is_index = sym[2:5] in ("000", "399")
            rows = bar_rows(date.fromisoformat(end) + timedelta(days=1), 60, prev, 0.0,
                            amount=amount if is_index else amount / 12)
        key = "qfqday" if adjust == "qfq" else "day"
        return Reply("kline=" + json.dumps({"code": 0, "msg": "", "data": {sym: {key: rows}}}, ensure_ascii=False))


def run(root, argv, fake, now):
    os.environ["OPENCLAW_TEST_NOW"] = now
    out = io.StringIO()
    fetcher = M.Fetcher(pause=(0, 0), http=fake, sleep=lambda s: None)
    with redirect_stdout(out):
        code = M.main(["--root", str(root)] + argv, fetcher=fetcher)
    return code, out.getvalue(), fetcher


DAY = date(2026, 12, 10)
AFTER = "2026-12-10T15:05:00+08:00"

# --------------------------------------------------------------------------- unit checks

reading, why = M.swings_reading([0.1] * 9 + [0.2], 2, 1)
check("swings calm", reading == "calm", why)
reading, _ = M.swings_reading([0.1] * 8 + [2.5, -2.1], 2, 1)
check("swings turbulent", reading == "turbulent")
reading, _ = M.swings_reading([0.1] * 8 + [1.2, 0.3], 2, 1)
check("swings normal", reading == "normal")
reading, _ = M.swings_reading([0.1, 0.2, 0.3], 2, 1)
check("swings undecided with 3 moves", reading is None)
reading, _ = M.swings_reading([0.1, 2.2, -2.5], 2, 1)
check("swings turbulent with only 3 moves", reading == "turbulent")
reading, _ = M.swings_reading([0.1, 0.2, 1.5, 0.3, 0.2, 0.1], 2, 1)
check("swings normal with 6 moves", reading == "normal")

pts = [("d1", 100, 100), ("d2", 120, 120), ("d3", 100, 100), ("d4", 130, 130)]
pivots, latest = M.turning_points(pts, 10)
check("zigzag pivots", [p[0] for p in pivots] == ["low", "high", "low"], str(pivots))
check("zigzag latest", latest == ("high", "d4", 130), str(latest))
check("symbols", M.tencent_symbol("600519.SH") == "sh600519" and M.tencent_symbol("920099.BJ") == "bj920099")
check("limit by board", M.limit_pct_for("300750.SZ", "宁德时代")[0] == 20 and M.limit_pct_for("600001.SH", "*ST某某")[0] == 5)
check("weekly closes", len(M.weekly_closes([{"date": "2026-12-07", "close": 1}, {"date": "2026-12-09", "close": 2},
                                            {"date": "2026-12-14", "close": 3}])) == 2)

# --------------------------------------------------------------------------- close: first run, no history

root = make_root()
fake = FakeTencent(DAY)
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
check("close first run exits 0", code == 0, out)
kinds = [c[0].startswith(M.QUOTE_URL) for c in fake.tencent()]
check("one quote request", kinds.count(True) == 1)
# windows: 3 market-state indices + 2 active/passive stocks; 深证成指 has no swings, so no window
check("window fetches", kinds.count(False) == 5, f"{kinds}")
check("no false ex-rights", "EX-RIGHTS" not in out, out)
check("off stock skipped", "000002" not in fake.calls[0][0])
check("深证综指 in the quote", "sz399106" in fake.calls[0][0])
draft = json.loads((root / "tmp" / "market_close_2026-12-10.json").read_text(encoding="utf-8"))
check("draft indices", [i["code"] for i in draft["indices"]] == ["000001.SH", "399001.SZ", "399006.SZ", "000688.SH", "000016.SH", "000852.SH"])
check("draft index figures", draft["indices"][0]["close"] == 3401.48 and draft["indices"][0]["change_pct"] == 0.42)
moutai = draft["stocks"][0]
check("draft stock figures", moutai["close"] == 1500 and moutai["turnover_yi"] == 60 and moutai["turnover_rate"] == 0.56, str(moutai))
check("draft market turnover", draft["market"]["turnover_yi"] == 11200)
check("draft swings", set(draft["market_state"]["swings"]) == {"上证指数", "创业板指", "科创50"})
check("cache written", (root / "cache" / "market" / "600519.SH.json").is_file())
check("rule check: move", "at least 70% of the 10% limit" in out, out)
check("rule check: turnover", "turnover 12.0×" in out, out)
check("requests printed", "Requests: 11" in out, out)
check("five Eastmoney requests", len(fake.eastmoney()) == 5, str(fake.eastmoney()))

fields, prefix = L.read_schema(root / "shared_files" / "logs" / "logs_readme.md", "market_closes.jsonl")
problems = L.check_entry(draft, fields, prefix, "logs_readme", "draft")
check("draft matches the market closes schema", problems == [], str(problems))

# second run: the cache now covers it, so only the quote is fetched
fake2 = FakeTencent(DAY)
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake2, AFTER)
check("second run uses the cache", len(fake2.tencent()) == 1, str(len(fake2.calls)))

# --------------------------------------------------------------------------- close: market closes wins, ex-rights

prev_day = sessions_before(DAY, 1)[0]
closes = [{"trading_date": d, "indices": [], "stocks": [
    {"code": "600519.SH", "close": 1400.0, "high": 1410.0, "low": 1390.0, "change_pct": 0.1,
     "turnover_yi": 50.0, "turnover_rate": 0.4}]} for d in sessions_before(DAY, 20)]
root = make_root(closes=closes)
fake = FakeTencent(DAY)
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
bar_syms = [c[1]["param"].split(",")[0] for c in fake.tencent() if c[1]]
check("no stock window fetch when market closes has 20 sessions", "sh600519" not in bar_syms, str(bar_syms))
check("turnover from market closes", "average over 20 sessions" in out and "(50.00亿)" in out, out)

closes[-1]["stocks"][0]["close"] = 1450.0  # our close differs from Tencent's 昨收 of 1400: ex-rights
root = make_root(closes=closes)
fake = FakeTencent(DAY)
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
bar_syms = [c[1]["param"] for c in fake.tencent() if c[1]]
check("ex-rights noticed", "EX-RIGHTS" in out, out)
check("ex-rights refetches adjusted bars", any(p.startswith("sh600519") and p.endswith("qfq") for p in bar_syms), str(bar_syms))

# --------------------------------------------------------------------------- close: problems

root = make_root()
code, out, f = run(root, ["close", "--date", "2026-12-10"], FakeTencent(DAY), "2026-12-10T14:30:00+08:00")
check("before the close exits 1", code == 1 and "has not closed" in out, out)
code, out, f = run(root, ["close", "--date", "2026-12-12"], FakeTencent(DAY), AFTER)
check("future date exits 1", code == 1)
code, out, f = run(root, ["close", "--date", "2026-10-01"], FakeTencent(DAY), AFTER)
check("holiday exits 1", code == 1 and "not a trading session" in out, out)

fake = FakeTencent(DAY, status={"quote": 403})
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
check("blocked quote exits 2", code == 2 and "HTTP 403" in out, out)
check("no Tencent requests after a block", len(fake.tencent()) == 1, str(len(fake.calls)))
check("a Tencent block leaves Eastmoney alone", len(fake.eastmoney()) == 5 and "limit-up 10" in out, out)
check("breadth needs Tencent's close to check against", "no Tencent close" in out, out)
check("gaps listed after a block", "GAP: 600519.SH" in out)

# the block is remembered across runs: the next run makes no request at all
fake = FakeTencent(DAY)
code, out, f = run(root, ["quote", "--codes", "600519.SH"], fake, AFTER)
check("a later run refuses after a block", code == 2 and "No requests are made to Tencent until" in out and not fake.calls, out)

root = make_root()
bad = quote_reply(["sh000001"], DAY).replace("~3401.48~3387.26~", "~3387.26~3401.48~")
fake = FakeTencent(DAY, quotes=bad)
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
check("swapped fields caught as a format change", code == 2 and "format may have changed" in out, out)
check("raw reply saved", any(p.name.startswith("market_raw_quote") for p in (root / "tmp").iterdir()))
fake = FakeTencent(DAY)
code, out, f = run(root, ["quote", "--codes", "600519.SH"], fake, AFTER)
check("a format change is not treated as a block", code == 0, out)

root = make_root()
fake = FakeTencent(DAY, quotes="<html><body>verify</body></html>")
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
check("a web page is treated as a block", code == 2 and "web page" in out, out)

root = make_root()
fake = FakeTencent(DAY, quote_kw={"sh000001": {"time": "145500"}})
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
check("quote before 15:00 exits 1", code == 1 and "not final" in out, out)

fake = FakeTencent(DAY, quote_kw={"sh688981": {"suspended": True}})
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
check("suspended stock is a gap", code == 0 and "suspended" in out, out)

# --------------------------------------------------------------------------- the request log

import time as _time  # noqa: E402

log_dir = Path(tempfile.mkdtemp(prefix="mktlog_"))
slept = []
log = M.RequestLog(log_dir / "request_log.json", now=lambda: 1000.0, sleep=slept.append)
(log_dir / "request_log.json").write_text(json.dumps({"sources": {"tencent": {"recent": [999.0], "last": 999.0}}}))
log.reserve("tencent", (2, 2), 60)
check("pause holds across runs", slept == [1.0], str(slept))
data = json.loads((log_dir / "request_log.json").read_text())["sources"]["tencent"]
check("request recorded", data["recent"] == [999.0, 1000.0] and data["last"] == 1000.0, str(data))

(log_dir / "request_log.json").write_text(json.dumps({"sources": {"tencent": {"recent": [1000.0 - i for i in range(60)], "last": 990.0}}}))
try:
    log.reserve("tencent", (0, 0), 60)
    check("window limit", False)
except M.SourceProblem as e:
    check("window limit", "most allowed" in e.message, e.message)

(log_dir / "request_log.json").write_text(json.dumps({"sources": {"tencent": {"recent": [100.0] * 60, "last": 100.0}}}))
log.reserve("tencent", (0, 0), 60)
check("old requests fall out of the window", len(json.loads((log_dir / "request_log.json").read_text())["sources"]["tencent"]["recent"]) == 1)

lock = log_dir / "request_log.lock"
lock.write_text("")
os.utime(lock, (_time.time() - 600, _time.time() - 600))
log.reserve("tencent", (0, 0), 60)
check("a stale lock is cleared", not lock.exists())

(log_dir / "request_log.json").write_text("not json")
log.reserve("tencent", (0, 0), 60)
check("a broken log starts afresh", "recent" in json.loads((log_dir / "request_log.json").read_text())["sources"]["tencent"])

# --------------------------------------------------------------------------- quote and bars

root = make_root()
fake = FakeTencent(DAY)
code, out, f = run(root, ["quote", "--codes", "600519.SH,000001.SH,688981.SH"], fake, AFTER)
check("quote exits 0", code == 0, out)
check("quote one request", len(fake.calls) == 1)
check("quote closing figures after 15:00", out.count("closing figures for 2026-12-10") == 3, out)
check("quote limit prices for stocks only", out.count("limit prices") == 2, out)
check("quote writes nothing", not (root / "tmp").exists() or not any((root / "tmp").iterdir()))

fake = FakeTencent(DAY, quote_kw={s: {"time": "103000"} for s in TODAY_PRICES})
code, out, f = run(root, ["quote", "--codes", "600519.SH"], fake, "2026-12-10T10:30:00+08:00")
check("quote intraday is labelled", "INTRADAY, as of 10:30" in out and "turnover 60.00亿 so far" in out, out)

fake = FakeTencent(DAY, quotes=quote_reply(["sh600519"], DAY) + 'v_pv_none_match="1";')
code, out, f = run(root, ["quote", "--codes", "600519.SH,600000.SH"], fake, AFTER)
check("quote unknown code", code == 0 and "600000.SH: Tencent has no quote" in out, out)
code, out, f = run(root, ["quote", "--codes", "600519"], FakeTencent(DAY), AFTER)
check("quote bad code exits 1", code == 1)

rows = bar_rows(DAY + timedelta(days=1), 40, 100.0, 1.0)
fake = FakeTencent(DAY, bars={"sh600519": rows})
code, out, f = run(root, ["bars", "--code", "600519.SH", "--from", "2026-12-01", "--to", "2026-12-09"], fake, AFTER)
check("bars exits 0", code == 0, out)
check("bars table rows", out.count("\n  2026-12-0") == 7, out)
first_shown = sessions_before(date(2026, 12, 10), 7)[0]
before_close = [r for r in rows if r[0] < first_shown][-1][2]
check("bars change over the range", f"from the close of {float(before_close):,.2f}" in out, out)
check("bars actual-price warning", "--adjusted" in out)
check("bars unadjusted by default", fake.calls[0][1]["param"].endswith(","))
fake = FakeTencent(DAY, bars={"sh600519": rows})
code, out, f = run(root, ["bars", "--code", "600519.SH", "--from", "2026-12-01", "--adjusted"], fake, AFTER)
check("bars adjusted", fake.calls[0][1]["param"].endswith("qfq") and "前复权" in out, out)
fake = FakeTencent(DAY, bars={"sh600519": rows})
code, out, f = run(root, ["bars", "--code", "600519.SH", "--from", "2026-10-01"], fake, AFTER)
check("bars long range goes to a file", "so the table is in" in out and any(p.name.startswith("bars_600519") for p in (root / "tmp").iterdir()), out)
fake = FakeTencent(DAY, bars={"sh600519": rows})
code, out, f = run(root, ["bars", "--code", "600519.SH", "--from", "2026-12-01"], fake, "2026-12-10T10:30:00+08:00")
check("bars leaves out today's unfinished session", "has not closed" in out and "2026-12-10 " not in out, out)
fake = FakeTencent(DAY, bars={"sh000001": rows})
code, out, f = run(root, ["bars", "--code", "000001.SH", "--from", "2026-12-01", "--adjusted"], fake, AFTER)
check("bars index ignores --adjusted", fake.calls[0][1]["param"].endswith(","), str(fake.calls))
code, out, f = run(root, ["bars", "--code", "600519.SH", "--from", "2026-12-09", "--to", "2026-12-01"], FakeTencent(DAY), AFTER)
check("bars reversed range exits 1", code == 1)

# --------------------------------------------------------------------------- close: an earlier session, from bars

old = date(2026, 12, 3)
rows = bar_rows(old + timedelta(days=1), 30, 100.0, 0.5)
fake = FakeTencent(old, bars={"sh600519": rows})
root = make_root()
code, out, f = run(root, ["close", "--date", "2026-12-03"], fake, AFTER)
check("earlier session uses no quote", not any(c[0].startswith(M.QUOTE_URL) for c in fake.calls))
check("earlier session exits 0", code == 0, out)
draft = json.loads((root / "tmp" / "market_close_2026-12-03.json").read_text(encoding="utf-8"))
check("earlier session figures from bars", draft["stocks"][0]["close"] == float(rows[-1][2]), str(draft["stocks"][0]))

# --------------------------------------------------------------------------- history and index-history

root = make_root()
rows = bar_rows(DAY + timedelta(days=1), 200, 100.0, 0.2, big_day=150)
fake = FakeTencent(DAY, bars={"sh600519": rows})
code, out, f = run(root, ["history", "--code", "600519.SH"], fake, AFTER)
check("history exits 0", code == 0, out)
check("history one request", len(fake.calls) == 1)
check("history finds the big day", rows[150][0] in out and "CANDIDATE NOTABLE DAYS" in out, out)
check("history table written", (root / "tmp" / "history_600519.SH_2026-12-10.csv").is_file())
check("history cache written", json.loads((root / "cache" / "market" / "600519.SH.json").read_text(encoding="utf-8"))["adjusted"] is True)
code, out, f = run(root, ["history", "--code", "600519"], FakeTencent(DAY), AFTER)
check("history bad code exits 1", code == 1)

# a partial bar for today is left out before the close
rows_today = bar_rows(DAY, 50, 100.0, 0.2) + [[DAY.isoformat(), "110", "111", "112", "109", "1", {}, "0.1", "1"]]
fake = FakeTencent(DAY, bars={"sh600519": rows_today})
code, out, f = run(root, ["history", "--code", "600519.SH"], fake, "2026-12-10T10:00:00+08:00")
check("history drops today's unfinished bar", f"on {DAY}" not in out.split("RANGE")[1].split("\n")[1], out)

fake = FakeTencent(DAY)
code, out, f = run(root, ["index-history"], fake, AFTER)
check("index-history exits 0", code == 0, out)
check("index-history three requests", len(fake.calls) == 3)
check("index-history weekly closes", "WEEKLY CLOSES" in out and "swings on" in out, out)

# --------------------------------------------------------------------------- close: Eastmoney's figures

root = make_root()
fake = FakeTencent(DAY)
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
draft = json.loads((root / "tmp" / "market_close_2026-12-10.json").read_text(encoding="utf-8"))
m = draft["market"]
check("breadth is Shanghai plus Shenzhen", (m["advancers"], m["decliners"], m["unchanged"]) == (3500, 1500, 110), str(m))
check("limit figures", (m["limit_up"], m["limit_down"], m["failed_limit_up"], m["highest_streak"]) == (10, 2, 5, 4), str(m))
check("failed rate", "炸板率 33%" in out, out)
check("limit-ups by industry, at least two", m["limit_up_by_industry"] == [{"industry": "半导体", "count": 6}, {"industry": "白酒", "count": 3}], str(m))
check("active sectors only", [s["name"] for s in draft["sectors"]] == ["半导体", "白酒"], str(draft["sectors"]))
s = draft["sectors"][0]
check("sector figures", (s["index_used"], s["change_pct"], s["advancers"], s["decliners"]) == ("东方财富 半导体 (BK1036)", -2.99, 14, 173), str(s))
check("a sector with no board is a gap", any("白酒: no price board" in g for g in draft["gaps"]), str(draft["gaps"]))
check("small caps ahead", "small caps ahead by 2.00 points" in out, out)
check("close with Eastmoney exits 0", code == 0, out)
check("new draft matches the schema", L.check_entry(draft, fields, prefix, "logs_readme", "draft") == [])

root = make_root()
fake = FakeTencent(DAY, em_day=date(2026, 12, 9))
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
draft = json.loads((root / "tmp" / "market_close_2026-12-10.json").read_text(encoding="utf-8"))
check("breadth from another day is dropped", draft["market"]["advancers"] is None and "are from 2026-12-09" in out, out)
check("board from another day is dropped", draft["sectors"][0]["change_pct"] is None, str(draft["sectors"]))

root = make_root()
wrong = json.dumps({"data": {"diff": [{"f2": 3399.0, "f3": 0.4, "f12": "000001", "f14": "a", "f104": 1, "f105": 1, "f106": 1, "f124": at(DAY, 15)},
                                        {"f2": 2000.0, "f3": 0.4, "f12": "399106", "f14": "b", "f104": 1, "f105": 1, "f106": 1, "f124": at(DAY, 15)}]}})
code, out, f = run(root, ["close", "--date", "2026-12-10"], FakeTencent(DAY, em={"breadth": wrong}), AFTER)
check("breadth dropped when the closes differ", "advancers" in out and "Tencent's close is 3,401.48" in out, out)

root = make_root()
code, out, f = run(root, ["close", "--date", "2026-12-10"], FakeTencent(DAY, em={"limit_up": '{"data": {"tc": 0, "pool": null}}'}), AFTER)
draft = json.loads((root / "tmp" / "market_close_2026-12-10.json").read_text(encoding="utf-8"))
check("an empty limit-up list is a gap, not zero", draft["market"]["limit_up"] is None and draft["market"]["limit_down"] is None and "no limit-up list" in out, out)

root = make_root()
fake = FakeTencent(DAY, em={"breadth": ["", None]})
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
check("one empty Eastmoney reply is retried", code == 0 and "advancers 3,500" in out and len(fake.eastmoney()) == 6, out)

root = make_root()
fake = FakeTencent(DAY, em={"breadth": ["", ""]})
code, out, f = run(root, ["close", "--date", "2026-12-10"], fake, AFTER)
draft = json.loads((root / "tmp" / "market_close_2026-12-10.json").read_text(encoding="utf-8"))
check("two empty replies stop Eastmoney only", code == 2 and len(fake.eastmoney()) == 2 and draft["stocks"][0]["close"] == 1500, out)
code, out, f = run(root, ["quote", "--codes", "600519.SH"], FakeTencent(DAY), AFTER)
check("an Eastmoney block leaves Tencent alone", code == 0, out)
fake = FakeTencent(DAY)
code, out, f = run(root, ["board", "--stock", "600519.SH"], fake, AFTER)
check("an Eastmoney block holds across runs", code == 2 and not fake.calls, out)

root = make_root()
code, out, f = run(root, ["close", "--date", "2026-12-10"], FakeTencent(DAY, em={"failed": "not json"}), AFTER)
draft = json.loads((root / "tmp" / "market_close_2026-12-10.json").read_text(encoding="utf-8"))
check("one changed Eastmoney reply costs only its figure", code == 2 and draft["market"]["failed_limit_up"] is None
      and draft["market"]["limit_down"] == 2 and draft["sectors"][0]["change_pct"] == -2.99, out)

root = make_root()
fake = FakeTencent(date(2026, 12, 3))
code, out, f = run(root, ["close", "--date", "2026-12-03"], fake, AFTER)
check("an earlier session gets the limit lists only", len(fake.eastmoney()) == 3 and "only for the latest session" in out and "limit-up 10" in out, out)

root = make_root(sectors=SECTORS.replace("BK1036", "BK1575").replace("半导体 (", "旧名 ("))
code, out, f = run(root, ["close", "--date", "2026-12-10"], FakeTencent(DAY), AFTER)
check("small board flagged", "Fewer than 10 stocks" in out, out)
check("renamed board noted", "now calls BK1575 小板块" in out, out)
root = make_root(sectors=SECTORS.replace("BK1036", "BK9999"))
code, out, f = run(root, ["close", "--date", "2026-12-10"], FakeTencent(DAY), AFTER)
check("a retired board is reported", "BK9999" in out and any(x in out for x in ("no board BK9999",)), out)

# --------------------------------------------------------------------------- board

root = make_root()
fake = FakeTencent(DAY)
code, out, f = run(root, ["board", "--find", "半导体"], fake, AFTER)
check("board find exits 0", code == 0, out)
check("board find lists boards only", "BK1036" in out and "BK1325" in out and "512480" not in out, out)
check("board membership", "tracked stocks in it: 中芯国际" in out and "tracked stocks in it: NONE; not in it: 中芯国际" in out, out)
check("board size flagged", "小板块 (BK1575): 4 stocks" in out and "FEWER THAN 10" in out, out)
check("board find three requests", len(fake.calls) == 3, str(len(fake.calls)))
code, out, f = run(root, ["board", "--find", "机器人"], FakeTencent(DAY, em={"search": '{"QuotationCodeTable": {"Data": []}}'}), AFTER)
check("board find nothing", code == 0 and "none. Try" in out, out)
code, out, f = run(root, ["board", "--stock", "688981.SH"], FakeTencent(DAY), AFTER)
check("board stock", code == 0 and "半导体 (BK1036): 189 stocks" in out, out)
code, out, f = run(root, ["board"], FakeTencent(DAY), AFTER)
check("board needs an option", code == 1, out)

# --------------------------------------------------------------------------- overnight

def world(us="2026-12-09 16:30:00", hk="2026/12/09 16:08:58", skip=()):
    items = {"usDJI": us, "usINX": us, "usIXIC": us, "usHXC": us, "usKWEB": us, "usFXI": us, "hkHSI": hk, "hkHSTECH": hk}
    return "".join(foreign(s, 98.0, 100.0, t) for s, t in items.items() if s not in skip)

MORNING = "2026-12-10T07:30:00+08:00"
root = make_root()
fake = FakeTencent(DAY, quotes=world())
code, out, f = run(root, ["overnight"], fake, MORNING)
check("overnight exits 0", code == 0, out)
check("overnight two requests", len(fake.calls) == 2)
check("overnight closes", out.count("close of 2026-12-09") == 8 and "STILL TRADING" not in out and "OLD" not in out, out)
check("overnight A50", "富时中国A50期货: 12,605.89, -0.48% — as of 05:14 on 2026-12-10" in out, out)
check("overnight yuan", "6.6814, +0.12%" in out, out)
code, out, f = run(root, ["overnight"], FakeTencent(DAY, quotes=world(us="2026-12-09 10:30:00")), "2026-12-09T23:30:00+08:00")
check("overnight during US trading", "STILL TRADING, as of 10:30" in out, out)
code, out, f = run(root, ["overnight"], FakeTencent(DAY, quotes=world(us="2026-12-09 13:00:00")), MORNING)
check("overnight early US close", out.count("close of 2026-12-09") == 8, out)
code, out, f = run(root, ["overnight"], FakeTencent(DAY, quotes=world(us="2026-12-08 16:30:00")), MORNING)
check("overnight holiday flagged", "OLD: not from 2026-12-09" in out, out)
code, out, f = run(root, ["overnight"], FakeTencent(DAY, quotes=world(skip=("usHXC",))), MORNING)
check("overnight missing index", code == 0 and "MISSING: 纳斯达克中国金龙指数" in out, out)
code, out, f = run(root, ["overnight"], FakeTencent(DAY, quotes=world(), sina={**SINA, "hf_OIL": SINA["hf_OIL"].replace("90.176", "60.0")}), MORNING)
check("overnight bad field caught", code == 2 and "Sina's format may have changed" in out and "布伦特原油: not available" in out and "纽约黄金: 3,741.02" in out, out)
code, out, f = run(root, ["overnight"], FakeTencent(DAY, quotes=world(), sina=403), MORNING)
check("overnight Sina blocked", code == 2 and "道琼斯: 98.00" in out and "Sina refused" in out, out)

print(f"\n{len(PASSED)} passed, {len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
