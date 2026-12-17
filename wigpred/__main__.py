import argparse
from pathlib import Path

import pandas as pd
import yaml

import market_data as md
from wigpred.evaluate import metrics
from wigpred.features import build_dataset, feature_columns
from wigpred.models.models import REGISTRY, create_model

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
    for name in REGISTRY:
        params = cfg["model"]["params"].get(name, {})
        model = create_model(name, cols, params, seed=cfg["seed"]).fit(train)
        m = metrics(evald.assign(pred=model.predict(evald)))
        rows.append({"model": name, **m})
        print(f"  {name:9s} IC={m['ic_mean']:+.4f} (t={m['ic_t']:+.2f})  directie={m['direction']:.3f}  "
              f"MAE={m['mae']:.5f}  RMSE={m['rmse']:.5f}")

    out = Path(cfg["output_dir"]) / f"compare_{on}.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"[compare] salvat in {out}")

def main():
    p = argparse.ArgumentParser(prog="python -m wigpred")
    p.add_argument("command", choices=["features", "compare"])
    p.add_argument("--on", default="validation", choices=["validation", "test"])
    p.add_argument("--config", default="config/wigpred.yaml")
    args = p.parse_args()

    cfg = load_config(args.config)
    if args.command == "features":
        cmd_features(cfg)
    else:
        cmd_compare(cfg, args.on)

if __name__ == "__main__":
    main()
