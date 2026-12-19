from importlib.util import find_spec

import numpy as np
import pandas as pd
from abc import abstractmethod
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

class NeuralModel(BaseModel):
    # Predictia este media a n_seeds retele antrenate cu seed-uri diferite.
    DEFAULTS = dict(hidden=32, dropout=0.3, lr=0.001, weight_decay=0.01, batch_size=1024,
                    max_epochs=20, patience=4, val_sessions=252, n_seeds=3, random_state=0)

    @abstractmethod
    def inputs(self, df):
        ...
    @abstractmethod
    def build_net(self, n_inputs, hidden, dropout):
        ...

    def fit(self, df):
        from .neural import train_net
        params = {**self.DEFAULTS, **self.params}
        # pop() pe un dict ia valoarea cheii si o scoate din dict
        params.pop("lookback", None)
        seed, n_seeds = params.pop("random_state"), params.pop("n_seeds")
        hidden, dropout = params.pop("hidden"), params.pop("dropout")

        # Impartim tinta la dispersia zilei, ca zilele agitate sa nu domine antrenarea
        daily_std = df.groupby("date")["target"].transform("std")
        self.scale = daily_std.mean()
        # Scalam targetul (daca nu scalam zilele de boom/crash 
        # erau mult mai influente decat cele calme)
        scaled = df.assign(target=(df["target"] / daily_std).clip(-4, 4)).dropna(subset=["target"])

        inputs = self.inputs(scaled)
        # Luam n_seeds networkuri (adica 3) cu seeduri diferite si le facem averageul
        self.nets = [
            train_net(lambda n: self.build_net(n, hidden, dropout), inputs, scaled, seed + i, **params)
            for i in range(n_seeds)
        ]
        return self

    def predict(self, df):
        from .neural import predict_net
        inputs = self.inputs(df)
        return np.mean([predict_net(net, inputs) for net in self.nets], axis=0) * self.scale

class MLPModel(NeuralModel):
    # Aceleasi variabile ca Ridge si LightGBM
    name = "mlp"
    DEFAULTS = {**NeuralModel.DEFAULTS, "hidden": 64}

    def inputs(self, df):
        from .neural import rank_inputs
        return rank_inputs(df, self.feature_cols)

    def build_net(self, n_inputs, hidden, dropout):
        from .mlp import MLPNet
        return MLPNet(n_inputs, hidden, dropout)

# Parinte pentru GRU si CNN (ambele au ca input ultimele 40 zile)
class SequenceModel(NeuralModel):
    # Nu foloseste feature_cols: citeste direct ultimele `lookback` sesiuni din market_data
    def inputs(self, df):
        from .neural import PriceWindows
        return PriceWindows(df, self.params.get("lookback", 40))

class GRUModel(SequenceModel):
    name = "gru"

    def build_net(self, n_inputs, hidden, dropout):
        from .gru import GRUNet
        return GRUNet(n_inputs, hidden, dropout)

class CNNModel(SequenceModel):
    name = "cnn"

    def build_net(self, n_inputs, hidden, dropout):
        from .cnn import CNNNet
        return CNNNet(n_inputs, hidden, dropout)

REGISTRY = {m.name: m for m in (ZeroModel, MomentumModel, RidgeModel, LGBMModel,
                                MLPModel, GRUModel, CNNModel)}

# Verifica daca se poate rula (daca ai torch in setup)
def available_models() -> list[str]:
    has_torch = find_spec("torch") is not None
    return [n for n, m in REGISTRY.items() if has_torch or not issubclass(m, NeuralModel)]

# Construieste modelul cu acel nume (Daca modelul exista)
def create_model(name: str, feature_cols: list[str], params: dict | None = None,
                 seed: int | None = None) -> BaseModel:
    if name not in REGISTRY:
        raise ValueError(f"Model necunoscut '{name}'")
    params = dict(params or {})
    if seed is not None and issubclass(REGISTRY[name], (LGBMModel, NeuralModel)):
        params.setdefault("random_state", seed)
    return REGISTRY[name](feature_cols, **params)
