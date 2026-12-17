# Market data

A trimmed snapshot of [Stooq](https://stooq.com/db/h/) bulk data, **up to the session of 2026-12-11**.
It is built by `scripts/build_dataset.py` from the raw Stooq zips, which are too big for git.
Re-run that script to rebuild it or to change what is kept.

## What's here

| Folder | Contents | From |
|---|---|---|
| `stocks/daily/` | 66 liquid WSE stocks, daily bars | each stock's listing (as early as 1992) |
| `stocks/hourly/` | same 66 stocks, hourly bars | 2024-08-26 |
| `stocks/5min/` | same 66 stocks, 5-minute bars | 2026-07-13 |
| `indicators/` | daily P/E, P/B and market cap (mln PLN) per stock | 2007 or later |
| `indices/daily/` | WIG20, WIG20TR, WIG, mWIG40, sWIG80 + 14 WIG sector indices | |
| `indices/hourly/`, `indices/5min/` | WIG20, WIG20TR, WIG, mWIG40, sWIG80 | |
| `futures/daily/`, `futures/hourly/`, `futures/5min/` | FW20 (WIG20 futures), front contract, with open interest | 1998 / 2024-08-26 / 2026-07-13 |
| `rates/` | `wibor3m.csv` (WIBOR 3M) and `pl10y.csv` (10-year Polish bond yield), daily, in percent | 1995 / 1999 |
| `fx/` | EUR/PLN, USD/PLN daily | |
| `world/` | DAX, Nasdaq-100 daily | |
| `universe.csv` | the 66 stocks, their liquidity and where each timeframe starts | |

**How stocks were chosen:** still trading on 2026-12-11, and median daily turnover (close × volume)
over the last 60 sessions of at least 1,000,000 PLN.
`python3 scripts/build_dataset.py --min-turnover 10000000` keeps only the ~28 most liquid.

**Left out on purpose:** NewConnect stocks (none reach 1M PLN/day), investment funds, exchange-listed bonds,
options, structured products, certificates, other futures, macro data and most world data.

## Format

Daily files: `date,open,high,low,close,volume` with `date` as `YYYY-MM-DD`.
Intraday files: `datetime,open,high,low,close,volume` with `datetime` as `YYYY-MM-DD HH:MM`,
Warsaw local time.

**Intraday bars are labelled by their start time**: `09:00` in `hourly/` is 09:00–10:00, and in
`5min/` it is 09:00–09:05. Stooq labels hourly bars by their *end* time; the build script shifts
them back an hour so both intraday sets agree. A bar's close is only known at the *end* of the bar.

Volume is rounded to whole shares (contracts for futures). Futures files have an extra
`open_interest` column; rate files are just `date,rate_pct`. Futures trade from 08:45, so their
first hourly bar is `08:00` (it holds 08:45–09:00 only).

**Benchmark:** compare the bot against **WIG20TR** or **WIG**, not WIG20. The stock prices here
include dividends; WIG20 does not, so it understates the market by roughly the dividend yield.
WIG already includes dividends. Use `wibor3m` as the risk-free rate (for the Sharpe ratio and
as the return on idle cash).

## Caveats

- **Prices are adjusted for dividends and splits.** Use them for returns, not as the prices that
  actually traded (PKO's first daily close of 11.78 PLN in 2004 is an adjusted figure).
  Stooq recalculates the adjustments on every download, so a rebuild from a newer download will
  change old prices.
- **Survivorship and look-ahead bias.** The universe is picked from today's liquid, still-listed
  stocks. Companies that were delisted or became illiquid are missing, so long backtests will
  look better than real trading would.
- Some stocks are recent listings: `zab` (2024-10), `dia` (2025-02), `crq` (2026-04). See
  `universe.csv`.
- **FW20 jumps at each contract roll.** The series switches to the next contract when the
  front one expires (third Friday of March, June, September and December). The price can jump
  0.5–2% then without the market moving; don't count that as profit or loss. Rate files run
  to 2026-12-15, a few days past the stock data.
- The 5-minute data covers only 109 sessions: enough to simulate order execution, too short
  to validate a strategy on its own.
