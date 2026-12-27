import os
import time
import requests

TOPIC = os.getenv("NTFY_TOPIC", "omar_stocks_2026_secure")
NTFY_URL = f"https://ntfy.sh/{TOPIC}"

MAX_PRICE = 1.0          # من 1 دولار وتحت
MAX_CHANGE_PCT = 8.0     # استبعاد الأسهم التي انفجرت بالفعل
MIN_RVOL = 2.5           # بداية زخم/حجم نسبي
MIN_DOLLAR_VOL = 100000  # حد أدنى للسيولة لتجنب الأسهم الميتة
COOLDOWN_SEC = 240       # منع تكرار الإشعار لنفس السهم

last_alerted = {}


def fetch_candidates():
    """
    أعد قائمة قواميس بالصيغة التالية:
    {
        "ticker": "XYZ",
        "session": "PRE",        # PRE | REG | AH
        "price": 0.74,
        "change_pct": 4.2,
        "rvol": 3.1,
        "dollar_vol": 250000,
        "note": "اختبار مقاومة أولى"
    }
    """
    return []


def send_ntfy(msg: str, title: str = "SUB-$1 STOCKS | بداية التحرك"):
    requests.post(
        NTFY_URL,
        data=msg.encode("utf-8"),
        headers={"Title": title, "Priority": "high"},
        timeout=5,
    )


def run_loop():
    while True:
        now = time.time()
        for row in fetch_candidates():
            ticker = row["ticker"]
            price = row["price"]
            change_pct = row["change_pct"]
            rvol = row["rvol"]
            dollar_vol = row.get("dollar_vol", 0)

            if price > MAX_PRICE:
                continue
            if change_pct > MAX_CHANGE_PCT:
                continue
            if rvol < MIN_RVOL:
                continue
            if dollar_vol < MIN_DOLLAR_VOL:
                continue
            if now - last_alerted.get(ticker, 0) < COOLDOWN_SEC:
                continue

            msg = (
                f"STOCKS | {row['session']} | {ticker} @ {price:.3f} "
                f"({change_pct:+.1f}%) | RVOL {rvol:.1f}x | {row['note']}"
            )
            send_ntfy(msg)
            last_alerted[ticker] = now

        time.sleep(5)


if __name__ == "__main__":
    run_loop()
