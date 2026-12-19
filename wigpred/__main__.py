"""Linia de comanda a partii de backend. Se ruleaza din radacina proiectului:

    python -m wigpred features             # tinta + variabile -> output/dataset.parquet
    python -m wigpred compare              # antrenare pe "train", evaluare pe "validation"
    python -m wigpred compare --on test    # evaluare pe "test" (doar la final!)
    python -m wigpred walkforward          # reantrenare lunara -> predictii + IC pe fiecare luna
    python -m wigpred backtest             # top N actiuni pe zi vs equal-weight vs WIG20
    python -m wigpred predict              # clasamentul actiunilor pentru ultima zi din date
    python -m wigpred run --name proba     # toate de mai sus + salvarea experimentului in experiments/
    (walkforward, backtest si run accepta --model ridge|lightgbm si --include-test)

Perioadele train / validation / test sunt cele din market_data.SPLITS.
"""
import argparse
import shutil
import sys
from pathlib import Path

import pandas as pd
import yaml

import market_data as md
from wigpred import backtest as bt
from wigpred.experiment import finish_experiment, start_experiment
from wigpred.predict import latest_predictions
from wigpred.evaluate import metrics
from wigpred.features import build_dataset, feature_columns
from wigpred.models.models import REGISTRY, available_models, create_model
from wigpred.walkforward import monthly_metrics, summary_by_split, walk_forward


