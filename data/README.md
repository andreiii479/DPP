# Market data

A trimmed snapshot of [Stooq](https://stooq.com/db/h/) bulk data, **up to the session of 2026-12-11**.
It was built from the raw Stooq downloads (1.5+ GB, too big for git) by a script that is not in
the repo. Ask the team's data owner to rebuild it or change what is kept.

## What's here

| Folder | Contents | From |
|---|---|---|
| `stocks/daily/` | 65 liquid WSE stocks, daily bars | each stock's listing (as early as 1992) |
| `stocks/hourly/` | same 65 stocks, hourly bars | 2024-08-26 |
| `stocks/5min/` | same 65 stocks, 5-minute bars | 2026-07-13 |
| `indicators/` | daily P/E, P/B and market cap (mln PLN) per stock | 2007 or later |
| `indices/daily/` | WIG20, WIG20TR, WIG, mWIG40, sWIG80 + 14 WIG sector indices | |
| `indices/hourly/`, `indices/5min/` | WIG20, WIG20TR, WIG, mWIG40, sWIG80 | |
| `futures/daily/`, `futures/hourly/`, `futures/5min/` | FW20 (WIG20 futures), front contract, with open interest | 1998 / 2024-08-26 / 2026-07-13 |
| `rates/` | `wibor3m.csv` (WIBOR 3M) and `pl10y.csv` (10-year Polish bond yield), daily, in percent | 1995 / 1999 |
| `fx/` | EUR/PLN, USD/PLN daily | |
| `world/` | DAX, Nasdaq-100 daily | |
| `universe.csv` | the 65 stocks, their liquidity and where each timeframe starts | |

**How stocks were chosen:** still trading on 2026-12-11, and median daily turnover (close × volume)
over the last 60 sessions of at least 1,000,000 PLN (about 240,000 USD). A stricter 10M PLN cut
would keep the 28 most liquid. `bdf` passed but was removed: it is a penny stock (0.09 PLN at the
end of 2024, 12.80 at its 2026 peak) that only qualified because of its 2026 rally, and in 2022 its
price halved overnight on almost no trading, which looks like an unadjusted share event.

**Left out on purpose:** NewConnect stocks (none reach 1M PLN/day), investment funds, exchange-listed bonds,
options, structured products, certificates, other futures, macro data and most world data.

## Loading the data (daily)

`market_data.py` in the repo root loads the daily data with pandas and applies the rules below.
Use it rather than reading the CSVs yourself.

```python
import market_data as md

panel = md.load_stocks()          # dates x tickers on the WSE calendar; NaN prices where nothing traded
ok = md.tradable(panel)           # rules 2-4: may the bot trade this stock on this session?
rets = md.returns(panel)          # close-to-close returns since the last trade, dividends included
fills = md.next_open(panel)       # rule 1: the price an order decided after session t's close fills at
value = md.mark_prices(panel)     # last traded close: ONLY for valuing positions already held
rf = md.risk_free()               # rule 12: return on cash per session, lines up with rets
bench = md.benchmark_returns()    # rule 11: WIG20TR

train_rets = md.split(rets, "train")
```

Compute everything on the full history and split afterwards: the liquidity filter looks back 60
sessions, so splitting first leaves the start of each range with nothing tradable.

Also available: `tickers()`, `trading_days()`, `load_stock()`, `load_index()`, `load_futures()`,
`load_indicators()` and `load_rate()`. The checks in `tests/` run with `python -m pytest tests` or
`python tests/test_market_data.py`.

**Shared date ranges** (`md.SPLITS`), the same for everyone:

| Range | Dates | Use |
|---|---|---|
| `train` | 2005-01-01 to 2022-12-31 | build and tune strategies |
| `validation` | 2023-01-01 to 2024-12-31 | compare strategies and settings |
| `test` | 2025-01-01 to 2026-12-11 | run once, at the end. Never tune on it |

## Format

Daily files: `date,open,high,low,close,volume` with `date` as `YYYY-MM-DD`.
Intraday files: `datetime,open,high,low,close,volume` with `datetime` as `YYYY-MM-DD HH:MM`,
Warsaw local time.

**Intraday bars are labelled by their start time**: `09:00` in `hourly/` is 09:00–10:00, and in
`5min/` it is 09:00–09:05. Stooq labels hourly bars by their *end* time; they were shifted back an
hour here so both intraday sets agree. A bar's close is only known at the *end* of the bar.

Volume is rounded to whole shares (contracts for futures). Futures files have an extra
`open_interest` column; rate files are just `date,rate_pct`. Futures trade from 08:45, so their
first hourly bar is `08:00` (it holds 08:45–09:00 only).

## Rules for the trading model

Follow these in the bot and in every backtest. Each one stops the backtest from looking better
than real trading would. The data itself is left as Stooq published it; `market_data.py` applies
the rules marked *(loader)*.

**Timing**

1. **Act on a bar only after it has closed, and trade at the next bar's open at the earliest.**
   Bars are labelled by start time: the `09:00` bar closes at 09:05 in `5min/` and at 10:00 in
   `hourly/`. On daily data, a signal from day *t*'s close trades on day *t+1*. The same goes for
   indicators, which use the day's closing price. *(loader: `next_open`)*

**Which stocks to trade**

2. **Only trade a stock on a day when it was liquid at that time**, judged from data up to the
   day before: it traded on at least 55 of the last 60 sessions with a median turnover
   (close × volume) of at least 1M PLN. `universe.csv` was picked with today's data, so using it
   alone lets the backtest know which stocks would become liquid later. *(loader: `tradable`)*
3. **Never trade on a bar with volume 0.** No trades happened; the price is copied from the day
   before. There are 84 such daily bars, all from 1992–2014. *(loader: treated as no trade)*
4. **A missing day or bar means nothing traded. It is not an error.** Line stocks up against the
   trading calendar in `indices/daily/wig20.csv`, and never fill a gap with a price the bot could
   trade at. For 5-minute strategies, stick to stocks with nearly full bars: 12 of the 65 typically
   have at most 75 of the 94 bars a day (see `stocks/5min/`). *(loader: `load_stocks`)*

**Prices and returns**

5. **Use prices for returns only**: they are adjusted for dividends and splits (see Caveats).
6. **Take daily closes from the daily files**, not from the last hourly bar. The two disagree by
   more than 0.2% on about 1.4% of stock-days, and on 18 of those days the hourly data stops early.
7. **Don't count FW20's jump on roll days as profit or loss** (third Friday of March, June,
   September and December; see Caveats).
8. **A blank P/E means there is no meaningful P/E** (probably a loss-making period). Never read it
   as zero. About 14% of P/E cells are blank. *(loader: blank is NaN)*
9. **Keep the big moves.** There are 199 days with a move over 25%, mostly real moves in small,
   volatile stocks such as `gns`, `lbw` and `bmc`. Limit position size instead of deleting them.

**Measuring results**

10. **Charge trading costs on every order**: the broker's commission (including its minimum fee
    per order) and an estimate of the bid–ask spread. Stooq has no bid/ask data.
