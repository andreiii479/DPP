import pandas as pd

from wigpred.evaluate import metrics
from wigpred.models.models import create_model


def month_starts(dates, start, end):
    dates = pd.to_datetime(dates.unique())
    dates = pd.Series(dates).sort_values()

    dates = dates[
        (dates >= pd.Timestamp(start)) &
        (dates <= pd.Timestamp(end))
    ]

    months = dates.dt.to_period("M").unique()
    return sorted([m.to_timestamp() for m in months])


def training_rows(ds, month_start):
    train = ds[ds["date"] < month_start]

    if len(train) == 0:
        return train

    # Pastram doar randurile a caror tinta e cunoscuta inainte de luna prezisa
    # (target_end < month_start). Cu tinta pe o zi se scoate ultima zi, cu tinta
    # pe 5 zile de la open t+1 se scot ultimele 6 zile. Altfel modelul ar invata
    # din preturi pe care, in realitate, inca nu le cunoaste
    train = train[train["target_end"] < month_start]
    train = train.dropna(subset=["target"])

    return train


def walk_forward(ds, model_name, feature_cols, params,
                 start, end, retrain_every=1, seed=None,
                 min_train_rows=5000, verbose=True):

    months = month_starts(ds["date"], start, end)

    predictions = []
    model = None
    trained_on = None

    for i, month_start in enumerate(months):

        # Antrenam modelul daca este prima luna
        # sau daca a trecut perioada de retraining
        if model is None or i % retrain_every == 0:

            train = training_rows(ds, month_start)

            if len(train) < min_train_rows:
                continue

            model = create_model(
                model_name, feature_cols, params, seed=seed
            )

            model.fit(train)
            trained_on = train["date"].max()

        # Selectam datele pentru luna curenta
        next_month = month_start + pd.offsets.MonthBegin(1)

        month_data = ds[
            (ds["date"] >= month_start) &
            (ds["date"] < next_month) &
            (ds["date"] <= pd.Timestamp(end))
        ]

        if len(month_data) == 0:
            continue

        # Facem predictiile
        result = month_data[["date", "ticker", "target", "split"]].copy()

        result["pred"] = model.predict(month_data)
        result["train_end"] = trained_on

        predictions.append(result)

        if verbose:
            print(
                f"  {month_start:%Y-%m}: "
                f"antrenat pana la {trained_on:%Y-%m-%d}, "
                f"{len(month_data)} predictii"
            )

    if len(predictions) == 0:
        raise ValueError("Nicio luna de prezis. Verifica start/end si datele.")

    return pd.concat(predictions, ignore_index=True)


def monthly_metrics(preds):
    results = []

    for month, data in preds.groupby(preds["date"].dt.to_period("M")):
        row = {"month": str(month)}
        row.update(metrics(data))
        results.append(row)

    return pd.DataFrame(results)


def summary_by_split(preds):
    results = []

    # Rezultatele pentru toata perioada
    results.append({
        "period": "toata perioada",
        **metrics(preds)
    })

    # Rezultatele pentru fiecare split
    for name, data in preds.groupby("split"):
        results.append({
            "period": name,
            **metrics(data)
        })

    return pd.DataFrame(results)
