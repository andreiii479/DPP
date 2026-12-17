from __future__ import annotations

from dataclasses import dataclass, fields
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / "data"

SPLITS = {
    "train": ("2005-01-01", "2022-12-31"),
    "validation": ("2023-01-01", "2024-12-31"),
    "test": ("2025-01-01", "2026-12-11"),
}

LOOKBACK_SESSIONS = 60
MIN_TRADED_SESSIONS = 55
MIN_MEDIAN_TURNOVER_PLN = 1_000_000


@dataclass(frozen=True)
class Panel:
    open: pd.DataFrame
    high: pd.DataFrame
    low: pd.DataFrame
    close: pd.DataFrame
    volume: pd.DataFrame
    traded: pd.DataFrame


def _read(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df.index.name = "date"
    return df


def tickers() -> list[str]:
    return pd.read_csv(DATA_DIR / "universe.csv", dtype={"ticker": str})["ticker"].tolist()


def trading_days() -> pd.DatetimeIndex:
    return _read(DATA_DIR / "indices" / "daily" / "wig20.csv").index


def load_stock(ticker: str) -> pd.DataFrame:
    return _read(DATA_DIR / "stocks" / "daily" / f"{ticker}.csv")


def load_index(name: str) -> pd.DataFrame:
    return _read(DATA_DIR / "indices" / "daily" / f"{name}.csv")


def load_futures(name: str = "fw20") -> pd.DataFrame:
    return _read(DATA_DIR / "futures" / "daily" / f"{name}.csv")


def load_indicators(ticker: str) -> pd.DataFrame:
    return _read(DATA_DIR / "indicators" / f"{ticker}.csv")


def load_rate(name: str = "wibor3m") -> pd.Series:
    return _read(DATA_DIR / "rates" / f"{name}.csv")["rate_pct"]


def load_stocks(names: list[str] | None = None) -> Panel:
    calendar = trading_days()
    frames = {t: load_stock(t) for t in (names or tickers())}

    def field(col: str) -> pd.DataFrame:
        return pd.DataFrame({t: f[col] for t, f in frames.items()}).reindex(calendar)

    volume = field("volume").fillna(0).astype("int64")
    traded = volume > 0
    prices = {col: field(col).where(traded) for col in ("open", "high", "low", "close")}
    return Panel(volume=volume, traded=traded, **prices)


def returns(panel: Panel) -> pd.DataFrame:
    return panel.close / panel.close.ffill().shift(1) - 1


def mark_prices(panel: Panel) -> pd.DataFrame:
    # For valuing positions already held only, never as a trade price.
    return panel.close.ffill()


def next_open(panel: Panel) -> pd.DataFrame:
    return panel.open.shift(-1)


def tradable(panel: Panel) -> pd.DataFrame:
    turnover = (panel.close * panel.volume).where(panel.traded, 0.0)
    window = dict(window=LOOKBACK_SESSIONS, min_periods=LOOKBACK_SESSIONS)
    sessions_traded = panel.traded.astype("int64").shift(1).rolling(**window).sum()
    median_turnover = turnover.shift(1).rolling(**window).median()
    return (sessions_traded >= MIN_TRADED_SESSIONS) & (median_turnover >= MIN_MEDIAN_TURNOVER_PLN)


def benchmark_returns(name: str = "wig20tr") -> pd.Series:
    close = load_index(name)["close"].reindex(trading_days())
    return (close / close.ffill().shift(1) - 1).rename(name)


def risk_free() -> pd.Series:
    calendar = trading_days()
    rate = load_rate("wibor3m")
    rate = rate.reindex(rate.index.union(calendar)).ffill().reindex(calendar)
    days = calendar.to_series().diff().dt.days
    return (rate.shift(1) / 100 * days / 365).rename("risk_free")


def split(data, name: str):
    start, end = SPLITS[name]
    if isinstance(data, Panel):
        return Panel(**{f.name: getattr(data, f.name).loc[start:end] for f in fields(Panel)})
    return data.loc[start:end]
