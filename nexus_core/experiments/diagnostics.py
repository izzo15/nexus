"""First-pass diagnostic reader — exposes structure without assuming geometry."""

import json
from pathlib import Path
from collections import defaultdict
from typing import List, Dict


def load_dataset(path: str = "dataset.jsonl") -> List[Dict]:
    """Load the experimental dataset."""
    records = []
    with open(path) as f:
        for line in f:
            records.append(json.loads(line))
    return records


def print_summary(records: List[Dict]):
    """Print a structured summary of the dataset."""
    n = len(records)
    
    # Gate 1: Alignment / determinism
    det = sum(1 for r in records if r.get("replay_deterministic", False))
    
    # Gate 2: Shell occupancy
    shell_counts = defaultdict(int)
    for r in records:
        shell_counts[r["r_target"]] += 1
    shell_imbalance = max(shell_counts.values()) / max(min(shell_counts.values()), 1) if shell_counts else 1
    
    # Gate 3: Kappa coverage
    kappas = defaultdict(int)
    for r in records:
        kappas[r["kappa"]] += 1
    
    # Gate 4: Response structure
    by_kappa_shell = defaultdict(lambda: defaultdict(list))
    for r in records:
        by_kappa_shell[r["kappa"]][r["r_target"]].append(r["dT_aligned"])
    
    # Compute variance per (kappa, shell)
    kappa_variance = {}
    for kappa, shells in by_kappa_shell.items():
        variances = []
        for r_target, dts in shells.items():
            if len(dts) > 1:
                mean = sum(dts) / len(dts)
                var = sum((d - mean) ** 2 for d in dts) / len(dts)
                variances.append(var)
        kappa_variance[kappa] = sum(variances) / max(len(variances), 1) if variances else 0
    
    print("=" * 60)
    print("  DIAGNOSTIC REPORT — Response Field Structure")
    print("=" * 60)
    print(f"  Records: {n}")
    print(f"  Determinism rate: {det}/{n} ({100*det/max(n,1):.1f}%)")
    print(f"  Shell imbalance ratio: {shell_imbalance:.2f}")
    print(f"  Kappa classes: {len(kappas)}")
    print()
    
    print("  Shell occupancy:")
    for r_target in sorted(shell_counts.keys()):
        bar = "█" * (shell_counts[r_target] // 10)
        print(f"    dP={r_target:5.1f}: {shell_counts[r_target]:4d} {bar}")
    
    print()
    print("  Kappa coverage:")
    for kappa in sorted(kappas.keys()):
        print(f"    {kappa:15s}: {kappas[kappa]:4d} records")
    
    print()
    print("  Response structure (dT variance per kappa):")
    for kappa in sorted(kappa_variance.keys()):
        v = kappa_variance[kappa]
        bar = "█" * min(int(v * 10000), 50)
        print(f"    {kappa:15s}: variance={v:.6f} {bar}")
    
    print()
    print("  Gate Evaluation:")
    print(f"    Determinism:     {'PASS' if det == n else 'FAIL'} ({det}/{n})")
    print(f"    Shell uniformity: {'PASS' if shell_imbalance < 3 else 'FAIL'} (ratio={shell_imbalance:.1f})")
    print(f"    Kappa coverage:  {'PASS' if len(kappas) == 4 else 'FAIL'} ({len(kappas)}/4)")
    print("=" * 60)


def print_response_curves(records: List[Dict]):
    """Print κ-separated dP → dT response curves."""
    by_kappa_shell = defaultdict(lambda: defaultdict(list))
    for r in records:
        by_kappa_shell[r["kappa"]][r["r_target"]].append(r["dT_aligned"])
    
    print()
    print("  κ-Separated Response Curves (dP → mean dT)")
    print("  " + "-" * 50)
    
    for kappa in sorted(by_kappa_shell.keys()):
        print(f"  {kappa}:")
        print(f"    {'dP':>6s}  {'mean dT':>10s}  {'std':>10s}  {'n':>5s}  {'monotonic?'}")
        print(f"    {'-'*6}  {'-'*10}  {'-'*10}  {'-'*5}  {'-'*10}")
        
        prev_mean = None
        all_monotonic = True
        
        for r_target in sorted(by_kappa_shell[kappa].keys()):
            dts = by_kappa_shell[kappa][r_target]
            mean = sum(dts) / len(dts)
            std = (sum((d - mean) ** 2 for d in dts) / len(dts)) ** 0.5 if len(dts) > 1 else 0
            
            monotonic = "yes" if prev_mean is None or mean >= (prev_mean or 0) else "NO"
            if monotonic == "NO":
                all_monotonic = False
            
            print(f"    {r_target:6.1f}  {mean:10.6f}  {std:10.6f}  {len(dts):5d}  {monotonic}")
            prev_mean = mean
        
        print(f"    Overall monotonic: {'YES' if all_monotonic else 'NO — possible phase transition or noise'}")
        print()


if __name__ == "__main__":
    records = load_dataset()
    print_summary(records)
    print_response_curves(records)
