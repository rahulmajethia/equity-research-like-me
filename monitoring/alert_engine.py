"""monitoring/alert_engine.py — Earnings, guidance, regulatory, insider alerts."""
from __future__ import annotations
import datetime as dt, json, requests
from dataclasses import dataclass, field
from typing import Optional, List
from pathlib import Path
import yaml
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class Alert:
    ticker: str; alert_type: str; severity: str
    message: str; metric_value: float; threshold: float
    timestamp: dt.datetime = field(default_factory=dt.datetime.now)

class AlertEngine:
    def __init__(self):
        self.webhook = ""
        try:
            cfg = yaml.safe_load(open("config/secrets.yaml"))
            self.webhook = cfg.get("alerts",{}).get("slack_webhook_url","")
        except Exception: pass
        self.fired: List[Alert] = []

    def check(self, ticker: str, metric: str, value: float,
               threshold: float, direction: str = "above",
               severity: str = "WARNING") -> Optional[Alert]:
        triggered = (direction == "above" and value > threshold) or \
                    (direction == "below" and value < threshold)
        if not triggered: return None
        a = Alert(ticker=ticker, alert_type=metric, severity=severity,
                   message=f"{ticker}: {metric}={value:.2f} {'>' if direction=='above' else '<'} {threshold:.2f}",
                   metric_value=value, threshold=threshold)
        self.fired.append(a)
        self._deliver(a)
        return a

    def _deliver(self, a: Alert):
        log.info(f"ALERT [{a.severity}] {a.message}")
        if self.webhook:
            try: requests.post(self.webhook, data=json.dumps({"text":f"[{a.severity}] {a.message}"}), timeout=5)
            except Exception: pass

    def earnings_miss(self, ticker, actual_eps, consensus_eps):
        if consensus_eps == 0: return None
        miss_pct = (actual_eps - consensus_eps) / abs(consensus_eps) * 100
        return self.check(ticker, "earnings_miss", miss_pct, -10, "below", "HIGH")

    def guidance_cut(self, ticker, new_guidance, old_guidance):
        if old_guidance == 0: return None
        cut_pct = (new_guidance - old_guidance) / abs(old_guidance) * 100
        return self.check(ticker, "guidance_cut", cut_pct, -5, "below", "HIGH")
