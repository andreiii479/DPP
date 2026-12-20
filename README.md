# Proiect DPP - Predictii pentru actiuni de la bursa din Varsovia

**GitHub:** https://github.com/andreiii479/DPP

**Echipa:** Popa Marian Eduard, Popescu Adrian Alin, Gînju Andrei

## Descriere

Aplicatia prezice ce actiuni de la bursa din Varsovia vor merge mai bine decat media pietei in urmatoarele 5 zile si arata rezultatele intr-un dashboard.

Folosim istoricul zilnic a 65 de actiuni. Pe baza lui antrenam si comparam mai multe modele: Ridge, LightGBM si trei retele neuronale (MLP, GRU si CNN). Modelele sunt testate in ordine cronologica, fara sa foloseasca date din viitor.

Cu predictiile simulam o strategie care detine 10 actiuni dintre cele mai bine clasate. O comparam, dupa costurile de tranzactionare, cu indicele WIG20 si cu un portofoliu format din toate actiunile, in parti egale.

In dashboard se pot vedea:
* comparatia dintre modele
* cat de bune au fost predictiile in timp
* rezultatele strategiei simulate
* clasamentul actiunilor pentru ultima zi din date

Aplicatia nu tranzactioneaza cu bani reali. Pe perioada de test (2025-2026), modelele au gasit un semnal real, dar mic, care nu bate constant piata dupa costuri.

## Limbaje si tehnologii

* **Limbaj:** Python
* **Date:** pandas, NumPy (date istorice de la Stooq)
* **Modele:** scikit-learn, LightGBM, PyTorch
* **Interfata:** Streamlit

## Instructiuni de rulare

Testat cu Python 3.13. Comenzile se ruleaza din folderul `DPP/`.

```bash
pip install -r requirements.txt
```

**Varianta rapida, cu rezultatele deja calculate (toate cele 5 modele):** descarcati `dashboard_results.zip` de pe [Google Drive](https://drive.google.com/drive/folders/1Rl-MIwIconEb31NeFEKpV8ceNEts8u3p?usp=sharing) si dezarhivati-l in `DPP/`, astfel incat sa apara folderul `output/`. Apoi:

```bash
streamlit run frontend/page.py
```

**Varianta completa, cu antrenarea modelelor (~3 minute):**

```bash
python -m wigpred run --name dashboard
streamlit run frontend/page.py
```

Comanda `run` sterge si reface folderul `output/`. Dupa ea, graficele contin Ridge si LightGBM. Retelele neuronale se adauga separat (`gru`, `cnn` sau `mlp`; pana la ~15 minute fiecare):

```bash
python -m wigpred walkforward --model gru
python -m wigpred backtest --model gru
```

Arhiva contine datele zilnice folosite de modele. Datele pe ora si la 5 minute, pe care modelele nu le folosesc, sunt doar pe GitHub.

## Contributii individuale

### Gînju Andrei - date si retele neuronale

Ce am facut:
* am pregatit datele: 65 de actiuni de la bursa din Varsovia, plus indici, dobanzi, curs valutar si futures
* am scris `market_data.py`, prin care tot proiectul citeste datele dupa aceleasi reguli (ce actiuni putem cumpara, la ce pret, ce perioade folosim)
* am adaugat trei retele neuronale (MLP, GRU si CNN) si le-am comparat cu celelalte modele
* am facut ca dashboard-ul sa afiseze automat toate modelele care au rezultate
* am rulat toate modelele pe perioada de test (2025-2026), o singura data, la final

Dificultati:
* datele brute aveau peste 1.5 GB -> am scris un script care pastreaza doar ce ne trebuie
* o actiune foarte ieftina (BDF) avea miscari de pret suspecte -> am scos-o din date
* retelele se antrenau greu -> le reantrenam o data pe an, nu in fiecare luna
* rezultatele se schimbau la fiecare antrenare -> folosim media a 3 retele

### Popa Marian Eduard - backend

Ce am facut:
* am pregatit datele pentru model: ce vrem sa prezicem si din ce informatii
* am antrenat si comparat mai multe modele (Ridge, LightGBM si doua modele simple de referinta)
* am testat modelele luna de luna, ca in realitate, fara sa folosim date din viitor
* am simulat o strategie: cumparam cele mai bune 10 actiuni si comparam cu piata
* am salvat rezultatele intr-un format pe care il citeste dashboard-ul

Dificultati:
* nu puteam descarca automat datele -> am folosit o arhiva cu tot istoricul
* costurile de tranzactionare mancau tot castigul -> am schimbat mai rar actiunile din portofoliu

### Popescu Adrian Alin - frontend

Ce am facut:
* am facut interfata grafica in Streamlit: cele 4 pagini din dashboard si meniul
* am implementat cateva joculete, pentru cei care se plictisesc cand vad numere:
  * Cookies (cookie clicker)
  * Numdle (Wordle, dar cu numere)
  * Python (Snake, doar ca - python - :D)

Dificultati:
* preturile din Cookies trebuiau sa fie corecte pentru jucator -> fiecare cumparare creste pretul cu 15%
* in Numdle, verificarea cifrelor care se repeta -> cautam intai cifrele de pe pozitia corecta, apoi pe cele aflate in alta parte, fara sa numaram o cifra de doua ori
* logica sarpelui -> la fiecare pas adaugam un cap nou si stergem coada, iar cand mananca un mar coada ramane
* afisarea jocului Python -> desenam tabla din emoji si o actualizam automat de 5 ori pe secunda
