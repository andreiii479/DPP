# Partea comuna a retelelor neuronale: datele de intrare si antrenarea.
from functools import lru_cache

import numpy as np
import pandas as pd
import torch
from torch import nn

import market_data as md

# Sesiuni lasate libere intre antrenare si validarea interna, ca tintele sa nu se suprapuna
GAP = 6

# Aducem preturile in inputuri pentru GRU/CNN
def build_channels(panel, index_close):
    # Factorii constanti aduc toate canalele la marimi apropiate de 1
    close = panel.close.ffill()
    ret = np.log(close).diff()
    volume = panel.volume.astype(float)
    index_ret = np.log(index_close.reindex(close.index).ffill()).diff()
    
    # Scalam inputurile pentru network
    channels = [
        ret * 40,
        np.log(panel.open / close.shift(1)) * 60,
        np.log(panel.high / panel.low) * 40 - 1,
        np.log1p(volume / volume.rolling(60).mean()) - 0.7,
        ret.sub(index_ret, axis=0) * 40,
        ret.mul(0).add(index_ret, axis=0) * 60,
    ]
    data = np.stack([c.to_numpy(np.float32) for c in channels], axis=-1)
    # Unde avem valori lipsa le schimbam cu 0, si limitam schimbarile mari la [-5, 5]
    return np.nan_to_num(data, nan=0.0, posinf=0.0, neginf=0.0).clip(-5, 5)

# Pastreaza datele in memorie
@lru_cache(maxsize=1)
def _market():
    panel = md.load_stocks()
    data = build_channels(panel, md.load_index("wig20")["close"])
    return torch.from_numpy(data), panel.close.index, panel.close.columns

# Posibila eroare la schimbarea datasetului, daca nu gaseste o actiune
# continua cu urmatoarea fara sa stim
def locate(df):
    _, calendar, tickers = _market()
    day = calendar.get_indexer(df["date"])
    stock = tickers.get_indexer(df["ticker"])
    return torch.from_numpy(day), torch.from_numpy(stock)


class PriceWindows:
    # Ultimele `lookback` sesiuni pentru fiecare rand. Ferestrele se construiesc la cerere,
    # pe bucati, ca sa nu ocupe memoria
    def __init__(self, df, lookback):
        self.day, self.stock = locate(df)
        self.offsets = torch.arange(lookback - 1, -1, -1)

    def __len__(self):
        return len(self.day)

    def __getitem__(self, rows):
        day, stock = self.day[rows], self.stock[rows]
        return _market()[0][(day[:, None] - self.offsets).clamp(min=0), stock[:, None]]


def rank_inputs(df, columns):
    # Locul actiunii in ziua respectiva, intre -0.5 si 0.5. Randamentul indicelui e acelasi
    # pentru toate actiunile, deci il lasam ca valoare
    x = df.groupby("date")[columns].rank(pct=True) - 0.5
    if "bench_ret" in columns:
        x["bench_ret"] = (df["bench_ret"] * 50).clip(-3, 3)
    return torch.from_numpy(x.to_numpy(np.float32).copy())


def predict_net(net, inputs, rows=None):
    # Decidem la ce randuri dam predict 
    rows = torch.arange(len(inputs)) if rows is None else rows
    # Switch in modul evaluation
    net.eval()
    with torch.no_grad():
        # Split ca sa nu le bagam pe toate in memorie in acelasi timp
        return torch.cat([net(inputs[part]) for part in rows.split(8192)]).numpy()


def mean_ic(pred, target, day):
    df = pd.DataFrame({"pred": pred, "target": target, "day": day})
    ranks = df.groupby("day")[["pred", "target"]].rank()
    return ranks.groupby(df["day"]).apply(lambda g: g["pred"].corr(g["target"])).mean()


def train_net(build_net, inputs, df, seed, lr, weight_decay,
              batch_size, max_epochs, patience, val_sessions):
    day, _ = locate(df)
    target = torch.from_numpy(df["target"].to_numpy(np.float32).copy())

    # Ultimul an din antrenare decide cand ne oprim
    val_start = int(day.max()) - val_sessions
    train = torch.where(day < val_start - GAP)[0]
    val = torch.where(day >= val_start)[0]

    # Buildul networkului
    torch.manual_seed(seed)
    net = build_net(inputs[:1].shape[-1])
    optimizer = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=weight_decay)

    # Antrenam pt fiecare epoca
    best_ic, best_state, bad_epochs = -np.inf, None, 0
    for i in range(max_epochs):
        net.train()
        for batch in train[torch.randperm(len(train))].split(batch_size):
            optimizer.zero_grad()
            nn.functional.mse_loss(net(inputs[batch]), target[batch]).backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            optimizer.step()

        # Verificam daca trebuie sa ne oprim
        ic = mean_ic(predict_net(net, inputs, val), target[val].numpy(), day[val].numpy())
        if best_state is None or ic > best_ic:
            best_ic, bad_epochs = ic, 0
            best_state = {k: v.clone() for k, v in net.state_dict().items()}
        else:
            bad_epochs += 1
            if bad_epochs >= patience:
                break

    net.load_state_dict(best_state)
    return net
