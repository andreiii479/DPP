# Backend: tinta, variabile, modele, evaluare

Pachetul `wigpred/` foloseste datele incarcate cu `market_data.py` si calculeaza tinta,
variabilele de intrare, antreneaza modelele si le compara pe perioadele din `market_data.SPLITS`.

## Instalare

    pip install pandas numpy pyarrow pyyaml scikit-learn lightgbm joblib pytest

## Rulare (din radacina proiectului, unde e market_data.py)

    python -m wigpred features             # tinta + variabile -> output/dataset.parquet
    python -m wigpred compare              # antrenare pe train, evaluare pe validation
    python -m wigpred compare --on test    # evaluare pe test (doar la final)
    python -m pytest tests                 # verificari pe date sintetice

Parametrii sunt in `config/wigpred.yaml`.

## Ce face

- **Universul de actiuni**: `data/universe.csv`, filtrat in fiecare zi cu `market_data.tradable()`
  (actiunea a tranzactionat in cel putin 55 din ultimele 60 de sedinte, rulaj median >= 1 mil. PLN).
- **Tinta**: randamentul logaritmic de maine minus media actiunilor din aceeasi zi (randament in exces).
  Daca actiunea nu tranzactioneaza in ziua urmatoare de bursa, tinta ramane goala.
- **Variabile** (doar date pana in ziua t): randamente pe 1/5/20 zile, volatilitate pe 20 de zile,
  volum relativ, distanta fata de mediile mobile pe 20/50 de zile, randamentul WIG20.
- **Modele** cu interfata comuna `fit / predict / save / load` (pattern Strategy):
  zero, momentum (referinte), Ridge, LightGBM.
- **Metrici**: IC (Spearman pe zi), acuratetea directiei, MAE, RMSE.

## Structura

    wigpred/
      features.py        tinta si variabilele, calculate din market_data.Panel
      evaluate.py        metricile
      models/base.py     interfata comuna a modelelor
      models/models.py   zero, momentum, Ridge, LightGBM
      __main__.py        linia de comanda
    config/wigpred.yaml  parametrii
    tests/test_wigpred.py

## Ce urmeaza

- Validare walk-forward lunara in interiorul perioadei de antrenare
- Backtest top 10 cu `market_data.next_open()`, comparat cu `benchmark_returns()` si `risk_free()`
