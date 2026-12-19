from abc import ABC, abstractmethod
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

class BaseModel(ABC):
    name: str = "base"

    def __init__(self, feature_cols: list[str], **params):
        self.feature_cols = feature_cols
        self.params = params

    @abstractmethod
    def fit(self, df: pd.DataFrame) -> "BaseModel":
        ...

    @abstractmethod
    def predict(self, df: pd.DataFrame) -> np.ndarray:
        ...

    def save(self, path: str | Path) -> None:
        joblib.dump(self, path)

    @staticmethod
    def load(path: str | Path) -> "BaseModel":
        return joblib.load(path)
