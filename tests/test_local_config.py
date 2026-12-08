"""Tests for local_config.py CLI — no model calls."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import yaml

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"
_SCRIPT = _SCRIPTS / "local_config.py"


def _run_cli(config_dir: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PMA_CONFIG_DIR"] = config_dir
    return subprocess.run(
        ["python", str(_SCRIPT), "--investment-threshold"],
        capture_output=True,
        text=True,
        env=env,
    )


def test_threshold_set(tmp_path):
    cfg_dir = tmp_path / "cfg"
    cfg_dir.mkdir()
    (cfg_dir / "config.yaml").write_text(
        yaml.dump({"investment_threshold_eur": 150000}), encoding="utf-8"
    )
    result = _run_cli(str(cfg_dir))
    assert result.returncode == 0
    assert result.stdout.strip() == "150000"


def test_threshold_key_absent(tmp_path):
    cfg_dir = tmp_path / "cfg"
    cfg_dir.mkdir()
    (cfg_dir / "config.yaml").write_text(
        yaml.dump({"some_other_key": "value"}), encoding="utf-8"
    )
    result = _run_cli(str(cfg_dir))
    assert result.returncode == 0
    assert result.stdout.strip() == "none"


def test_config_file_absent(tmp_path):
    cfg_dir = tmp_path / "cfg"
    cfg_dir.mkdir()
    result = _run_cli(str(cfg_dir))
    assert result.returncode == 0
    assert result.stdout.strip() == "none"
