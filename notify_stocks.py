import json, os, sys
from pathlib import Path
from urllib.request import Request, urlopen

try:
    import yfinance as yf
except Exception:
    yf = None

SAR = {"BREAKOUT": "اختراق", "ENTER": "دخول", "WATCH": "مراقبة"}
log = lambda m: (print(m), sys.stdout.flush())

def macd_5m(t):
    if not yf: return "غير متاح", 0
    try:
        df = yf.Ticker(t).history(period="5d", interval="5m", prepost=True)
        c = df["Close"].dropna() if df is not None else []
        if len(c) < 35: return "بيانات غير كافية", 0
        m = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
        s = m.ewm(span=9, adjust=False).mean()
        h = m - s
        if m.iloc[-2] <= s.iloc[-2] and m.iloc[-1] > s.iloc[-1]: return "تقاطع إيجابي صاعد", 25
        if m.iloc[-1] > s.iloc[-1] and h.iloc[-1] >= h.iloc[-2]: return "صاعد (زخم متزايد)", 18
        if m.iloc[-1] > s.iloc[-1]: return "صاعد", 10
        if m.iloc[-2] >= s.iloc[-2] and m.iloc[-1] < s.iloc[-1]: return "تقاطع سلبي هابط", -10
        return "هابط", 0
    except Exception:
        return "غير متاح", 0

def main():
    p = Path("out/rank_live.json")
    if not p.exists(): return log("[INFO] no rank_live.json")
    rows = json.loads(p.read_text(encoding="utf-8") or "[]")
    if not rows: return log("[INFO] empty rows")
    mn, mx = float(os.getenv("MIN_PRICE", "0.05")), float(os.getenv("MAX_PRICE", "3.0"))
    by_t = {}
    for r in rows:
        t = str(r.get("ticker") or r.get("symbol") or "").strip().upper()
        pr = float(r.get("price") or r.get("c") or r.get("contract_price") or 0)
        if not t or pr < mn or pr > mx: continue
        hi = float(r.get("h") or r.get("high") or pr)
        lo = float(r.get("l") or r.get("low") or pr)
        dp = float(r.get("dp") or r.get("change_pct") or 0)
        vo = float(r.get("v") or r.get("volume") or 0)
        if dp >= 5.0 and hi > 0 and pr >= hi * 0.985:
            st, en, tg, sp, bo = "BREAKOUT", round(pr,4), round(pr*1.12,4), round(max(lo,pr*0.95),4), 35
        elif dp > 0 or pr >= 0.50:
            st, en, tg, sp, bo = "ENTER", round(pr*1.01,4), round(pr*1.07,4), round(pr*0.97,4), 20
        else:
            st, en, tg, sp, bo = "WATCH", round(pr*1.02,4), round(pr*1.05,4), round(pr*0.96,4), 5
        vb = 15 if vo >= 1_000_000 else (5 if vo > 0 else 0)
        ml, mb = macd_5m(t)
        sc = round(min(100.0, max(0.0, (pr/mx)*30 + bo + vb + mb)), 1)
        it = {"ticker":t,"current_price":pr,"entry_price":en,"exit_target":tg,"stop_loss":sp,"signal":st,"macd_5m":ml,"score":sc}
        if t not in by_t or sc > by_t[t]["score"]: by_t[t] = it
    top = sorted(by_t.values(), key=lambda x: x["score"], reverse=True)[:5]
    p.write_text(json.dumps(top, indent=2, ensure_ascii=False), encoding="utf-8")
    if not top: return log("[INFO] no filtered stocks")
    msg = "رادار الأسهم | ماكد 5د\n" + "\n".join(
        f"\n{i['ticker']} | {SAR.get(i['signal'],i['signal'])}\nالسعر: ${i['current_price']} | دخول: ${i['entry_price']}\nهدف: ${i['exit_target']} | وقف: ${i['stop_loss']}\nالماكد (5د): {i['macd_5m']}"
        for i in top
    )
    topic = (os.getenv("NTFY_TOPIC") or "omar_stocks_2026_secure").strip()
    req = Request(f"https://ntfy.sh/{topic}", data=msg.encode("utf-8"), headers={"Title":"STOCKS-SCANNER","Priority":"high"}, method="POST")
    with urlopen(req, timeout=20) as resp:
        log(f"[NTFY] Sent {len(top)} -> HTTP {resp.status}")

if __name__ == "__main__": main()
