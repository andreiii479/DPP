import numpy as np
import pandas as pd

def daily_ic(df: pd.DataFrame, pred_col: str = "pred") -> pd.Series:
    def one_day(g):
        if g[pred_col].nunique() < 2:
            return np.nan
        return g[pred_col].corr(g["target"], method="spearman")
    return df.groupby("date")[[pred_col, "target"]].apply(one_day)

def metrics(df: pd.DataFrame, pred_col: str = "pred") -> dict:
    d = df.dropna(subset=["target"])
    ic = daily_ic(d, pred_col).dropna()
    err = d[pred_col] - d["target"]
    nonzero = d[pred_col] != 0
    return {
        "ic_mean": ic.mean() if len(ic) else np.nan,
        "ic_t": ic.mean() / ic.std() * np.sqrt(len(ic)) if len(ic) > 1 else np.nan,
        "direction": (np.sign(d.loc[nonzero, pred_col]) == np.sign(d.loc[nonzero, "target"])).mean()
                     if nonzero.any() else np.nan,
        "mae": err.abs().mean(),
        "rmse": np.sqrt((err ** 2).mean()),
        "days": len(ic),
        "rows": len(d),
    }
