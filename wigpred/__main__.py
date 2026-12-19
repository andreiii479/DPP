"""Linia de comanda a partii de backend. Se ruleaza din radacina proiectului:

    python -m wigpred features             # tinta + variabile -> output/dataset.parquet
    python -m wigpred compare              # antrenare pe "train", evaluare pe "validation"
    python -m wigpred compare --on test    # evaluare pe "test" (doar la final!)
    python -m wigpred walkforward          # reantrenare lunara -> predictii + IC pe fiecare luna
    python -m wigpred backtest             # top N actiuni pe zi vs equal-weight vs WIG20
    (walkforward si backtest accepta --model ridge|lightgbm si --include-test)

Perioadele train / validation / test sunt cele din market_data.SPLITS.
"""
import argparse
from pathlib import Path

import pandas as pd
import yaml

import market_data as md
from wigpred import backtest as bt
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
    ds = build_dataset(panel, bench, cfg["features"], cfg["data"]["use_tradable"])
    out = Path(cfg["output_dir"]) / "dataset.parquet"
    ds.to_parquet(out, index=False)
    print(f"[features] {ds['ticker'].nunique()} actiuni, {len(ds)} randuri, "
          f"{ds['date'].min().date()} -> {ds['date'].max().date()}")
    print(f"[features] pe perioade: {ds['split'].value_counts().to_dict()}")
    print(f"[features] variabile: {feature_columns(ds)}")
    print(f"[features] salvat in {out}")


def cmd_compare(cfg: dict, on: str) -> None:
    path = Path(cfg["output_dir"]) / "dataset.parquet"
    if not path.exists():
        raise SystemExit("Lipseste output/dataset.parquet. Ruleaza intai: python -m wigpred features")
    ds = pd.read_parquet(path).dropna(subset=["target"])
    cols = feature_columns(ds)
    train, evald = ds[ds["split"] == "train"], ds[ds["split"] == on]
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

    for name in models:
        path = out / f"wf_{name}_predictions.parquet"
        if not path.exists():
            raise SystemExit(f"Lipseste {path}. Ruleaza intai: python -m wigpred walkforward --model {name}")
        preds = pd.read_parquet(path)
        daily = bt.run_backtest(preds, panel, bench, b["top_n"], b["cost_bps"])
        daily.to_csv(out / f"backtest_{name}_daily.csv")
        bt.equity_curves(daily).to_csv(out / f"backtest_{name}_equity.csv")
        summ = bt.summary(daily, rf)
        summ.to_csv(out / f"backtest_{name}_summary.csv", index=False)
        print(f"[backtest] {name}: top {b['top_n']}, cost {b['cost_bps']} bps, "
              f"{daily.index.min():%Y-%m-%d} -> {daily.index.max():%Y-%m-%d}")
        for _, r in summ.iterrows():
            print(f"  {r['portfolio']:15s} total={r['total_return']:+8.1%}  anual={r['cagr']:+6.1%}  "
                  f"vol={r['volatility']:5.1%}  Sharpe={r['sharpe']:+.2f}  max_drawdown={r['max_drawdown']:+.1%}")
        print(f"  in medie se schimba {daily['turnover'].mean() / 2:.0%} din portofoliu in fiecare zi")
        print(f"[backtest] salvat: backtest_{name}_daily.csv, backtest_{name}_equity.csv, backtest_{name}_summary.csv")


def main():
    p = argparse.ArgumentParser(prog="python -m wigpred")
    p.add_argument("command", choices=["features", "compare", "walkforward", "backtest"])
    p.add_argument("--on", default="validation", choices=["validation", "test"])
    p.add_argument("--model", choices=list(REGISTRY), help="un singur model (implicit: cele din config)")
    p.add_argument("--include-test", action="store_true", help="walk-forward si pe perioada de test")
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
    else:
        cmd_backtest(cfg, models)


if __name__ == "__main__":
    main()
