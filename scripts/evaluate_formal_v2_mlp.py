"""Train a small PyTorch MLP on D1–D2 and compare predictors on D3 or retrospectively on D4."""

import argparse
import csv
import json
from datetime import UTC, datetime
from pathlib import Path
from statistics import fmean

import torch
from torch import nn

from evaluate_formal_v2_baselines import RIDGE_FEATURES, metrics_for

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WINDOWS = ROOT / "data/derived/formal-v2-baselines-20261029T092529Z/windows.csv"
SEEDS = (0, 1, 2)


def session_improvements(baseline, results):
    """Measure the change from Ridge to the mean MLP MAE across seeds."""
    by_seed = [
        {row["session_id"]: row["mlp_mae_ms"] for row in metrics["per_session"]}
        for metrics in results.values()
    ]
    comparisons = []
    for row in baseline["per_session"]:
        mlp = fmean(sessions[row["session_id"]] for sessions in by_seed)
        ridge = row["ridge_mae_ms"]
        comparisons.append({
            "session_id": row["session_id"],
            "slot_id": row["slot_id"],
            "scenario": row["scenario"],
            "ridge_mae_ms": ridge,
            "mean_mlp_mae_ms": mlp,
            "improvement_ms": ridge - mlp,
        })

    improvements = [row["improvement_ms"] for row in comparisons]
    total = sum(improvements)
    for index, row in enumerate(comparisons):
        row["share_of_net_improvement"] = row["improvement_ms"] / total if total > 0 else None
        remaining = improvements[:index] + improvements[index + 1:]
        row["mean_improvement_without_session_ms"] = fmean(remaining) if remaining else None
    return comparisons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--windows", type=Path, default=DEFAULT_WINDOWS)
    parser.add_argument("--d4-predictions", type=Path, help="Compare on the existing D4 prediction table after fitting on D1–D3.")
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    source = args.windows
    with source.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if {(r["split"], r["day"]) for r in rows} != {("train", "D1"), ("train", "D2"), ("validation", "D3")}:
        parser.error("expected D1–D2 training windows and D3 validation windows")
    train = [r for r in rows if r["split"] == "train"]
    val = [r for r in rows if r["split"] == "validation"]
    if (len(train), len(val)) != (1264, 632):
        parser.error("unexpected formal v2 window counts")

    evaluation_day = "D3"
    if args.d4_predictions:
        train = rows
        with args.d4_predictions.open(newline="") as stream:
            val = list(csv.DictReader(stream))
        if len(val) != 632 or {(r["split"], r["day"]) for r in val} != {("test", "D4")}:
            parser.error("expected 632 saved D4 test windows")
        if len({r["session_id"] for r in val}) != 8 or (
            {r["session_id"] for r in train} & {r["session_id"] for r in val}
        ):
            parser.error("expected eight D4 sessions disjoint from training")
        evaluation_day = "D4"

    def inputs(rows):
        return torch.tensor([[float(r[k]) for k in RIDGE_FEATURES] for r in rows])

    x = inputs(train)
    y = torch.tensor([float(r["target_p95_ms"]) for r in train])
    xm = x.mean(0)
    xs = x.std(0, unbiased=False)
    xs = torch.where(xs == 0, 1, xs)
    ym, ys = y.mean(), y.std(unbiased=False)
    x, y = (x - xm) / xs, (y - ym) / ys
    vx = (inputs(val) - xm) / xs
    torch.set_num_threads(1)
    baseline = metrics_for([dict(row, **{key: float(row[key]) for key in (
        "target_p95_ms", "baseline_history_p95_ms", "baseline_history_mean_ms", "ridge_prediction_ms"
    )}) for row in val])
    results = {}
    for seed in SEEDS:
        torch.manual_seed(seed)
        model = nn.Sequential(nn.Linear(6, 8), nn.ReLU(), nn.Linear(8, 1))
        optimizer = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=0.001)
        for _ in range(200):
            optimizer.zero_grad()
            loss = (model(x).flatten() - y).square().mean()
            loss.backward()
            optimizer.step()
        with torch.no_grad():
            predictions = (model(vx).flatten() * ys + ym).tolist()
        scored = []
        for row, prediction in zip(val, predictions):
            item = dict(row)
            for key in ("target_p95_ms", "baseline_history_p95_ms", "baseline_history_mean_ms", "ridge_prediction_ms"):
                item[key] = float(item[key])
            item["ridge_prediction_ms"] = prediction
            scored.append(item)
        metrics = metrics_for(scored)
        for group in metrics.values():
            for item in group:
                for key in list(item):
                    if key.startswith("ridge_"):
                        item["mlp_" + key[6:]] = item.pop(key)
        results[str(seed)] = metrics
        print(f"seed {seed}: {metrics['overall_session_equal'][0]['mlp_mae_ms']:.3f} ms")
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    output = args.output_dir or ROOT / "data/derived" / f"formal-v2-mlp-{evaluation_day.lower()}-{stamp}"
    output.mkdir(parents=True, exist_ok=False)
    report = {
        "source": str(source),
        "evaluation_day": evaluation_day,
        "training_days": sorted({row["day"] for row in train}),
        "d4_predictions_source": str(args.d4_predictions) if args.d4_predictions else None,
        "torch_version": torch.__version__,
        "features": list(RIDGE_FEATURES),
        "config": {"hidden_units": 8, "activation": "relu", "epochs": 200,
                   "learning_rate": 0.01, "weight_decay": 0.001, "seeds": list(SEEDS)},
        "baseline_and_ridge": baseline,
        "mlp_by_seed": results,
        "session_improvements_over_ridge": session_improvements(baseline, results),
    }
    (output / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    print(output)


if __name__ == "__main__":
    main()
