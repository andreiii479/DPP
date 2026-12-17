import numpy as np
import pandas as pd

import market_data as md

def _long(df: pd.DataFrame) -> pd.Series:
    s = df.unstack()
    s.index = s.index.set_names(["ticker", "date"])
    return s.swaplevel().sort_index()

def wide_features(panel: md.Panel, bench_close: pd.Series, cfg: dict) -> dict[str, pd.DataFrame]:
    close = panel.close.ffill()
    logp = np.log(close)
    feats = {}

    for w in cfg["return_windows"]:
        feats[f"ret_{w}d"] = logp - logp.shift(w)

    vw = cfg["vol_window"]
    feats[f"vol_{vw}d"] = logp.diff().rolling(vw, min_periods=vw).std()

    nw = cfg["volume_window"]
    vol = panel.volume.astype(float)
    feats[f"rel_volume_{nw}d"] = (vol / vol.rolling(nw, min_periods=nw).mean()).replace(
        [np.inf, -np.inf], np.nan)

    for w in cfg["ma_windows"]:
        feats[f"dist_ma_{w}"] = close / close.rolling(w, min_periods=w).mean() - 1

    b = np.log(bench_close.reindex(panel.close.index).ffill()).diff()
    feats["bench_ret"] = pd.DataFrame({t: b for t in panel.close.columns}, index=panel.close.index)
    return feats

def feature_columns(df: pd.DataFrame) -> list[str]:
    prefixes = ("ret_", "vol_", "rel_volume_", "dist_ma_", "bench_ret")
    return [c for c in df.columns if c.startswith(prefixes)]

def demean_target(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["target"] = df["fwd_ret"] - df.groupby("date")["fwd_ret"].transform("mean")
    return df

def build_dataset(panel: md.Panel, bench_close: pd.Series, cfg: dict,
                  use_tradable: bool = True) -> pd.DataFrame:

    fwd = np.log(panel.close.shift(-1) / panel.close)

    mask = panel.traded.copy()
    if use_tradable:
        mask &= md.tradable(panel).fillna(False)

    m = _long(mask)
    idx = m[m].index

    cols = {"close": panel.close, "volume": panel.volume, "fwd_ret": fwd}
    cols.update(wide_features(panel, bench_close, cfg))
    df = pd.DataFrame({name: _long(t).reindex(idx) for name, t in cols.items()})
    df = df.reset_index()

    df = df.dropna(subset=feature_columns(df)).reset_index(drop=True)
    df = demean_target(df)
    df["split"] = assign_split(df["date"])
    return df.sort_values(["date", "ticker"]).reset_index(drop=True)

def assign_split(dates: pd.Series) -> pd.Series:
    out = pd.Series(pd.NA, index=dates.index, dtype="object")
    for name, (start, end) in md.SPLITS.items():
        out[(dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))] = name
    return out
