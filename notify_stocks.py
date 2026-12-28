import json, os, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

try:
    import yfinance as yf
except Exception:
    yf = None

SAR = {"BREAKOUT": "اختراق", "ENTER": "دخول"}
MAX_AGE_MIN = 15
log = lambda m: (print(m), sys.stdout.flush())

def analyze(t):
    """يرجع بيانات السهم الحية، أو None إذا ناقصة أو قديمة أو ما فيه صعود"""
    try:
        df = yf.Ticker(t).history(period="5d", interval="5m", prepost=True).dropna(subset=["Close"])
        if len(df) < 35: return None
        last = df.index[-1]
        if (datetime.now(timezone.utc) - last).total_seconds() / 60 > MAX_AGE_MIN: return None
        c = df["Close"]
        m = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
        s = m.ewm(span=9, adjust=False).mean()
        if m.iloc[-1] <= s.iloc[-1]: return None
        h = m - s
        if m.iloc[-2] <= s.iloc[-2]: macd, bonus = "تقاطع إيجابي صاعد", 25
        elif h.iloc[-1] >= h.iloc[-2]: macd, bonus = "صاعد (زخم متزايد)", 18
        else: macd, bonus = "صاعد", 10
        prev = df[df.index.date < last.date()].between_time("09:30", "15:55")
        if prev.empty: return None
        pr = float(c.iloc[-1])
        prev_close = float(prev["Close"].iloc[-1])
        today = df[df.index.date == last.date()]
        return {"price": pr, "change": (pr / prev_close - 1) * 100,
                "high": float(today["High"].max()), "low": float(today["Low"].min()),
                "volume": float(today["Volume"].sum()), "macd": macd, "bonus": bonus,
                "time": last.strftime("%H:%M")}
    except Exception as e:
        log(f"[WARN] {t}: {e}")
        return None

def main():
    if not yf: return log("[ERROR] yfinance not installed")
    topic = (os.getenv("NTFY_TOPIC") or "").strip()
    if not topic: return log("[ERROR] NTFY_TOPIC is missing")
    p = Path("out/rank_live.json")
    if not p.exists(): return log("[INFO] no rank_live.json")
    rows = json.loads(p.read_text(encoding="utf-8") or "[]")
    rows = rows[:40]
    mn, mx = float(os.getenv("MIN_PRICE", "0.05")), float(os.getenv("MAX_PRICE", "3.0"))
    by_t = {}
    for r in rows:
        t = str(r.get("ticker") or r.get("symbol") or "").strip().upper()
        if not t or r.get("reason") == "RISK_FLAG": continue
        pr0 = float(r.get("contract_price") or 0)
        if pr0 and not (mn <= pr0 <= mx): continue
        d = analyze(t)
        if not d or not (mn <= d["price"] <= mx) or d["change"] <= 0: continue
        pr = d["price"]
        if d["change"] >= 5.0 and pr >= d["high"] * 0.985:
            st, en, tg, sp, bo = "BREAKOUT", pr, pr*1.12, max(d["low"], pr*0.95), 35
        else:
            st, en, tg, sp, bo = "ENTER", pr*1.01, pr*1.07, pr*0.97, 20
        vb = 15 if d["volume"] >= 1_000_000 else (5 if d["volume"] > 0 else 0)
        sc = round(min(100.0, (pr/mx)*30 + bo + vb + d["bonus"]), 1)
        by_t[t] = {"ticker":t, "current_price":round(pr,4), "entry_price":round(en,4),
                   "exit_target":round(tg,4), "stop_loss":round(sp,4), "signal":st,
                   "macd_5m":d["macd"], "change_pct":round(d["change"],2), "data_time":d["time"], "score":sc}
    top = sorted(by_t.values(), key=lambda x: x["score"], reverse=True)[:5]
    p.write_text(json.dumps(top, indent=2, ensure_ascii=False), encoding="utf-8")
    if not top: return log("[INFO] no filtered stocks")
    msg = "رادار الأسهم | ماكد 5د\n" + "\n".join(
        f"\n{i['ticker']} | {SAR[i['signal']]}\nالسعر: ${i['current_price']} ({i['change_pct']:+}%)\nدخول: ${i['entry_price']}\nهدف: ${i['exit_target']} | وقف: ${i['stop_loss']}\nالماكد (5د): {i['macd_5m']}\nوقت البيانات (نيويورك): {i['data_time']}"
        for i in top)
    req = Request(f"https://ntfy.sh/{topic}", data=msg.encode("utf-8"), headers={"Title":"STOCKS-SCANNER","Priority":"high"}, method="POST")
    with urlopen(req, timeout=20) as resp:
        log(f"[NTFY] Sent{len(top)} -> HTTP {resp.status}")
if __name__ == "__main__": main()
