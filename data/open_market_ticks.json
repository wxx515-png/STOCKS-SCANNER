import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

OUTPUT_PATH = Path("data/open_market_ticks.json")


def main() -> None:
    feed_url = os.getenv("OPEN_MARKET_FEED_URL", "").strip()
    api_key = os.getenv("MARKET_API_KEY", "").strip()
    max_price = float(os.getenv("MAX_CONTRACT_PRICE", "3.0"))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not feed_url:
        OUTPUT_PATH.write_text("[]\n", encoding="utf-8")
        return

    headers = {"Accept": "application/json", "User-Agent": "STOCKS-SCANNER/2.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    with urlopen(Request(feed_url, headers=headers), timeout=25) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    rows = payload if isinstance(payload, list) else payload.get("results", payload.get("data", []))
    out = []
    for r in rows:
        price = float(r.get("contract_price") or r.get("price") or 999)
        if str(r.get("expiration") or today)[:10] != today or price <= 0 or price > max_price:
            continue
        if r.get("has_dilution_f1") or r.get("is_reverse_split"):
            continue
        out.append({
            "ticker": str(r.get("ticker") or r.get("symbol") or "").upper(),
            "expiration": today,
            "option_type": str(r.get("option_type") or r.get("side") or "any").lower(),
            "gap_pct": float(r.get("gap_pct", 0.0)),
            "rvol": float(r.get("rvol", 0.0)),
            "option_spread": float(r.get("option_spread", 0.0)),
            "has_active_chain": bool(r.get("has_active_chain", True)),
            "has_dilution_f1": False,
            "is_reverse_split": False,
            "contract_price": price,
        })

    OUTPUT_PATH.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
