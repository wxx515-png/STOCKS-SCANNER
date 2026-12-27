import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen


def filter_contracts(rows: list[dict], expiry: str) -> list[dict]:
    filtered = []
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
            price = float(item.get("price") or item.get("ask") or item.get("last"))
        except (TypeError, ValueError):
            continue
        if price > 0:
            filtered.append({**item, "side": side, "price": price, "expiry": expiry})
    return filtered


def main() -> None:
    out_path = Path("data/open_market_ticks.json")
    local_source = Path("data/market_input.json")
    feed_url = os.getenv("OPEN_MARKET_FEED_URL", "").strip()
    api_key = os.getenv("MARKET_API_KEY", "").strip()
    today_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    out_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    if feed_url:
        headers = {"Accept": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        req = Request(feed_url, headers=headers)
        with urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
        rows = data if isinstance(data, list) else data.get("data", [])
    elif local_source.exists():
        data = json.loads(local_source.read_text(encoding="utf-8"))
        rows = data if isinstance(data, list) else data.get("data", [])

    filtered = filter_contracts(rows=rows, expiry=today_utc)
    out_path.write_text(json.dumps(filtered, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