def load_config(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    Path(cfg["output_dir"]).mkdir(parents=True, exist_ok=True)
    return cfg


def cmd_features(cfg: dict) -> None:
    panel = md.load_stocks()
    bench = md.load_index(cfg["data"]["benchmark"])["close"]
    ds = build_dataset(panel, bench, cfg["features"], cfg["data"]["use_tradable"], cfg["target"])
    out = Path(cfg["output_dir"]) / "dataset.parquet"
    ds.to_parquet(out, index=False)
    print(f"[features] {ds['ticker'].nunique()} actiuni, {len(ds)} randuri, "
          f"{ds['date'].min().date()} -> {ds['date'].max().date()}")
    print(f"[features] pe perioade: {ds['split'].value_counts().to_dict()}")
    print(f"[features] tinta: {cfg['target']['type']}, {cfg['target']['horizon']} zile")
    print(f"[features] variabile: {feature_columns(ds)}")
    print(f"[features] salvat in {out}")


def cmd_compare(cfg: dict, on: str) -> None:
    path = Path(cfg["output_dir"]) / "dataset.parquet"
    if not path.exists():
        raise SystemExit("Lipseste output/dataset.parquet. Ruleaza intai: python -m wigpred features")
    ds = pd.read_parquet(path).dropna(subset=["target"])
    cols = feature_columns(ds)
    # la antrenare folosim doar tintele cunoscute inainte de perioada evaluata
    eval_start = pd.Timestamp(md.SPLITS[on][0])
    train = ds[(ds["split"] == "train") & (ds["target_end"] < eval_start)]
    evald = ds[ds["split"] == on]
    print(f"[compare] antrenare: {len(train)} randuri | evaluare pe '{on}': {len(evald)} randuri")

    rows = []
    for name in available_models():
        params = cfg["model"]["params"].get(name, {})
        model = create_model(name, cols, params, seed=cfg["seed"]).fit(train)
        m = metrics(evald.assign(pred=model.predict(evald)))
        rows.append({"model": name, **m})
        print(f"  {name:9s} IC={m['ic_mean']:+.4f} (t={m['ic_t']:+.2f})  directie={m['direction']:.3f}  "
              f"MAE={m['mae']:.5f}  RMSE={m['rmse']:.5f}")

    out = Path(cfg["output_dir"]) / f"compare_{on}.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"[compare] salvat in {out}")


def load_dataset(cfg: dict) -> pd.DataFrame:
    path = Path(cfg["output_dir"]) / "dataset.parquet"
    if not path.exists():
        raise SystemExit("Lipseste output/dataset.parquet. Ruleaza intai: python -m wigpred features")
    return pd.read_parquet(path)


def wf_end(cfg: dict, include_test: bool) -> str:
    if include_test:
        return md.SPLITS["test"][1]
    return cfg["walk_forward"]["end"] or md.SPLITS["validation"][1]


def cmd_walkforward(cfg: dict, models: list[str], include_test: bool) -> None:
    ds = load_dataset(cfg)
    cols = feature_columns(ds)
    wf = cfg["walk_forward"]
    end = wf_end(cfg, include_test)
    out = Path(cfg["output_dir"])
    for name in models:
        every = wf.get("retrain_every_for", {}).get(name, wf["retrain_every"])
        print(f"[walkforward] {name}: {wf['start']} -> {end}, reantrenare la {every} luni")
        preds = walk_forward(ds, name, cols, cfg["model"]["params"].get(name, {}),
                             wf["start"], end, every, seed=cfg["seed"], verbose=False)
        preds.to_parquet(out / f"wf_{name}_predictions.parquet", index=False)
        monthly = monthly_metrics(preds)
        monthly.to_csv(out / f"wf_{name}_monthly.csv", index=False)
        summ = summary_by_split(preds)
        summ.to_csv(out / f"wf_{name}_summary.csv", index=False)
        for _, r in summ.iterrows():
            print(f"  {r['period']:15s} IC={r['ic_mean']:+.4f} (t={r['ic_t']:+.2f})  "
                  f"directie={r['direction']:.3f}")
        print(f"  luni cu IC pozitiv: {(monthly['ic_mean'] > 0).mean():.0%} din {len(monthly)}")
        print(f"[walkforward] salvat: wf_{name}_predictions.parquet, wf_{name}_monthly.csv, wf_{name}_summary.csv")


def cmd_backtest(cfg: dict, models: list[str]) -> None:
    out = Path(cfg["output_dir"])
    b = cfg["backtest"]
    panel = md.load_stocks()
    try:
        bench = md.benchmark_returns(b["benchmark"])
    except FileNotFoundError:
        print(f"[backtest] nu gasesc indicele '{b['benchmark']}', folosesc wig20")
        bench = md.benchmark_returns("wig20")
    try:
        rf = md.risk_free()
    except FileNotFoundError:
        print("[backtest] nu gasesc data/rates/wibor3m.csv, Sharpe fara randamentul fara risc")
        rf = None

    costs = b["cost_bps"] if isinstance(b["cost_bps"], list) else [b["cost_bps"]]
    hold_rank = b.get("hold_rank") or b["top_n"]

    for name in models:
        path = out / f"wf_{name}_predictions.parquet"
        if not path.exists():
            raise SystemExit(f"Lipseste {path}. Ruleaza intai: python -m wigpred walkforward --model {name}")
        preds = pd.read_parquet(path)
        print(f"[backtest] {name}: cumparam top {b['top_n']}, pastram cat timp e in top {hold_rank}")

        summaries = []
        for cost in costs:
            daily = bt.run_backtest(preds, panel, bench, b["top_n"], cost, hold_rank)
            daily.to_csv(out / f"backtest_{name}_{cost}bps_daily.csv")
            bt.equity_curves(daily).to_csv(out / f"backtest_{name}_{cost}bps_equity.csv")
            summ = bt.summary_by_period(daily, rf).assign(cost_bps=cost)
            summaries.append(summ)

            print(f"  cost {cost} bps, {daily.index.min():%Y-%m-%d} -> {daily.index.max():%Y-%m-%d}, "
                  f"se schimba in medie {daily['turnover'].mean() / 2:.0%} din portofoliu pe zi")
            for period, part in summ.groupby("period", sort=False):
                cells = []
                for _, r in part.iterrows():
                    if r["portfolio"] == "strategy_gross":
                        continue
                    cells.append(f"{r['portfolio']} {r['cagr']:+6.1%} (Sharpe {r['sharpe']:+.2f})")
                print(f"    {period:15s} " + " | ".join(cells))

        pd.concat(summaries, ignore_index=True).to_csv(out / f"backtest_{name}_summary.csv", index=False)
        print(f"[backtest] salvat: backtest_{name}_<cost>bps_daily.csv, backtest_{name}_<cost>bps_equity.csv, "
              f"backtest_{name}_summary.csv")


def cmd_predict(cfg: dict) -> None:
    ds = load_dataset(cfg)
    name = cfg["predict"]["model"]
    result = latest_predictions(ds, name, cfg["model"]["params"].get(name, {}), seed=cfg["seed"])
    out = Path(cfg["output_dir"]) / "latest_predictions.csv"
    result.to_csv(out, index=False)
    day = result["date"].iloc[0]
    print(f"[predict] {name}: {len(result)} actiuni pentru {day:%Y-%m-%d}, "
          f"antrenat pe tintele cunoscute pana la {result['trained_until'].iloc[0]:%Y-%m-%d}")
    print("  primele 10: " + ", ".join(result["ticker"].head(10)))
    print(f"[predict] salvat in {out}")


def cmd_run(cfg: dict, models: list[str], include_test: bool, name: str) -> None:
    out = Path(cfg["output_dir"])
    # pornim de la un folder output/ gol, ca experimentul sa contina doar rezultatele de acum
    for path in out.glob("*"):
        if path.is_file():
            path.unlink()
        elif path.is_dir():
            shutil.rmtree(path)

    folder, info = start_experiment(cfg, name, "python -m wigpred " + " ".join(sys.argv[1:]))
    print(f"[run] experiment: {folder}")

    cmd_features(cfg)
    cmd_compare(cfg, "validation")
    cmd_walkforward(cfg, models, include_test)
    cmd_backtest(cfg, models)
    cmd_predict(cfg)

    target = f"{cfg['target']['type']}_{cfg['target']['horizon']}d"
    finish_experiment(folder, info, out, extra={"models": models, "include_test": include_test,
                                                "target": target})
    print(f"[run] rezultatele sunt in {out}/ si salvate in {folder}/")
    print("[run] comparatia tuturor rularilor: experiments/index.csv")


def main():
    p = argparse.ArgumentParser(prog="python -m wigpred")
    p.add_argument("command", choices=["features", "compare", "walkforward", "backtest", "predict", "run"])
    p.add_argument("--on", default="validation", choices=["validation", "test"])
    p.add_argument("--model", choices=list(REGISTRY), help="un singur model (implicit: cele din config)")
    p.add_argument("--include-test", action="store_true", help="walk-forward si pe perioada de test")
    p.add_argument("--name", default="rulare", help="numele experimentului (pentru run)")
    p.add_argument("--config", default="config/wigpred.yaml")
    args = p.parse_args()

    cfg = load_config(args.config)
    models = [args.model] if args.model else cfg["walk_forward"]["models"]
    if args.command == "features":
        cmd_features(cfg)
    elif args.command == "compare":
        cmd_compare(cfg, args.on)
    elif args.command == "walkforward":
        cmd_walkforward(cfg, models, args.include_test)
    elif args.command == "backtest":
        cmd_backtest(cfg, models)
    elif args.command == "predict":
        cmd_predict(cfg)
    else:
        cmd_run(cfg, models, args.include_test, args.name)


if __name__ == "__main__":
    main()
