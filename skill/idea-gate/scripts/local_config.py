"""Resolves the local config folder and standard paths within it."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Optional

import yaml


def config_dir() -> Path:
    env = os.environ.get("PMA_CONFIG_DIR")
    if env:
        return Path(env)
    return Path.home() / ".portfolio-mgt-agents"


def denylist_path() -> Path:
    return config_dir() / "denylist.txt"


def config_yaml_path() -> Path:
    return config_dir() / "config.yaml"


def templates_dir() -> Path:
    return config_dir() / "templates"


def calibration_dir() -> Path:
    return config_dir() / "calibration"


def calibration_runs_dir() -> Path:
    return config_dir() / "calibration-runs"


def investment_threshold_eur() -> Optional[int]:
    """Return the investment threshold in EUR from local config, or None if unset."""
    path = config_yaml_path()
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    threshold = data.get("investment_threshold_eur")
    if isinstance(threshold, (int, float)) and threshold > 0:
        return int(threshold)
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Local config CLI")
    parser.add_argument(
        "--investment-threshold",
        action="store_true",
        help="Print the configured investment threshold in EUR, or 'none'.",
    )
    args = parser.parse_args()
    if args.investment_threshold:
        threshold = investment_threshold_eur()
        print(threshold if threshold is not None else "none")


if __name__ == "__main__":
    main()
