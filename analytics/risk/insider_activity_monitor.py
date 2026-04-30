"""analytics/risk/insider_activity_monitor.py — SAST disclosures, block deals, insider buying/selling."""
from __future__ import annotations
import datetime as dt
from dataclasses import dataclass, field
from typing import List, Optional
import requests
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class InsiderTransaction:
    date: dt.date
    name: str
    role: str
    transaction_type: str   # buy | sell | pledge | revoke_pledge
    quantity: int
    value_cr: float
    post_holding_pct: float


@dataclass
class InsiderActivityResult:
    ticker: str
    period_days: int
    transactions: List[InsiderTransaction] = field(default_factory=list)
    net_buy_sell_cr: float = 0.0    # positive = net buying
    insider_conviction: str = "neutral"  # bullish | neutral | bearish
    signal_strength: float = 0.5    # 0–1
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class InsiderActivityMonitor:

    def fetch_and_analyse(self, ticker: str, symbol: str,
                           exchange: str = "NSE",
                           period_days: int = 90) -> InsiderActivityResult:
        """
        Fetch SAST/insider data from NSE.
        NSE provides bulk/block deals and insider trading disclosures.
        """
        transactions = self._fetch_nse_insider(symbol) + self._fetch_nse_bulk(symbol)

        # Filter to period
        cutoff = dt.date.today() - dt.timedelta(days=period_days)
        recent = [t for t in transactions if t.date >= cutoff]

        if not recent:
            return InsiderActivityResult(ticker=ticker, period_days=period_days,
                narrative="No insider transactions in the period.")

        buys  = [t for t in recent if t.transaction_type == "buy"]
        sells = [t for t in recent if t.transaction_type == "sell"]
        net   = sum(t.value_cr for t in buys) - sum(t.value_cr for t in sells)

        flags = []
        if sum(t.value_cr for t in sells) > 100:  flags.append("LARGE_INSIDER_SELLING")
        if any(t.transaction_type == "pledge" for t in recent): flags.append("NEW_PLEDGE")
        if len(buys) > len(sells) * 2: flags.append("STRONG_INSIDER_BUYING")

        conviction = "bullish" if net > 50 else "bearish" if net < -50 else "neutral"
        strength = min(1.0, abs(net) / 200)

        return InsiderActivityResult(
            ticker=ticker, period_days=period_days, transactions=recent,
            net_buy_sell_cr=round(net, 2), insider_conviction=conviction,
            signal_strength=round(strength, 2), flags=flags,
            narrative=(f"Insider activity ({period_days}d): net {'buying' if net > 0 else 'selling'} "
                       f"₹{abs(net):.0f}Cr. Conviction: {conviction}. "
                       + (f"Flags: {', '.join(flags)}." if flags else ""))
        )

    def _fetch_nse_insider(self, symbol: str) -> List[InsiderTransaction]:
        try:
            url = f"https://www.nseindia.com/api/insider-trading?symbol={symbol}"
            r = requests.get(url, headers={"User-Agent": "EquityResearch/1.0",
                                            "Referer": "https://www.nseindia.com"}, timeout=10)
            data = r.json().get("data", [])
            result = []
            for item in data[:50]:
                try:
                    date_str = item.get("date","")
                    date = dt.datetime.strptime(date_str, "%d-%b-%Y").date() if date_str else dt.date.today()
                    txn_type = "buy" if "buy" in str(item.get("typeOfTransaction","")).lower() else "sell"
                    result.append(InsiderTransaction(
                        date=date, name=item.get("name",""),
                        role=item.get("category",""),
                        transaction_type=txn_type,
                        quantity=int(str(item.get("noOfSharesBroughtSold","0")).replace(",","") or 0),
                        value_cr=float(str(item.get("value","0")).replace(",","") or 0) / 1e7,
                        post_holding_pct=float(str(item.get("postHoldingSharesPct","0")).replace(",","") or 0),
                    ))
                except Exception:
                    continue
            return result
        except Exception as e:
            log.debug(f"NSE insider fetch failed for {symbol}: {e}")
            return []

    def _fetch_nse_bulk(self, symbol: str) -> List[InsiderTransaction]:
        try:
            url = f"https://www.nseindia.com/api/bulk-deal-archives?symbol={symbol}"
            r = requests.get(url, headers={"User-Agent": "EquityResearch/1.0",
                                            "Referer": "https://www.nseindia.com"}, timeout=10)
            data = r.json().get("data", [])
            result = []
            for item in data[:20]:
                try:
                    qty = int(str(item.get("BD_QTY_TRD","0")).replace(",","") or 0)
                    price = float(str(item.get("BD_TP_WATP","0")).replace(",","") or 0)
                    buy_sell = str(item.get("BD_BUY_SELL",""))
                    txn = "buy" if "B" in buy_sell.upper() else "sell"
                    result.append(InsiderTransaction(
                        date=dt.date.today(), name=item.get("BD_CLIENT_NAME",""),
                        role="institutional", transaction_type=txn,
                        quantity=qty, value_cr=qty * price / 1e7, post_holding_pct=0,
                    ))
                except Exception:
                    continue
            return result
        except Exception as e:
            log.debug(f"NSE bulk deals failed for {symbol}: {e}")
            return []
