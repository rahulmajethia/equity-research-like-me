"""monitoring/price_target_monitor.py — Broker PT changes, consensus drift alerts."""
from __future__ import annotations
import datetime as dt
from dataclasses import dataclass
from typing import List, Optional
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class PTChangeAlert:
    ticker: str; broker: str; old_pt: float; new_pt: float
    change_pct: float; old_rec: str; new_rec: str; date: dt.date

class PriceTargetMonitor:
    def check_changes(self, ticker: str,
                       current_pts: List[dict], previous_pts: List[dict]) -> List[PTChangeAlert]:
        prev_map = {p["broker"]: p for p in previous_pts}
        alerts = []
        for curr in current_pts:
            broker = curr["broker"]
            prev = prev_map.get(broker)
            if not prev: continue
            old_pt = prev["price_target"]; new_pt = curr["price_target"]
            chg = (new_pt - old_pt) / old_pt * 100 if old_pt else 0
            if abs(chg) >= 5 or curr.get("recommendation") != prev.get("recommendation"):
                alerts.append(PTChangeAlert(
                    ticker=ticker, broker=broker, old_pt=old_pt, new_pt=new_pt,
                    change_pct=round(chg,1),
                    old_rec=prev.get("recommendation","HOLD"),
                    new_rec=curr.get("recommendation","HOLD"),
                    date=dt.date.today()))
                log.info(f"PT change: {ticker} {broker} {old_pt}→{new_pt} ({chg:+.1f}%)")
        return alerts
