"""Diagnostic reader for real-world aggregated traces — classifies execution geometry."""

import json
from pathlib import Path
from collections import defaultdict
from typing import List, Dict


def load_aggregated(path: str = "aggregated_traces.json") -> List[Dict]:
    """Load the aggregated real-world trace comparisons."""
    with open(path) as f:
        return json.load(f)


def load_synthetic(path: str = "dataset.jsonl") -> List[Dict]:
    """Load the synthetic dataset for baseline comparison."""
    records = []
    p = Path(path)
    if p.exists():
        with open(p) as f:
            for line in f:
                records.append(json.loads(line))
    return records


def classify_geometry(records: List[Dict]) -> Dict:
    """Classify the execution geometry based on dP/dT response patterns."""

    by_worker = defaultdict(list)
    for r in records:
        worker = r.get("worker_type", r.get("kappa", "unknown"))
        by_worker[worker].append(r)

    # Compute per-worker metrics
    worker_metrics = {}
    for worker, recs in by_worker.items():
        dps = [r["dP"] for r in recs]
        dts = [r["dT_aligned"] for r in recs]

        worker_metrics[worker] = {
            "mean_dP": sum(dps) / len(dps),
            "mean_dT": sum(dts) / len(dts),
            "dP_range": (min(dps), max(dps)),
            "dT_range": (min(dts), max(dts)),
            "sample_count": len(recs),
            "dT_variance": sum((d - sum(dts)/len(dts))**2 for d in dts) / len(dts) if len(dts) > 1 else 0,
        }

    # Classification logic
    all_dts = [r["dT_aligned"] for r in records]
    all_dps = [r["dP"] for r in records]

    mean_dt = sum(all_dts) / len(all_dts) if all_dts else 0
    mean_dp = sum(all_dps) / len(all_dps) if all_dps else 0

    # Check for smooth scaling: dT increases monotonically with dP
    sorted_recs = sorted(records, key=lambda r: r["dP"])
    monotonic = True
    max_dt_seen = 0
    for r in sorted_recs:
        if r["dT_aligned"] < max_dt_seen * 0.9:  # Allow 10% noise
            monotonic = False
        max_dt_seen = max(max_dt_seen, r["dT_aligned"])

    # Check for stratification: distinct clusters in dP/dT space
    num_workers = len(by_worker)
    dP_separation = False
    dT_separation = False

    if num_workers >= 2:
        dps_by_worker = {w: m["mean_dP"] for w, m in worker_metrics.items()}
        dts_by_worker = {w: m["mean_dT"] for w, m in worker_metrics.items()}

        dp_values = list(dps_by_worker.values())
        dt_values = list(dts_by_worker.values())

        dp_spread = max(dp_values) - min(dp_values) if dp_values else 0
        dt_spread = max(dt_values) - min(dt_values) if dt_values else 0

        dP_separation = dp_spread > mean_dp * 0.5
        dT_separation = dt_spread > mean_dt * 0.5

    # Classify
    if monotonic and num_workers <= 1:
        geometry = "SMOOTH MANIFOLD — dT scales monotonically with dP"
    elif dP_separation or dT_separation:
        geometry = "STRATIFIED — distinct worker classes occupy different regions of dP/dT space"
    elif all_dts and max(all_dts) / max(mean_dt, 0.001) > 100:
        geometry = "COMBINATORIAL — large discrete jumps between execution regimes"
    else:
        geometry = "TRANSITIONAL — insufficient data for definitive classification"

    return {
        "geometry_classification": geometry,
        "monotonic": monotonic,
        "num_workers": num_workers,
        "dP_separation": dP_separation,
        "dT_separation": dT_separation,
        "mean_dP": round(mean_dp, 2),
        "mean_dT": round(mean_dt, 4),
        "total_comparisons": len(records),
        "worker_metrics": worker_metrics,
    }


def print_classification(result: Dict):
    """Print the geometry classification with supporting evidence."""
    print("=" * 60)
    print("  EXECUTION GEOMETRY CLASSIFICATION")
    print("=" * 60)
    print(f"\n  Classification: {result['geometry_classification']}")
    print(f"\n  Evidence:")
    print(f"    Comparisons: {result['total_comparisons']}")
    print(f"    Worker types: {result['num_workers']}")
    print(f"    Monotonic scaling: {'YES' if result['monotonic'] else 'NO'}")
    print(f"    dP separation: {'YES' if result['dP_separation'] else 'NO'}")
    print(f"    dT separation: {'YES' if result['dT_separation'] else 'NO'}")
    print(f"    Mean dP: {result['mean_dP']}")
    print(f"    Mean dT: {result['mean_dT']}")

    print(f"\n  Per-Worker Metrics:")
    print(f"    {'Worker':<20s} {'dP':>8s} {'dT':>10s} {'Samples':>8s} {'Variance':>10s}")
    print(f"    {'-'*20} {'-'*8} {'-'*10} {'-'*8} {'-'*10}")
    for worker, metrics in result['worker_metrics'].items():
        print(f"    {worker:<20s} {metrics['mean_dP']:>8.1f} {metrics['mean_dT']:>10.4f} {metrics['sample_count']:>8d} {metrics['dT_variance']:>10.4f}")

    # Synthetic baseline
    syn = result.get("synthetic_baseline", {})
    if syn:
        print(f"\n  Synthetic Baseline:")
        print(f"    Records: {syn.get('count', 0)}")
        print(f"    Mean dT: {syn.get('mean_dT', 0):.4f}")
        gap = result['mean_dT'] / max(syn.get('mean_dT', 0.001), 0.001)
        print(f"    Real/Synthetic gap: {gap:.1f}x")

    print("=" * 60)


if __name__ == "__main__":
    # Load real aggregated data
    real_records = load_aggregated()
    print(f"Loaded {len(real_records)} real-world comparisons")

    # Load synthetic baseline
    syn_records = load_synthetic()
    if syn_records:
        syn_dts = [r["dT_aligned"] for r in syn_records if r.get("dT_aligned")]
        syn_mean = sum(syn_dts) / len(syn_dts) if syn_dts else 0
        print(f"Loaded {len(syn_records)} synthetic records (baseline dT: {syn_mean:.4f})")
    else:
        syn_mean = 0.003
        print("No synthetic baseline found, using default dT=0.003")

    # Classify
    result = classify_geometry(real_records)
    result["synthetic_baseline"] = {
        "count": len(syn_records),
        "mean_dT": round(syn_mean, 4),
    }

    print_classification(result)

    # Save classification
    with open("geometry_classification.json", "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nClassification saved to geometry_classification.json")
