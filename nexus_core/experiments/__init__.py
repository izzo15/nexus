"""Minimal experiment harness — generates controlled perturbations and measures dP → dT."""

from nexus_core.experiments.harness import (
    KAPPA_CLASSES,
    R_SHELLS,
    SAMPLES_PER_SHELL,
    generate_base_poset,
    perturb_payload,
    perturb_drop_leaf,
    perturb_drop_subtree,
    perturb_duplicate,
    PERTURBATIONS,
    generate_dataset,
)

from nexus_core.experiments.diagnostics import (
    load_dataset,
    print_summary,
    print_response_curves,
)

__all__ = [
    "KAPPA_CLASSES",
    "R_SHELLS",
    "SAMPLES_PER_SHELL",
    "generate_base_poset",
    "perturb_payload",
    "perturb_drop_leaf",
    "perturb_drop_subtree",
    "perturb_duplicate",
    "PERTURBATIONS",
    "generate_dataset",
    "load_dataset",
    "print_summary",
    "print_response_curves",
]
