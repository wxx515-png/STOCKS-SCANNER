import yfinance as yf
import pandas as pd
import urllib.request
import warnings
warnings.filterwarnings('ignore')

TOPIC_NAME = "omar_stocks_2026_secure"

def send_secure_alert(message):
    try:
        url = f"https://ntfy.sh/{TOPIC_NAME}"
        data = message.encode('utf-8')
        req = urllib.request.Request(url, data=data, method="POST")
        urllib.request.urlopen(req)
        print("تم الإرسال بنجاح")
    except Exception as e:
        print(f"فشل الإرسال: {e}")

dynamic_watchlist = ["HIVE", "SNDL", "SENS", "TRVN", "IMPP", "XELA"]
capital = 100.0

results = []
for ticker in dynamic_watchlist:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period="10d")
        if len(df) >= 6:
            current_price = df['Close'].iloc[-1]
            prev_price = df['Close'].iloc[-2]
            current_volume = df['Volume'].iloc[-1]
            avg_volume = df['Volume'].iloc[-6:-1].mean()
            volume_multiplier = current_volume / avg_volume if avg_volume > 0 else 1
            estimated_liquidity = current_volume * current_price
            change_percent = ((current_price - prev_price) / prev_price) * 100
            resistance_level = df['High'].iloc[-6:-1].max()
            breakout_trigger = round(max(resistance_level, current_price * 1.01), 2)
            
            if current_price <= 5.0 and (volume_multiplier >= 1.3 or change_percent > 1.0):
                score = (volume_multiplier * 40) + (change_percent * 30) + (min(estimated_liquidity / 1000000, 50) * 30)
                news_list = stock.news
                latest_news = news_list[0].get('title', 'غير متوفر') if news_list else "لا توجد أخبار بارزة"
                status = "🔥 انفجاري وعالي السيولة" if volume_multiplier >= 2.0 else "⚡ نشط في مرحلة تجميع"
                
                results.append({
                    "السهم": ticker, "الحالة": status, "السعر": round(current_price, 2),
                    "التغير": f"{round(change_percent, 2)}%", "سعر_الانطلاقة": breakout_trigger,
                    "الهدف": round(current_price * 1.12, 2), "الخبر": latest_news, "النقاط": score
                })
    except:
        pass

if results:
    results = sorted(results, key=lambda x: x["النقاط"], reverse=True)
    top_pick = results[0]
    shares_can_buy = int(capital / top_pick['السعر'])
    potential_profit = round((top_pick['الهدف'] - top_pick['السعر']) * shares_can_buy, 2)
    
    alert_msg = (
        f"🚨 فرصة قوية مرصودة (تلقائي سحابي):\n"
        f"السهم: {top_pick['السهم']} ({top_pick['الحالة']})\n"
        f"السعر الحالي: ${top_pick['السعر']}\n"
        f"سعر الانطلاقة: ${top_pick['سعر_الانطلاقة']}\n"
        f"الهدف: ${top_pick['الهدف']}\n"
        f"بمبلغ 100$: شراء ({shares_can_buy}) سهم\n"
        f"الربح المتوقع: +${potential_profit}"
    )
    send_secure_alert(alert_msg)
else:
    print("لا توجد فرص مطابقة حالياً.")
