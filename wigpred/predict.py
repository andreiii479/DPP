# Generam predictiile pentru ultima zi din date.
# Rezultatele sunt folosite pentru clasamentul din dashboard.

import pandas as pd

from wigpred.features import feature_columns
from wigpred.models.models import create_model


def latest_predictions(ds, model_name, params, seed=None):

    # Gasim ultima zi disponibila in setul de date
    last_day = ds["date"].max()

    # Pastram doar randurile pentru care target-ul este deja cunoscut
    train = ds[ds["target_end"] <= last_day]

    train = train.dropna(subset=["target"])

    # Cream si antrenam modelul
    columns = feature_columns(ds)

    model = create_model(
        model_name,
        columns,
        params,
        seed=seed
    )

    model.fit(train)

    # Selectam datele pentru ultima zi
    today = ds[ds["date"] == last_day].copy()

    # Facem predictiile
    today["pred"] = model.predict(today)

    # Ordonam actiunile in functie de predictii
    today["rank"] = today["pred"].rank(
        ascending=False,
        method="first"
    ).astype(int)

    # Pastram coloanele necesare pentru dashboard
    result = today[
        ["date", "ticker", "pred", "rank", "close"]
    ].copy()

    # Adaugam informatii despre model si antrenare
    result["model"] = model_name
    result["trained_until"] = train["date"].max()

    # Returnam actiunile ordonate dupa pozitia lor
    return result.sort_values(
        "rank"
    ).reset_index(drop=True)