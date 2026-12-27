import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

SIGNAL_AR = {
    "BREAKOUT": "🚀 اختراق",
    "ENTER": "🟢 دخول",
    "WATCH": "👀 مراقبة",
}


def main() -> None:
    path = Path("out/rank_live.json")
    if not path.exists():
        print("[INFO] rank_live.json not found")
        return

    rows = json.loads(path.read_text(encoding="utf-8"))
    min_p = float(os.getenv("MIN_PRICE", "0.05"))
    max_p = float(os.getenv("MAX_PRICE", "3.0"))

    by_ticker = {}
    for r in rows:
        ticker = str(r.get("ticker") or r.get("symbol") or "").strip().upper()
        if not ticker:
            continue

        price = float(r.get("price") or r.get("c") or r.get("contract_price") or 0)
        if price < min_p or price > max_p:
            continue

        high = float(r.get("h") or r.get("high") or price)
        low = float(r.get("l") or r.get("low") or price)
        dp = float(r.get("dp") or r.get("change_pct") or 0)
        vol = float(r.get("v") or r.get("volume") or 0)

        near_high = (price >= high * 0.985) if high > 0 else False
        if dp >= 5.0 and near_high:
            state, entry, target, stop, bonus = (
                "BREAKOUT",
                round(price, 4),
                round(price * 1.12, 4),
                round(max(low, price * 0.95), 4),
                35,
            )
        elif dp > 0 or price >= 0.50:
            state, entry, target, stop, bonus = (
                "ENTER",
                round(price * 1.01, 4),
                round(price * 1.07, 4),
                round(price * 0.97, 4),
                20,
            )
        else:
            state, entry, target, stop, bonus = (
                "WATCH",
                round(price * 1.02, 4),
                round(price * 1.05, 4),
                round(price * 0.96, 4),
                5,
            )

        vol_bonus = 15 if vol >= 1_000_000 else (5 if vol > 0 else 0)
        score = round(min(100.0, (price / max_p) * 45 + bonus + vol_bonus), 1)

        item = {
            "ticker": ticker,
            "asset_type": "STOCK",
            "current_price": price,
            "entry_price": entry,
            "exit_target": target,
            "stop_loss": stop,
            "change_pct": dp,
            "volume": vol,
            "signal": state,
            "score": score,
        }
        if ticker not in by_ticker or item["score"] > by_ticker[ticker]["score"]:
            by_ticker[ticker] = item

    filtered = sorted(by_ticker.values(), key=lambda x: x["score"], reverse=True)
    path.write_text(json.dumps(filtered, indent=2), encoding="utf-8")

    top = filtered[:5]
    if not top:
        print("[INFO] No filtered stocks to notify")
        return

    blocks = ["رادار الأسهم ($0.05 - $3.00)"]
    for it in top:
        label = SIGNAL_AR.get(it["signal"], it["signal"])
        blocks.append(
            f"\n📌 {it['ticker']}  |  {label}\n"
            f"• السعر الآن: ${it['current_price']}\n"
            f"• الدخول: ${it['entry_price']}\n"
            f"• الهدف (خروج): ${it['exit_target']}\n"
            f"• وقف الخسارة: ${it['stop_loss']}"
        )
    msg = "\n".join(blocks)

    topic = (os.getenv("NTFY_TOPIC") or "omar_stocks_2026_secure").strip()
    req = Request(
        f"https://ntfy.sh/{topic}",
        data=msg.encode("utf-8"),
        headers={
            "Title": "STOCKS-SCANNER",
            "Priority": "high",
            "Tags": "chart_with_upwards_trend",
        },
        method="POST",
    )
    with urlopen(req, timeout=15) as resp:
        print(f"[NTFY] Sent {len(top)} stocks -> HTTP {resp.status}")


if __name__ == "__main__":
    main()
