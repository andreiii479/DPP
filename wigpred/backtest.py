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


def top_n_weights(pred_wide, valid, n, hold_rank=None):
    # Regula de selectie, ca sa nu schimbam portofoliul in fiecare zi:
    #   - o actiune detinuta ramane in portofoliu cat timp e in top hold_rank (ex. 20);
    #   - locurile libere se completeaza cu cele mai bune actiuni, pana la n (ex. 10).
    # Cu hold_rank = n se obtine varianta initiala: top n refacut in fiecare zi.
    hold_rank = hold_rank or n

    # Pastram doar actiunile care pot fi cumparate
    predictions = pred_wide.where(valid)

    # Ordonam actiunile dupa predictii (1 = cea mai buna)
    ranks = predictions.rank(axis=1, ascending=False, method="first")

    weights = pd.DataFrame(0.0, index=ranks.index, columns=ranks.columns)
    held = []

    for day in ranks.index:
        day_ranks = ranks.loc[day]

        # Vindem actiunile care au iesit din top hold_rank (sau nu mai pot fi tranzactionate)
        held = [t for t in held if day_ranks[t] <= hold_rank]

        # Completam pana la n cu cele mai bune actiuni pe care nu le avem deja
        for ticker in day_ranks.dropna().sort_values().index:
            if len(held) >= n:
                break
            if ticker not in held:
                held.append(ticker)

        # Acordam aceeasi pondere fiecarei actiuni detinute
        if held:
            weights.loc[day, held] = 1.0 / len(held)

    return weights


def equal_weights(pred_wide, valid):
    # Alegem toate actiunile disponibile
    selected = pred_wide.notna() & valid

    # Impartim portofoliul in mod egal
    weights = selected.div(selected.sum(axis=1), axis=0)

    return weights.fillna(0.0)


def run_backtest(preds, panel, bench_ret, top_n=10, cost_bps=10.0, hold_rank=None):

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
    weights = top_n_weights(pred_wide, valid, top_n, hold_rank)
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


def summary_by_period(daily, rf=None, min_days=20):
    # Indicatorii pe toata perioada si separat pe train / validation / test
    # (alegem varianta dupa validation; test se ruleaza o singura data, la final).
    # Sarim peste perioadele mai scurte de o luna: ultimele randamente se realizeaza
    # cu doua zile dupa semnal si pot cadea in perioada urmatoare, iar cateva zile
    # anualizate dau cifre fara sens
    tables = [summary(daily, rf).assign(period="toata perioada")]

    for name, (start, end) in md.SPLITS.items():
        part = daily.loc[start:end]
        if len(part) >= min_days:
            tables.append(summary(part, rf).assign(period=name))

    result = pd.concat(tables, ignore_index=True)
    columns = ["period"] + [c for c in result.columns if c != "period"]
    return result[columns]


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
