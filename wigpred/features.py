# Tinta (sectiunea 3.4 din documentatie):
#   r(i, t+1) = ln(P(i, t+1) / P(i, t))
#   y(i, t)   = r(i, t+1) - media r(j, t+1) peste actiunile din setul de date din ziua t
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


def build_dataset(panel, bench_close, cfg, use_tradable=True):

    # Calculam randamentul pentru urmatoarea zi. Exista doar daca actiunea a
    # tranzactionat si azi, si in ziua urmatoare de bursa (altfel pretul e gol),
    # deci nu se calculeaza niciodata peste mai multe zile
    forward_return = np.log(
        panel.close.shift(-1) / panel.close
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