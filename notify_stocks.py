import json
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen

try:
    import yfinance as yf
except Exception:
    yf = None

SIGNAL_AR = {
    "BREAKOUT": "🚀 اختراق",
    "ENTER": "🟢 دخول",
    "WATCH": "👀 مراقبة",
}


def log(msg: str) -> None:
    print(msg)
    sys.stdout.flush()


def calc_macd_5m(ticker: str):
    """Return (macd_label_ar, bonus_points) using 5m candles."""
    if yf is None:
        return "غير متاح", 0
    try:
        df = yf.Ticker(ticker).history(period="5d", interval="5m", prepost=True)
        if df is None or len(df) < 35:
            return "بيانات غير كافية", 0
        close = df["Close"].dropna()
        if len(close) < 35:
            return "بيانات غير كافية", 0

        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9, adjust=False).mean()
        hist = macd - signal

        m_now, s_now, h_now = float(macd.iloc[-1]), float(signal.iloc[-1]), float(hist.iloc[-1])
        m_prev, s_prev, h_prev = float(macd.iloc[-2]), float(signal.iloc[-2]), float(hist.iloc[-2])

        if m_prev <= s_prev and m_now > s_now:
            return "🟢 تقاطع إيجابي صاعد", 25
        if m_now > s_now and h_now >= h_prev:
            return "📈 صاعد (زخم متزايد)", 18
        if m_now > s_now:
            return "📈 صاعد", 10
        if m_prev >= s_prev and m_now < s_now:
            return "🔴 تقاطع سلبي هابط", -10
        return "📉 هابط", 0
    except Exception:
        return "غير متاح", 0


def main() -> None:
    path = Path("out/rank_live.json")
    if not path.exists():
        log("[INFO] out/rank_live.json not found")
        return

    raw_text = path.read_text(encoding="utf-8").strip()
    if not raw_text:
        log("[INFO] rank_live.json is empty")
        return

    rows = json.loads(raw_text)
    if not isinstance(rows, list) or not rows:
        log("[INFO] rank_live.json has no rows")
        return

    min_p = float(os.getenv("MIN_PRICE", "0.05"))
    max_p = float(os.getenv("MAX_PRICE", "3.0"))

    by_ticker = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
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
        macd_label, macd_bonus = calc_macd_5m(ticker)
        score = round(min(100.0, max(0.0, (price / max_p) * 30 + bonus + vol_bonus + macd_bonus)), 1)

        item = {
            "ticker": ticker,
            "asset_type": "STOCK",
            "current_price": price,
            "entry_price": entry,
            "exit_
