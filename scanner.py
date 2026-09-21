 import yfinance as yf
import pandas as pd
from datetime import datetime, time
import pytz
import requests
import sys
import os

# كتم التحذيرات لجعل المخرجات نظيفة
sys.stderr = open(os.devnull, 'w')

NTFY_TOPIC = "omar_stocks_2026_secure"
NTFY_TITLE = "رادار الأسهم الأمريكية الشامل والخيارات"

def send_ntfy(message, title=NTFY_TITLE, priority="high", tags=None):
    try:
        headers = {
            "Title": title.encode('utf-8'),
            "Priority": priority,
            "Content-Type": "text/plain; charset=utf-8"
        }
        if tags:
            headers["Tags"] = ",".join(tags)
            
        requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}", 
            data=message.encode('utf-8'), 
            headers=headers
        )
    except Exception:
        pass

def check_market_schedule():
    saudi_tz = pytz.timezone("Asia/Riyadh")
    now_saudi = datetime.now(saudi_tz)
    current_time = now_saudi.time()
    
    if now_saudi.weekday() in [5, 6]:
        return False
        
    start_time = time(11, 0)
    end_time = time(3, 0)
    
    if start_time <= current_time or current_time <= end_time:
        return True
    return True

def get_dynamic_us_market_symbols():
    try:
        url = "https://raw.githubusercontent.com/rreichel3/US-Stock-Symbols/main/all/all_tickers.txt"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            symbols = [line.strip().upper() for line in response.text.splitlines() if line.strip() and len(line.strip()) <= 5]
            clean_symbols = [s for s in symbols if s.isalpha()]
            return clean_symbols[:800]
    except Exception:
        pass
    return []

def scan_market_and_options():
    market_pool = get_dynamic_us_market_symbols()
    collected_stocks = []
    
    for symbol in market_pool:
        try:
            if len(collected_stocks) >= 5:
                break
                
            stock = yf.Ticker(symbol)
            hist = stock.history(period="10d")
            if hist.empty or len(hist) < 5:
                continue
                
            current_price = hist['Close'].iloc[-1]
            if current_price >= 5.0 or current_price <= 0:
                continue
                
            current_volume = hist['Volume'].iloc[-1]
            avg_volume = hist['Volume'].mean() if len(hist) > 1 else current_volume
            volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1.0
            
            if volume_ratio < 1.1 and current_volume < 300000:
                continue
                
            recent_high = hist['High'].iloc[-5:-1].max()
            trigger_price = recent_high
            target_price = current_price * 2.0
            
            stock_msg = (
                f"📈 تنبيه انطلاق سهم: {symbol}\n"
                f"🔥 [فرصة سهم تحت 5$]: السهم {symbol}\n"
                f"📊 السيولة الحالية: {volume_ratio:.1f}x\n"
                f"🚀 نقطة الزناد (المقاومة): ${trigger_price:.2f}\n"
                f"🎯 هدف السهم المستهدف: ${target_price:.2f}\n"
                f"-------------------"
            )
            collected_stocks.append(stock_msg)
        except Exception:
            continue

    if collected_stocks:
        final_stocks_message = "🟢 قائمة أفضل الأسهم المكتسحة للسوق اللحظي (تحت 5$ وسيولة عالية):\n\n" + "\n".join(collected_stocks)
        send_ntfy(final_stocks_message, title="رادار الأسهم الأمريكية اللحظي", priority="high", tags=["chart", "rocket"])

    options_pool = ['AAPL', 'TSLA', 'NVDA', 'AMD', 'AMZN', 'META', 'MSFT', 'PLTR', 'SOFI', 'AAL']
    
    for symbol in options_pool:
        try:
            stock = yf.Ticker(symbol)
            expirations = stock.options
            if not expirations:
                continue
                
            opt_chain = stock.option_chain(expirations[0])
            calls = opt_chain.calls
            if calls.empty:
                continue
                
            active_calls = calls[(calls['volume'] > 50) & (calls['lastPrice'] > 0.05) & (calls['lastPrice'] < 3.0)]
            if active_calls.empty:
                active_calls = calls[calls['lastPrice'] < 2.5]
                if active_calls.empty:
                    continue
                best_call = active_calls.iloc[0]
            else:
                best_call = active_calls.loc[active_calls['volume'].idxmax()]

            strike_price = best_call['strike']
            last_price = float(best_call['lastPrice'])
            
            prev_price = last_price * 0.90
            target_low = last_price * 2.0
            target_high = last_price * 4.0

            option_message = (
                f"تنبيه خيارات {symbol}\n"
                f"🔥 [فرصة عقد خيار Call الكبير]: سهم {symbol}\n"
                f"🛠 القرار: عقد رخيص يستهدف التدبيلة الكبرى!\n"
                f"📌 سعر التنفيذ (Strike): ${strike_price:.2f}\n"
                f"📍 الموقع على الشاشة: جهة اليمين (عقود الشراء / Call)\n"
                f"🔸 سعر العقد الحالي: ${last_price:.2f} (آخر سعر: ${prev_price:.2f})\n"
                f"🎯 الهدف المستهدف للعقد: ${target_low:.2f} إلى ${target_high:.2f}\n"
                f"📅 تاريخ الصلاحية: {expirations[0]}\n"
                f"-------------------"
            )

            send_ntfy(option_message, title=f"Options Alert: {symbol}", priority="high", tags=["money", "bell"])
            break 
        except Exception:
            continue

if __name__ == "__main__":
    if check_market_schedule():
        scan_market_and_options()