11. **Benchmark against WIG20TR or WIG, not WIG20.** The stock prices here include dividends;
    WIG20 does not, so it understates the market by roughly the dividend yield. WIG already
    includes dividends. *(loader: `benchmark_returns`)*
12. **Use WIBOR 3M as the risk-free rate**, for the Sharpe ratio and as the return on cash the bot
    isn't using. The file is an annual percentage; cash earns rate / 100 × calendar days / 365
    between sessions. *(loader: `risk_free`)*
13. **Backtest daily strategies from 2005 onward.** Before that, many of these stocks traded
    rarely. *(loader: the `train` range starts in 2005)*

## Caveats

- **Prices are adjusted for dividends and splits.** Use them for returns, not as the prices that
  actually traded (PKO's first daily close of 11.78 PLN in 2004 is an adjusted figure).
  Stooq recalculates the adjustments on every download, so a rebuild from a newer download will
  change old prices.
- **Survivorship and look-ahead bias.** The universe is picked from today's liquid, still-listed
  stocks. Companies that were delisted or became illiquid are missing, so long backtests will
  look better than real trading would. Rule 2 reduces this but cannot add the missing companies.
- **The liquidity filter is stricter on early years.** It uses adjusted prices, which understate
  how much money really traded years ago, and 1M PLN was worth more then. The median number of
  tradable stocks per session is 9 in 2005, 27 in 2015 and 59 in 2026.
- Some stocks are recent listings: `zab` (2024-10), `dia` (2025-02), `crq` (2026-04). See
  `universe.csv`.
- **FW20 jumps at each contract roll.** The series switches to the next contract when the
  front one expires (third Friday of March, June, September and December). The price can jump
  0.5–2% then without the market moving.
- Rate and FX files run to 2026-12-15, a few days past the stock data.
- The 5-minute data covers only 109 sessions: enough to simulate order execution, too short
  to validate a strategy on its own.
