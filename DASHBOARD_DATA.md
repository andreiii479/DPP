# Datele pentru dashboard

Backend-ul salvează rezultatele în folderul `output/`. Dashboard-ul doar citește aceste fișiere. Nu antrenează modele și nu face calcule complicate.

Pentru a genera fișierele, trebuie să rulăm comanda din folderul principal al proiectului:

```bash
python -m wigpred run --name dashboard
```

Comanda durează aproximativ 2 minute.

În numele fișierelor, `<model>` poate fi `ridge` sau `lightgbm`, iar `<cost>` poate fi `10` sau `20` bps.

Randamentele sunt scrise în zecimale. De exemplu, `0.012` înseamnă +1.2%.

## Pagina 1: Comparația modelelor

**`output/compare_validation.csv`**

Acest fișier arată rezultatele modelelor care au fost antrenate pe train și testate pe validation.

| Coloană | Ce reprezintă |
|---|---|
| `model` | Numele modelului: zero, momentum, ridge sau lightgbm |
| `ic_mean` | Media valorilor IC. Arată cât de apropiate sunt predicțiile de rezultatele reale. Este gol pentru `zero` |
| `ic_t` | Valoarea t pentru IC. Dacă este peste 2, rezultatul poate fi considerat un semnal bun |
| `direction` | Procentul predicțiilor care au indicat direcția corectă |
| `mae`, `rmse` | Arată cât de mari sunt greșelile modelului |
| `days`, `rows` | Numărul de zile și de rânduri analizate |

**`output/wf_<model>_summary.csv`**

Acest fișier conține rezultate asemănătoare, dar pentru testarea walk-forward. Coloana `period` arată perioada analizată: `toata perioada`, `train`, `validation` sau `test`. Perioada `test` apare doar la rularea finală.

## Pagina 2: IC în timp

**`output/wf_<model>_monthly.csv`**

Aici sunt salvate rezultatele pentru fiecare lună din perioada 2015–2024.

| Coloană | Ce reprezintă |
|---|---|
| `month` | Luna analizată, de exemplu `2023-04` |
| `ic_mean`, `ic_t`, `direction`, `mae`, `rmse`, `days`, `rows` | Rezultatele pentru luna respectivă |

Graficul va arăta cum se schimbă valoarea `ic_mean` de la o lună la alta. Pe axa X vor fi lunile, iar pe axa Y valoarea IC. Fiecare model va avea o linie separată.

## Pagina 3: Backtest

**`output/backtest_<model>_<cost>bps_equity.csv`**

Fișierul arată cum se schimbă valoarea portofoliilor în timp. Toate pornesc de la valoarea 1.

| Coloană | Ce reprezintă |
|---|---|
| `date` | Data |
| `strategy` | Strategia care alege primele 10 acțiuni și le păstrează cât timp sunt în top 20, după costuri |
| `equal_weight` | Portofoliu în care toate acțiunile au aceeași pondere |
| `benchmark` | Indicele WIG20 cu dividende |

În grafic vor apărea cele trei portofolii. De exemplu, valoarea 1.5 înseamnă că portofoliul a crescut cu 50%.

**`output/backtest_<model>_summary.csv`**

Acest fișier conține rezultatele principale ale backtest-ului.

| Coloană | Ce reprezintă |
|---|---|
| `period` | Perioada analizată: `toata perioada`, `train`, `validation` sau `test` |
| `portfolio` | Tipul portofoliului: `strategy`, `strategy_gross`, `equal_weight` sau `benchmark` |
| `cost_bps` | Costul folosit, 10 sau 20 |
| `total_return` | Câștigul total. De exemplu, 3.2 înseamnă +320% |
| `cagr` | Randamentul mediu pe an |
| `volatility` | Cât de mult variază randamentele |
| `sharpe` | Arată câștigul în comparație cu riscul, peste dobânda WIBOR |
| `max_drawdown` | Cea mai mare scădere a portofoliului față de un maxim |
| `days` | Numărul de zile analizate |
| `avg_daily_turnover` | Arată cât se schimbă portofoliul într-o zi. Este disponibil doar pentru `strategy` |

**`output/backtest_<model>_<cost>bps_daily.csv`**

Acest fișier conține randamentele pentru fiecare zi. Îl putem folosi dacă vrem să vedem mai multe detalii.

Coloanele sunt `date`, `strategy`, `strategy_gross`, `turnover`, `equal_weight` și `benchmark`.

## Pagina 4: Predicții pentru acțiuni

**`output/latest_predictions.csv`**

Fișierul conține clasamentul acțiunilor pentru ultima zi din setul de date.

| Coloană | Ce reprezintă |
|---|---|
| `date` | Ultima zi disponibilă |
| `ticker` | Simbolul acțiunii |
| `pred` | Randamentul prezis pentru următoarele 5 zile, comparat cu media pieței |
| `rank` | Locul acțiunii în clasament. Locul 1 este cel mai bun |
| `close` | Prețul de închidere |
| `model`, `trained_until` | Modelul folosit și ultima zi de antrenare |

**`output/wf_<model>_predictions.parquet`**

Acest fișier conține predicțiile mai vechi, din perioada 2015–2024. Este folosit pentru graficul în care comparăm ce a prezis modelul cu ce s-a întâmplat în realitate pentru o acțiune.

| Coloană | Ce reprezintă |
|---|---|
| `date`, `ticker` | Data și acțiunea |
| `pred` | Ce a prezis modelul |
| `target` | Rezultatul real, dacă este cunoscut |
| `split` | Setul de date: `train`, `validation` sau `test` |
| `train_end` | Ultima zi folosită la antrenarea modelului |

Pentru a lua prețurile unei acțiuni, folosim datele colegului:

```python
market_data.load_stock("pko")
```

Aceste date conțin coloanele `open`, `high`, `low`, `close` și `volume`.

## Opțional: Istoricul rulărilor

**`experiments/index.csv`**

Acest fișier păstrează informații despre fiecare rulare, model și cost.

Conține coloanele:

`experiment`, `created`, `git_commit`, `target`, `model`, `cost_bps`, `ic_validation`, `cagr_validation`, `sharpe_validation`, `cagr_equal_weight`, `include_test`.

Fiecare rulare are un folder separat în `experiments/`. În el se găsesc fișierele `config.yaml`, `info.json` și folderul `results/`.

## Exemplu de citire în Streamlit

```python
import pandas as pd
import streamlit as st

model = st.selectbox("Model", ["lightgbm", "ridge"])
cost = st.radio("Cost pe tranzactie (bps)", [10, 20], horizontal=True)

equity = pd.read_csv(
    f"output/backtest_{model}_{cost}bps_equity.csv",
    index_col="date",
    parse_dates=True
)
st.line_chart(equity)

monthly = pd.read_csv(f"output/wf_{model}_monthly.csv")
st.line_chart(monthly.set_index("month")["ic_mean"])

st.dataframe(pd.read_csv("output/latest_predictions.csv").head(10))
```