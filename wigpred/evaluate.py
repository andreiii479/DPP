import numpy as np


def daily_ic(df, pred_col="pred"):

    # Calculam corelatia dintre predictii si target pentru fiecare zi
    def calculate_ic(data):

        # Verificam daca exista suficiente valori diferite. Daca modelul da aceeasi
        # predictie pentru toate actiunile (ex. modelul "zero"), nu le ordoneaza,
        # deci corelatia nu are sens
        if data[pred_col].nunique() < 2:
            return np.nan

        # Calculam corelatia Spearman
        return data[pred_col].corr(data["target"], method="spearman")

    result = df.groupby("date")[[pred_col, "target"]].apply(calculate_ic)

    return result


def metrics(df, pred_col="pred"):

    # Eliminam randurile fara target
    data = df.dropna(subset=["target"])

    # Calculam IC pentru fiecare zi
    ic = daily_ic(data, pred_col).dropna()

    # Calculam eroarea dintre predictie si valoarea reala
    error = data[pred_col] - data["target"]

    # Pastram predictiile diferite de zero: o predictie de 0 nu spune nici "creste",
    # nici "scade", deci nu poate fi corecta sau gresita ca directie
    nonzero = data[pred_col] != 0

    # Calculam indicatorii de performanta
    # ic_t = statistica t a IC-ului: arata daca IC-ul mediu e diferit de zero
    # sau a iesit din intamplare (peste 2 inseamna, in mare, un semnal real)
    if len(ic) > 1:
        ic_t = ic.mean() / ic.std() * np.sqrt(len(ic))
    else:
        ic_t = np.nan

    if nonzero.any():
        direction = (
            np.sign(data.loc[nonzero, pred_col]) ==
            np.sign(data.loc[nonzero, "target"])
        ).mean()
    else:
        direction = np.nan

    mae = error.abs().mean()
    rmse = np.sqrt((error ** 2).mean())

    return {
        "ic_mean": ic.mean() if len(ic) > 0 else np.nan,
        "ic_t": ic_t,
        "direction": direction,
        "mae": mae,
        "rmse": rmse,
        "days": len(ic),
        "rows": len(data)
    }