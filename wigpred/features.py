# Tinta (sectiunea 3.4 din documentatie, cu orizont configurabil):
#   r(i, t)   = randamentul logaritmic al actiunii i pe orizontul ales, pornind din ziua t
#   y(i, t)   = r(i, t) - media r(j, t) peste actiunile din setul de date din ziua t
#
# Doua variante (config/wigpred.yaml -> target):
#   close_to_close, h zile: ln(close t+h / close t)        (varianta initiala, h = 1)
#   open_to_open,   h zile: ln(open t+1+h / open t+1)      (cumparam la deschiderea de a doua zi,
#                                                           ca in backtest; h = 5 -> open t+1 .. open t+6)
#
# target_end = ziua in care se afla ultimul pret din tinta. Tinta devine cunoscuta abia atunci,
# deci la antrenare avem voie sa folosim doar randurile cu target_end inainte de perioada prezisa.
# Toate variabilele de intrare folosesc doar date pana in ziua t (inclusiv).

import numpy as np
import pandas as pd

import market_data as md


def _long(df):
    # Transformam tabelul din format wide in format long
    data = df.unstack()

    data.index = data.index.set_names(["ticker", "date"])

    return data.swaplevel().sort_index()


def wide_features(panel, bench_close, cfg):

    # Folosim preturile de inchidere. In zilele fara tranzactii pastram ultimul pret
    # cunoscut (ffill), doar pentru calculul pe ferestre; zilele acestea nu intra
    # oricum in setul final
    close = panel.close.ffill()

    log_prices = np.log(close)

    features = {}

    # Calculam randamentele pentru diferite perioade
    for window in cfg["return_windows"]:
        features[f"ret_{window}d"] = (
            log_prices - log_prices.shift(window)
        )

    # Calculam volatilitatea
    window = cfg["vol_window"]

    features[f"vol_{window}d"] = (
        log_prices.diff().rolling(
            window,
            min_periods=window
        ).std()
    )

    # Calculam volumul relativ
    window = cfg["volume_window"]

    volume = panel.volume.astype(float)
    avg_volume = volume.rolling(
        window,
        min_periods=window
    ).mean()

    relative_volume = volume / avg_volume

    features[f"rel_volume_{window}d"] = relative_volume.replace(
        [np.inf, -np.inf], np.nan
    )

    # Calculam distanta fata de media mobila
    for window in cfg["ma_windows"]:

        moving_average = close.rolling(
            window,
            min_periods=window
        ).mean()

        features[f"dist_ma_{window}"] = close / moving_average - 1

    # Calculam randamentul benchmark-ului
    benchmark = np.log(
        bench_close.reindex(panel.close.index).ffill()
    ).diff()

    features["bench_ret"] = pd.DataFrame(
        {ticker: benchmark for ticker in panel.close.columns},
        index=panel.close.index
    )

    return features


def feature_columns(df):
    # Selectam coloanele care contin indicatorii folositi de model
    prefixes = (
        "ret_",
        "vol_",
        "rel_volume_",
        "dist_ma_",
        "bench_ret"
    )

    columns = [
        col for col in df.columns
        if col.startswith(prefixes)
    ]

    return columns


def demean_target(df):
    # Copiem datele pentru a nu modifica tabelul original
    df = df.copy()

    # Scadem randamentul mediu al fiecarei zile
    average_return = df.groupby("date")["fwd_ret"].transform("mean")

    df["target"] = df["fwd_ret"] - average_return

    return df


def forward_returns(panel, kind="close_to_close", horizon=1):

    # Randamentul pe orizontul ales si ziua in care devine cunoscut (target_end).
    # Preturile sunt goale in zilele fara tranzactii, deci randamentul exista doar
    # daca actiunea a tranzactionat exact in zilele de inceput si de sfarsit
    calendar = panel.close.index

    if kind == "close_to_close":
        start = panel.close
        end = panel.close.shift(-horizon)
        end_offset = horizon
    elif kind == "open_to_open":
        start = panel.open.shift(-1)
        end = panel.open.shift(-(1 + horizon))
        end_offset = 1 + horizon
    else:
        raise ValueError(f"Tip de tinta necunoscut: {kind}")

    forward_return = np.log(end / start)

    # target_end pentru fiecare zi din calendar (gol daca iese din calendar)
    positions = np.arange(len(calendar)) + end_offset
    end_dates = pd.Series(pd.NaT, index=calendar, dtype="datetime64[ns]")
    inside = positions < len(calendar)
    end_dates[inside] = calendar[positions[inside]]

    return forward_return, end_dates


def build_dataset(panel, bench_close, cfg, use_tradable=True, target=None):

    # Calculam randamentul viitor (tinta). Implicit: close t -> close t+1
    target = target or {"type": "close_to_close", "horizon": 1}
    forward_return, end_dates = forward_returns(
        panel, target["type"], target["horizon"]
    )

    # Selectam actiunile tranzactionate
    mask = panel.traded.copy()

    # Filtrul de lichiditate din market_data foloseste doar date de pana ieri,
    # deci nu aduce informatii din viitor
    if use_tradable:
        mask = mask & md.tradable(panel).fillna(False)

    # Pastram doar datele valide
    mask_long = _long(mask)
    valid_index = mask_long[mask_long].index

    # Cream tabelul cu preturi, volum si randamente
    data = {
        "close": panel.close,
        "volume": panel.volume,
        "fwd_ret": forward_return
    }

    # Adaugam indicatorii calculati anterior
    data.update(wide_features(panel, bench_close, cfg))

    # Transformam datele in format long
    df = pd.DataFrame({
        name: _long(table).reindex(valid_index)
        for name, table in data.items()
    })

    df = df.reset_index()

    # Ziua in care tinta devine cunoscuta (folosita la walk-forward)
    df["target_end"] = df["date"].map(end_dates)

    # Eliminam randurile care au valori lipsa la indicatori
    columns = feature_columns(df)

    df = df.dropna(
        subset=columns
    ).reset_index(drop=True)

    # Calculam target-ul DUPA ce am eliminat randurile incomplete: media pietei
    # trebuie calculata doar pe actiunile ramase, altfel media tintei pe zi nu mai e 0
    df = demean_target(df)

    # Impartim datele in perioade
    df["split"] = assign_split(df["date"])

    return df.sort_values(
        ["date", "ticker"]
    ).reset_index(drop=True)


def assign_split(dates):

    # Cream o coloana in care salvam perioada fiecarei date
    result = pd.Series(
        pd.NA,
        index=dates.index,
        dtype="object"
    )

    # Verificam in ce perioada se afla fiecare data
    for name, (start, end) in md.SPLITS.items():

        start_date = pd.Timestamp(start)
        end_date = pd.Timestamp(end)

        selected = (
            (dates >= start_date) &
            (dates <= end_date)
        )

        result[selected] = name

    return result
