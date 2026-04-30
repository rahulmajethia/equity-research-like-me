"""utils/secrets_validator.py — Validate config before first use."""
from __future__ import annotations
import re, sys
from pathlib import Path
import yaml

REQUIRED = [
    "data_sources.fred.api_key",
    "data_sources.sec_edgar.user_agent",
]
PLACEHOLDER_RE = re.compile(r"^\$\{.+\}$")

def _get(cfg: dict, path: str):
    parts = path.split(".")
    node = cfg
    for p in parts:
        if not isinstance(node, dict) or p not in node:
            return None
        node = node[p]
    return node

def validate(path: str = "config/secrets.yaml") -> bool:
    if not Path(path).exists():
        print(f"[ERROR] {path} not found. Copy config.template.yaml and fill in values.")
        return False
    with open(path) as f:
        cfg = yaml.safe_load(f)
    errors = []
    for key in REQUIRED:
        val = _get(cfg, key)
        if val is None or (isinstance(val, str) and PLACEHOLDER_RE.match(val)):
            errors.append(f"  Missing / placeholder: {key}")
    if errors:
        print("[WARN] Some keys are placeholder — free sources will still work:")
        for e in errors:
            print(e)
    else:
        print("✓ Config validated")
    return True

if __name__ == "__main__":
    sys.exit(0 if validate() else 1)
