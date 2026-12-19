# Ordinea in timp (fara informatii din viitor):
#   ziua t, la inchidere: modelul face predictia cu date pana in ziua t
#   ziua t+1, la deschidere: cumparam actiunile alese
#   ziua t+2, la deschidere: le vindem
# De aceea randamentul obtinut pe baza semnalului din ziua t apare in ziua t+2.

import numpy as np
import pandas as pd

import market_data as md


TRADING_DAYS = 252


def open_to_open_returns(panel):
    # Calculam randamentul de la deschiderea zilei urmatoare
    # pana la deschiderea zilei de dupa aceasta
    entry = md.next_open(panel)

    exit_price = md.next_open(panel).shift(-1)

    # Daca actiunea nu are pret de deschidere in t+2, o evaluam
    # la ultimul pret de inchidere cunoscut
    exit_price = exit_price.fillna(md.mark_prices(panel).shift(-2))

    returns = exit_price / entry - 1

    return returns.where(entry.notna())


def portfolio_returns(weights, asset_ret, cost_bps):
    # Calculam randamentul portofoliului
    gross = (weights * asset_ret.reindex_like(weights)).sum(
        axis=1, min_count=1
    )

    # Calculam cat de mult se schimba ponderile (vanzari + cumparari):
    # 2 = tot portofoliul schimbat, 1 = jumatate
    turnover = weights.diff().abs().sum(axis=1)
    turnover.iloc[0] = weights.iloc[0].abs().sum()

    # Calculam costurile tranzactiilor
    cost = turnover * cost_bps / 10000

    net = gross - cost

    return pd.DataFrame({
        "gross": gross,
        "turnover": turnover,
        "cost": cost,
        "net": net
    })


def top_n_weights(pred_wide, valid, n):
    # Pastram doar actiunile care pot fi cumparate
    predictions = pred_wide.where(valid)

    # Ordonam actiunile dupa predictii
    ranks = predictions.rank(axis=1, ascending=False, method="first")

    # Alegem primele n actiuni
    selected = ranks <= n

    # Acordam aceeasi pondere fiecarei actiuni
    weights = selected.div(selected.sum(axis=1), axis=0)

    return weights.fillna(0.0)


def equal_weights(pred_wide, valid):
    # Alegem toate actiunile disponibile
    selected = pred_wide.notna() & valid

    # Impartim portofoliul in mod egal
    weights = selected.div(selected.sum(axis=1), axis=0)

    return weights.fillna(0.0)


def run_backtest(preds, panel, bench_ret, top_n=10, cost_bps=10.0):

    # Transformam predictiile intr-un tabel cu date si actiuni
    calendar = panel.close.index

    pred_wide = preds.pivot(
        index="date",
        columns="ticker",
        values="pred"
    )

    pred_wide = pred_wide.reindex(calendar)
    pred_wide = pred_wide.reindex(columns=panel.close.columns)

    # Calculam randamentele actiunilor
    asset_ret = open_to_open_returns(panel)

    # Verificam ce actiuni pot fi tranzactionate
    valid = asset_ret.notna()

    # Pastram doar zilele in care avem predictii
    active = pred_wide.notna().any(axis=1)

    pred_wide = pred_wide[active]
    asset_ret = asset_ret[active]
    valid = valid[active]

    # Calculam rezultatele strategiei principale
    weights = top_n_weights(pred_wide, valid, top_n)
    strategy = portfolio_returns(weights, asset_ret, cost_bps)

    # Calculam rezultatele unui portofoliu cu ponderi egale
    weights_equal = equal_weights(pred_wide, valid)
    equal = portfolio_returns(weights_equal, asset_ret, cost_bps)

    # Mutam rezultatele din ziua semnalului (t) in ziua in care
    # sunt realizate (t+2), cand vindem actiunile
    positions = calendar.get_indexer(strategy.index)

    realized_dates = calendar[
        np.minimum(positions + 2, len(calendar) - 1)
    ]

    keep = positions + 2 < len(calendar)

    # Cream tabelul final cu randamente
    out = pd.DataFrame({
        "strategy": strategy["net"].to_numpy(),
        "strategy_gross": strategy["gross"].to_numpy(),
        "turnover": strategy["turnover"].to_numpy(),
        "equal_weight": equal["net"].to_numpy()
    }, index=realized_dates)[keep]

    out.index.name = "date"

    # Adaugam randamentul benchmark-ului
    out["benchmark"] = bench_ret.reindex(out.index)

    return out.dropna(subset=["strategy"])


def performance(ret, rf=None):
    # Eliminam valorile lipsa
    returns = ret.dropna()

    if returns.empty:
        return {}

    # Calculam evolutia portofoliului
    equity = (1 + returns).cumprod()

    years = len(returns) / TRADING_DAYS

    # Calculam randamentul in exces fata de rata fara risc
    if rf is not None:
        excess = returns - rf.reindex(returns.index).fillna(0.0)
    else:
        excess = returns

    # Calculam volatilitatea
    volatility = returns.std() * np.sqrt(TRADING_DAYS)

    # Calculam Sharpe Ratio
    if excess.std() > 0:
        sharpe = excess.mean() / excess.std() * np.sqrt(TRADING_DAYS)
    else:
        sharpe = np.nan

    # Calculam drawdown-ul maxim
    drawdown = equity / equity.cummax() - 1

    return {
        "total_return": equity.iloc[-1] - 1,
        "cagr": equity.iloc[-1] ** (1 / years) - 1 if years > 0 else np.nan,
        "volatility": volatility,
        "sharpe": sharpe,
        "max_drawdown": drawdown.min(),
        "days": len(returns)
    }


def summary(daily, rf=None):
    results = []

    # Calculam indicatorii pentru fiecare portofoliu
    portfolios = [
        "strategy",
        "strategy_gross",
        "equal_weight",
        "benchmark"
    ]

    for name in portfolios:
        results.append({
            "portfolio": name,
            **performance(daily[name], rf)
        })

    df = pd.DataFrame(results)

    # Adaugam turnover-ul mediu al strategiei
    df.loc[
        df["portfolio"] == "strategy",
        "avg_daily_turnover"
    ] = daily["turnover"].mean()

    return df


def equity_curves(daily):
    # Selectam portofoliile pe care vrem sa le comparam
    portfolios = [
        "strategy",
        "equal_weight",
        "benchmark"
    ]

    # Calculam evolutia valorii fiecarui portofoliu
    curves = (1 + daily[portfolios].fillna(0.0)).cumprod()

    return curves