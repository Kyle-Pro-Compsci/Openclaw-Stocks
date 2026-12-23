---
name: market
description: Market figures (A-share prices and history, breadth, limit-ups, sector boards, overnight US, Hong Kong, A50, yuan, oil, gold). Use instead of searching for prices.
---

# Market data

One script, `{baseDir}/market.py`, run through `exec`. It fetches figures from Tencent, Eastmoney and
Sina, checks them, and does the arithmetic: averages, ratios, ranges, and the starting-guide rules. It reports facts and rule checks
only. Whether a day is notable, which levels matter, and why anything moved are for you to decide.

Always run it as `python -X utf8 {baseDir}/market.py <command> ...`. `--help` lists every option.

## For any question about prices

**`quote --codes <code>,<code>,...`: the latest figures for any stocks or indices, at any time.** Put
every code you need in one call, up to 60, rather than one call each. During trading it says
`INTRADAY, as of HH:MM`: those are figures so far, never a close, so do not write them anywhere as
one.

**`bars --code <code> --from <day> [--to <day>]`: daily bars for one code over a date range**, with
the change over the whole range. Prices are as traded; add `--adjusted` when the range might include
a dividend or share issue and you need the true change. More than 30 sessions go to a file in
`scratch`, named in the output.

**`overnight`: US and Hong Kong indices, Chinese companies listed in the US, A50 futures, the offshore
yuan, the dollar index, oil and gold.** Each figure carries its own date and time. `STILL TRADING`
means it is not a close, and `OLD` means that market was probably shut. It says what moved, not why:
search the news for that.

## For programs

**`close --date <session>`: closing figures, for the post-close run only.** Use the session the gate
gave you. It takes a minute or two, since requests are spaced out. It prints:

* each tracked index, with the swings reading for each one in `market state`, worked out by the
  readme's rule;
* the market: turnover, advancers and decliners, limit-ups and limit-downs, 炸板率 (the share of stocks
  that reached the limit but did not hold it), 连板高度 (the longest run of daily limit-ups), and which
  industries the limit-ups were in;
* each active sector's price board: its change, and how many of its stocks rose and fell;
* each `active` and `passive` stock, and how it compares with its last 20 sessions;
* the notable-day rules each stock met. A rule met is a reason to look, not a verdict;
* `EX-RIGHTS` where a stock's previous close changed, which usually means a dividend or a share
  issue. Say so when you write about that stock's price.

It also writes a draft `market closes` entry to `scratch`, with the figures filled in. Fill in what
it lists as yours: each sector's `note`, the consensus and working hypothesis, and each stock's
`notable`. Then add it with the `logs` skill, as for any log entry.

Advancers and decliners and the sector figures exist only for the latest session, until the next one
opens. For an earlier session they are gaps.

**`history --code <code>`: about a year of one stock's prices, when it is added.** Prints the year's
range, its turning points, typical daily moves and turnover, and the days in the last six months that
met a notable-day rule. Use these to seed the stock's trading history and key levels: research each
candidate day before writing it up. Every bar is in a table in `scratch`, named in the output. Read
it only for a date you need.

**`index-history`: about a year of the tracked indices.** Prints weekly closes, turning points, the
move since the last one, and the swings reading. For setting and checking the trend in `market state`.
`--code` picks one index.

**`board --find <name>`: Eastmoney's sector boards that match a name, to choose a sector's price
board.** Prints each board's code, how many stocks it holds, and which of the sector's tracked stocks
are in it. Add `--sector <name>` when the sector's name in `sectors` differs from the one you search
for. `board --stock <code>` lists every board one stock belongs to, for when the search finds nothing
that fits. The rule for choosing is in `sectors readme` → *Price board*.

Prices in `history` are adjusted (前复权), so old levels compare with today's price. The figures in
`close` and `quote` are the actual prices traded.

## When it fails

Every problem is printed on an `ERROR:` line, with the number of requests made.

* **Exit code 1: the command was wrong, or it is too early.** Fix it as the error says and run it
  again, at most twice. If it says the session has not closed, wait as it says.
* **Exit code 2: not the command's fault.** A source refused, could not be reached, or sent
  something in a form the script does not recognise. **Do not retry**: retrying can make a block
  last longer. The other sources' figures are still good. Use whatever it did print. A figure it could not get is missing: leave it `null`, list
  it in `gaps`, and put the error in the operations message. Never fill it in from memory or estimate
  it.
* **If it says too many requests were made recently, or that an earlier run saw a block**, it gives
  the time when requests can start again. Carry on with other work and try again after that time.
  If the figures cannot wait, treat them as missing, as above.

**Never call these data addresses yourself**, with `web_fetch` or any other way. The script limits
how often it asks and stops at the first sign of a block; a direct call does neither. If the error
says the format may have changed, do not try to fix the script either: tell the user, who will.
