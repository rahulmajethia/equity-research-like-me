"""data/storage/cache_manager.py — Three-tier cache: Redis / Parquet / SQLite."""
from __future__ import annotations
import datetime as dt
from pathlib import Path
from typing import Optional
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)
PARQUET_BASE = Path("./data/cache/parquet")


class CacheManager:
    def __init__(self):
        PARQUET_BASE.mkdir(parents=True, exist_ok=True)

    def _path(self, ns: str, key: str) -> Path:
        safe = key.replace(":", "_").replace("/", "_")
        p = PARQUET_BASE / ns
        p.mkdir(exist_ok=True)
        return p / f"{safe}.parquet"

    def get(self, ns: str, key: str) -> Optional[pd.DataFrame]:
        p = self._path(ns, key)
        if p.exists():
            try:
                return pd.read_parquet(p)
            except Exception: pass
        return None

    def set(self, ns: str, key: str, df: pd.DataFrame) -> None:
        try:
            self._path(ns, key).parent.mkdir(parents=True, exist_ok=True)
            df.to_parquet(self._path(ns, key), index=False)
        except Exception as e:
            log.warning(f"Cache write failed {ns}/{key}: {e}")

    def invalidate(self, ns: str, key: str) -> None:
        p = self._path(ns, key)
        if p.exists():
            p.unlink()

_cache: Optional[CacheManager] = None
def get_cache() -> CacheManager:
    global _cache
    if _cache is None: _cache = CacheManager()
    return _cache
