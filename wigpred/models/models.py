import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .base import BaseModel

class ZeroModel(BaseModel):
    name = "zero"

    def fit(self, df):
        return self

    def predict(self, df):
        return np.zeros(len(df))

class MomentumModel(BaseModel):
    name = "momentum"

    def fit(self, df):
        return self

    def predict(self, df):
        r = df["ret_20d"]
        return (r - r.groupby(df["date"]).transform("mean")).to_numpy()

class RidgeModel(BaseModel):
    name = "ridge"

    def fit(self, df):
        self.pipe = make_pipeline(StandardScaler(), Ridge(**self.params))
        self.pipe.fit(df[self.feature_cols], df["target"])
        return self

    def predict(self, df):
        return self.pipe.predict(df[self.feature_cols])

    def coefficients(self) -> pd.Series:
        return pd.Series(self.pipe[-1].coef_, index=self.feature_cols).sort_values()

class LGBMModel(BaseModel):
    name = "lightgbm"

    def fit(self, df):
        from lightgbm import LGBMRegressor
        self.model = LGBMRegressor(verbose=-1, **self.params)
        self.model.fit(df[self.feature_cols], df["target"])
        return self

    def predict(self, df):
        return self.model.predict(df[self.feature_cols])

REGISTRY = {m.name: m for m in (ZeroModel, MomentumModel, RidgeModel, LGBMModel)}

def create_model(name: str, feature_cols: list[str], params: dict | None = None,
                 seed: int | None = None) -> BaseModel:
    if name not in REGISTRY:
        raise ValueError(f"Model necunoscut '{name}'. Disponibile: {list(REGISTRY)}")
    params = dict(params or {})
    if name == "lightgbm" and seed is not None:
        params.setdefault("random_state", seed)
    return REGISTRY[name](feature_cols, **params)
