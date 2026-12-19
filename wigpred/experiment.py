# Salvam fiecare experiment intr-un folder separat.
# Pastram configuratia, versiunea codului si rezultatele obtinute.

import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import pandas as pd
import yaml


EXPERIMENTS_DIR = Path("experiments")


def git_commit():

    # Verificam versiunea curenta a codului
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True
        ).stdout.strip()

        # Verificam daca exista modificari nesalvate
        status = subprocess.run(
            ["git", "status", "--porcelain", "--", "wigpred", "config"],
            capture_output=True,
            text=True,
            check=True
        ).stdout.strip()

        if status != "":
            commit = commit + "-modificat"

        return commit

    except (OSError, subprocess.CalledProcessError):
        return None


def start_experiment(cfg, name, command):

    # Cream un folder nou pentru experiment
    created = datetime.now()

    folder_name = f"{created:%Y-%m-%d_%H%M%S}_{name}"
    folder = EXPERIMENTS_DIR / folder_name

    folder.mkdir(parents=True, exist_ok=False)

    # Salvam configuratia folosita
    with open(folder / "config.yaml", "w", encoding="utf-8") as file:
        yaml.safe_dump(
            cfg,
            file,
            sort_keys=False,
            allow_unicode=True
        )

    # Salvam informatiile despre experiment
    info = {
        "name": name,
        "created": created.isoformat(timespec="seconds"),
        "command": command,
        "git_commit": git_commit(),
        "seed": cfg.get("seed")
    }

    with open(folder / "info.json", "w", encoding="utf-8") as file:
        json.dump(info, file, indent=2, ensure_ascii=False)

    return folder, info


def finish_experiment(folder, info, out_dir, extra=None):

    # Copiem rezultatele in folderul experimentului
    out_dir = Path(out_dir)

    results = folder / "results"
    results.mkdir(exist_ok=True)

    for file in out_dir.glob("*"):

        # Nu copiem dataset-ul deoarece poate fi refacut
        if file.is_file() and file.name != "dataset.parquet":
            shutil.copy2(file, results / file.name)

    # Adaugam informatii suplimentare daca exista
    if extra:
        info.update(extra)

        with open(folder / "info.json", "w", encoding="utf-8") as file:
            json.dump(
                info,
                file,
                indent=2,
                ensure_ascii=False,
                default=str
            )

    # Pregatim datele pentru indexul experimentelor
    rows = collect_index_rows(folder, info, results)

    if rows:

        index_path = EXPERIMENTS_DIR / "index.csv"

        new_data = pd.DataFrame(rows)

        # Daca exista deja un index, adaugam noile rezultate
        if index_path.exists():
            old_data = pd.read_csv(index_path)

            new_data = pd.concat(
                [old_data, new_data],
                ignore_index=True
            )

        new_data.to_csv(index_path, index=False)

    return folder


def collect_index_rows(folder, info, results):

    # Pregatim rezultatele pentru fiecare model
    rows = []

    files = sorted(results.glob("backtest_*_summary.csv"))

    for file in files:

        # Afla numele modelului din numele fisierului
        model = file.name[
            len("backtest_"):-len("_summary.csv")
        ]

        backtest = pd.read_csv(file)

        # Citim rezultatele walk-forward
        ic = None

        wf_file = results / f"wf_{model}_summary.csv"

        if wf_file.exists():

            walkforward = pd.read_csv(wf_file)

            validation = walkforward[
                walkforward["period"] == "validation"
            ]

            if len(validation) > 0:
                ic = float(validation["ic_mean"].iloc[0])

        # Verificam rezultatele pentru fiecare nivel de cost
        for cost, data in backtest.groupby("cost_bps"):

            validation = data[
                data["period"] == "validation"
            ].set_index("portfolio")

            if "strategy" not in validation.index:
                continue

            # Salvam indicatorii principali
            rows.append({
                "experiment": folder.name,
                "created": info["created"],
                "git_commit": info["git_commit"],
                "target": info.get("target"),
                "model": model,
                "cost_bps": cost,
                "ic_validation": ic,
                "cagr_validation": validation.loc["strategy", "cagr"],
                "sharpe_validation": validation.loc["strategy", "sharpe"],
                "cagr_equal_weight": validation.loc["equal_weight", "cagr"],
                "include_test": info.get("include_test")
            })

    return rows