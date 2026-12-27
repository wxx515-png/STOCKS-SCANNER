import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def filter_contracts(
    rows: List[Dict[str, Any]],
    expiry: str,
    max_price: Optional[float] = None,
) -> List[Dict[str, Any]]:
    filtered: List[Dict[str, Any]] = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        side = str(item.get("side") or item.get("type") or "").upper()
        if side not in ("CALL", "PUT"):
            continue
        item_expiry = str(item.get("expiry") or item.get("expiration") or expiry)
        if item_expiry != expiry:
            continue
        try:
            price = float(item.get("price") or item.get("ask") or item.get("last") or 0)
        except (TypeError, ValueError):
            continue
        if price <= 0:
            continue
        if max_price is not None and price > max_price:
            continue
        filtered.append({**item, "side": side, "price": price, "expiry": expiry})
    return filtered


def fetch_json(
    url: str,
    headers: Optional[Dict[str, str]] = None,
) -> Union[Dict[str, Any], List[Any]]:
    req = Request(url, headers=headers or {"Accept": "application/json"})
    with urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
    return json.loads(raw)


def fetch_market_symbols(api_key: str, limit: int) -> List[str]:
    query = urlencode({"exchange": "US", "token": api_key})
    url = f"https://finnhub.io/api/v1/stock/symbol?{query}"
    data = fetch_json(url)
    if not isinstance(data, list):
        return []

    symbols: List[str] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        sym = str(item.get("symbol") or "").strip().upper()
        sym_type = str(item.get("type") or "").strip().upper()
        if not sym or "." in sym or "/" in sym:
            continue
        if sym_type and sym_type not in ("COMMON STOCK", "ADR", "ETP", "ETF"):
            continue
        symbols.append(sym)
        if len(symbols) >= limit:
            break
    return symbols


def fetch_finnhub_rows(
    api_key: str,
    expiry: str,
    max_price: Optional[float] = None,
) -> List[Dict[str, Any]]:
    scan_limit_env = os.getenv("SCAN_LIMIT", "50").strip()
    try:
        scan_limit = max(1, int(scan_limit_env))
    except ValueError:
        scan_limit = 50

    symbols = fetch_market_symbols(api_key=api_key, limit=scan_limit)
    rows: List[Dict[str, Any]] = []

    for symbol in symbols:
        query = urlencode({"symbol": symbol, "token": api_key})
        url = f"https://finnhub.io/api/v1/quote?{query}"
        try:
            quote = fetch_json(url)
        except Exception:
            continue

        if not isinstance(quote, dict):
            continue

        try:
            price_val = float(quote.get("c") or 0)
        except (TypeError, ValueError):
            continue

        if price_val <= 0:
            continue
        if max_price is not None and price_val > max_price:
            continue

        for side in ("CALL", "PUT"):
            rows.append({
                "symbol": symbol,
                "side": side,
                "price": price_val,
                "expiry": expiry,
                "source": "finnhub_market_scan",
            })

        time.sleep(1.1)

    return rows


def main() -> None:
    out_path = Path("data/open_market_ticks.json")
    local_source = Path("data/market_input.json")
    feed_url = os.getenv("OPEN_MARKET_FEED_URL", "").strip()
    api_key = os.getenv("MARKET_API_KEY", "").strip()
    today_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    max_price_env = os.getenv("MAX_CONTRACT_PRICE", "3.0").strip()
    max_price: Optional[float] = None
    if max_price_env:
        try:
            max_price = float(max_price_env)
        except ValueError:
            max_price = None

    out_path.parent.mkdir(parents=True, exist_ok=True)

    rows: Li
