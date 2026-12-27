import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlencode
from urllib.request import Request, urlopen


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
    scan_limit_env = os.getenv("SCAN_LIMIT", "60").strip()
    try:
        scan_limit = max(1, int(scan_limit_env))
    except ValueError:
        scan_limit = 60

    symbols = fetch_market_symbols(api_key=api_key, limit=scan_limit)
    print(f"[INFO] Symbols fetched: {len(symbols)} (limit={scan_limit})")

    rows: List[Dict[str, Any]] = []
    for symbol in symbols:
        query = urlencode({"symbol": symbol, "token": api_key})
        url = f"https://finnhub.io/api/v1/quote?{query}"
        try:
            quote = fetch_json(url)
        except Exception as exc:
            print(f"[WARN] Quote failed for {symbol}: {exc}")
            time.sleep(1.1)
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
            rows.append(
                {
                    "symbol": symbol,
                    "side": side,
                    "price": price_val,
                    "expiry": expiry,
                    "source": "finnhub_market_scan",
                }
            )
        time.sleep(1.1)

    return rows


def main() -> None:
    out_path = Path("data/open_market_ticks.json")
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

    rows: List[Dict[str, Any]] = []
    if api_key:
        rows = fetch_finnhub_rows(
            api_key=api_key,
            expiry=today_utc,
            max_price=max_price,
        )
    else:
        print("[ERROR] MARKET_API_KEY is missing")

    out_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"[DONE] Wrote {len(rows)} rows to {out_path}")


if __name__ == "__main__":
    main()
