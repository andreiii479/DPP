# Backend: target, variabile, modele și evaluare

Folderul `wigpred/` folosește datele încărcate prin `market_data.py`. Acesta se ocupă de calcularea target-ului, pregătirea variabilelor, antrenarea modelelor și compararea rezultatelor pe perioadele definite în `market_data.SPLITS`.

## Instalare

Pentru funcționarea proiectului trebuie instalate următoarele biblioteci:

```bash
pip install pandas numpy pyarrow pyyaml scikit-learn lightgbm joblib pytest
```

## Cum se rulează proiectul

Comenzile se execută din folderul principal al proiectului, acolo unde se află fișierul `market_data.py`.

```bash
python -m wigpred features
```
Calculează target-ul și variabilele și salvează rezultatul în `output/dataset.parquet`.

```bash
python -m wigpred compare
```
Antrenează modelele pe datele de train și verifică rezultatele pe validation.

```bash
python -m wigpred compare --on test
```
Rulează evaluarea pe setul de test, care este folosit doar la final.

```bash
python -m wigpred walkforward
```
Rulează metoda walk-forward, cu reantrenare în fiecare lună, începând din 2015 până la sfârșitul perioadei de validation.

```bash
python -m wigpred backtest
```
Testează strategia cu primele 10 acțiuni din fiecare zi și compară rezultatele cu equal-weight și WIG20.

```bash
python -m wigpred walkforward --model lightgbm --include-test
```
Rulează walk-forward folosind modelul LightGBM și include și perioada de test la final.

```bash
python -m pytest tests
```
Rulează testele proiectului folosind date generate artificial.

Parametrii folosiți de modele și de restul funcțiilor se găsesc în `config/wigpred.yaml`.

## Ce face proiectul

- **Alegerea acțiunilor:** Proiectul folosește lista din `data/universe.csv`. În fiecare zi sunt păstrate doar acțiunile care trec filtrul `market_data.tradable()`. Pentru a fi selectată, o acțiune trebuie să fi fost tranzacționată în cel puțin 55 din ultimele 60 de zile și să aibă un rulaj median de cel puțin 1 milion PLN.

- **Target-ul:** Reprezintă randamentul logaritmic din ziua următoare, din care se scade randamentul mediu al tuturor acțiunilor din aceeași zi. Astfel, modelul încearcă să prezică performanța unei acțiuni în comparație cu restul pieței. Dacă o acțiune nu este tranzacționată în următoarea zi, target-ul rămâne gol.

- **Variabilele de intrare:** Sunt calculate folosind doar informațiile disponibile până în ziua curentă. Printre acestea se află randamentele pe 1, 5 și 20 de zile, volatilitatea pe 20 de zile, volumul relativ, distanța față de mediile mobile pe 20 și 50 de zile și randamentul indicelui WIG20.

- **Modelele:** Toate modelele folosesc aceleași funcții principale: `fit`, `predict`, `save` și `load`. Am folosit mai multe variante pentru comparație: zero, momentum, Ridge și LightGBM. Acestea sunt organizate folosind pattern-ul Strategy.

- **Metricile:** Pentru evaluarea modelelor sunt folosite IC (corelația Spearman calculată zilnic), acuratețea direcției, MAE și RMSE.

- **Walk-forward:** Modelul este antrenat din nou în fiecare lună, folosind datele disponibile înainte de luna care trebuie prezisă. Ultima zi din setul de antrenare este eliminată pentru a evita folosirea unui target care se referă la perioada de predicție. După antrenare, modelul face predicții pentru luna respectivă. La final sunt salvate predicțiile, rezultatele lunare și un rezumat pentru fiecare perioadă. În mod normal, procesul se oprește la sfârșitul perioadei de validation.

- **Backtest:** Strategia folosește semnalul calculat la închiderea zilei t. Acțiunile sunt cumpărate la deschiderea zilei t+1 și vândute la deschiderea zilei t+2, folosind funcția `next_open`. În fiecare zi sunt alese cele mai bune 10 acțiuni, iar capitalul este împărțit în mod egal între ele. Sunt luate în calcul și costurile tranzacțiilor. Rezultatele sunt comparate cu o strategie equal-weight și cu indicele WIG20. Pentru evaluare sunt calculate și Sharpe Ratio, folosind rata fără risc (`risk_free`), și Maximum Drawdown.

## Fișierele salvate în output/

Rezultatele sunt salvate în folderul `output/` și pot fi folosite ulterior pentru dashboard.

| Fișier | Ce conține |
|---|---|
| `wf_<model>_predictions.parquet` | Predicțiile modelului, target-ul, ticker-ul, data, split-ul și ultima dată folosită la antrenare. |
| `wf_<model>_monthly.csv` | Metricile calculate pentru fiecare lună: IC, IC t-statistic, direction, MAE, RMSE, days și rows. |
| `wf_<model>_summary.csv` | Rezultatele generale și rezultatele separate pentru train, validation și test. |
| `backtest_<model>_daily.csv` | Randamentele zilnice ale strategiei, turnover-ul, equal-weight și benchmark. |
| `backtest_<model>_equity.csv` | Evoluția valorii portofoliilor, pornind de la valoarea 1. |
| `backtest_<model>_summary.csv` | Rezultatele finale pentru fiecare portofoliu: total return, CAGR, volatility, Sharpe, maximum drawdown și numărul de zile. |

## Structura proiectului

```text
wigpred/
    features.py        # Calcularea target-ului si a variabilelor
    evaluate.py        # Calcularea metricilor
    walkforward.py     # Validarea lunara a modelelor
    backtest.py        # Testarea strategiei de investitii
    models/
        base.py        # Interfata comuna pentru modele
        models.py      # Modelele folosite: zero, momentum, Ridge, LightGBM
    __main__.py        # Comenzile pentru rularea proiectului

config/
    wigpred.yaml       # Parametrii proiectului

tests/
    test_wigpred.py
    test_walkforward_backtest.py
```

## Ce se poate îmbunătăți în continuare

Pe viitor, proiectul poate fi dezvoltat prin câteva modificări:

- Salvarea fiecărui experiment într-un folder separat, împreună cu configurația, seed-ul și rezultatele obținute.
- Adăugarea unor variabile noi folosind datele din `data/indicators/`, `futures/` și `fx/`.
- Încercarea unor metode prin care pot fi reduse costurile tranzacțiilor, de exemplu prin rebalansarea portofoliului mai rar sau prin păstrarea acțiunilor care rămân în top.
```