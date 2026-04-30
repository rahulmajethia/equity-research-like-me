"""utils/logger.py — Structured JSON logging + audit trail + timing decorator."""
from __future__ import annotations
import json, time, datetime as dt, functools, logging, sys
from pathlib import Path
from typing import Optional

LOG_DIR = Path("./logs")
LOG_DIR.mkdir(parents=True, exist_ok=True)

class JSONFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
            "level": record.levelname,
            "module": record.name,
            "msg": record.getMessage(),
            **({k: v for k, v in record.__dict__.items()
                if k not in logging.LogRecord.__dict__ and k not in
                ("args","exc_info","exc_text","stack_info","levelname",
                 "levelno","pathname","filename","module","funcName",
                 "created","msecs","relativeCreated","thread","threadName",
                 "processName","process","name","msg","lineno")})
        })

def get_logger(name: str) -> logging.Logger:
    log = logging.getLogger(name)
    if log.handlers:
        return log
    log.setLevel(logging.DEBUG)
    sh = logging.StreamHandler(sys.stderr)
    sh.setFormatter(JSONFormatter())
    log.addHandler(sh)
    try:
        fh = logging.FileHandler(LOG_DIR / "skill.log")
        fh.setFormatter(JSONFormatter())
        log.addHandler(fh)
    except Exception:
        pass
    return log

def audit_log(module: str, data_type: str, records: int, **kw):
    log = get_logger("audit")
    log.info("AUDIT", extra={"op": module, "source": data_type, "records": records, **kw})

def timed(fn):
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        t0 = time.perf_counter()
        result = fn(*a, **kw)
        get_logger(fn.__module__).debug(f"{fn.__name__} completed",
            extra={"elapsed_ms": round((time.perf_counter()-t0)*1000, 1)})
        return result
    return wrapper
