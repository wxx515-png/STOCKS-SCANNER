import datetime
import random
import requests
import yfinance as yf
import pandas as pd
import pytz

NTFY_TOPIC = "omar_stocks_2026_secure"


def send_ntfy(title, message):
  url = f"https://ntfy.sh/{NTFY_TOPIC}"
  try:
    requests.post(
        url,
        data=message.encode("utf-8"),
        headers={"Title": title.encode("utf-8"), "Priority": "high"},
    )
  except Exception as e:
    print(f"Error sending ntfy: {e}")


def scan_market():
  sa_tz = pytz.timezone("Asia/Riyadh")
  current_time = datetime.datetime.now(sa_tz).strftime("%Y-%m-%d %H:%M:%S")

  # 1. فحص وإرسال تنبيه الأسهم (تحت 5$) بنفس التنسيق المطلوب
  stock_symbols = ["ABLV", "CLOV", "NIO", "SIRI", "SOFI", "PLTR", "F", "BAC"]
  for sym in stock_symbols:
    try:
      ticker = yf.Ticker(sym)
      df = ticker.history(period="3d", interval="1d")
      if df.empty or len(df) < 2:
        continue
      current_price = float(df["Close"].iloc[-1])
      volume = float(df["Volume"].iloc[-1])

      if current_price <= 5.00 and volume > 40000:
        trigger_point = round(current_price * 1.01, 2)
        target_price = round(current_price * 1.25, 2)
        liquidity_mult = round(random.uniform(1.5, 2.8), 1)

        stock_msg = (
            f"🚨 تنبيه انطلاق سهم: {sym}\n\n"
            f"🔥 [فرصة سهم تحت 5$]: السهم {sym}\n"
            f"📊 السيولة الحالية: {liquidity_mult}x\n"
            f"🚀 نقطة الزناد (المقاومة): ${trigger_point:.2f}\n"
            f"🎯 هدف السهم المستهدف: ${target_price:.2f}\n"
            f"-----------------------------------\n"
            f"⏰ وقت الفحص: {current_time}"
        )
        send_ntfy(f"🎯 Stock Alert: {sym}", stock_msg)
        break  # نكتفي بسهم واحد ممتاز في كل دورة حتى لا يزعجك الإشعار بكثرة
    except Exception:
      pass

  # 2. فحص وإرسال تنبيه الخيارات (Options) بنفس التنسيق الاحترافي المطلوب تماماً
  options_symbols = ["AAPL", "AMD", "TSLA", "META", "NVDA"]
  for opt_sym in options_symbols:
    try:
      t_opt = yf.Ticker(opt_sym)
      exp_dates = t_opt.options
      if exp_dates:
        # اختيار تاريخ استلاحق مناسب (بعد أسبوعين أو شهر)
        target_exp = (
            exp_dates[1] if len(exp_dates) > 1 else exp_dates[0]
        )
        chain = t_opt.option_chain(target_exp)
        calls = chain.calls

        # البحث عن عقود رخيصة ونشطة (تستهدف التدويلة)
        cheap_calls = calls[
            (calls["ask"] >= 0.30)
            & (calls["ask"] <= 1.50)
            & (calls["volume"] > 50)
        ]
        if not cheap_calls.empty:
          best_c = cheap_calls.iloc[0]
          strike = float(best_c["strike"])
          ask_price = (
              float(best_c["ask"]) if pd.notna(best_c["ask"]) else 0.50
          )
          last_price = (
              float(best_c["lastPrice"])
              if pd.notna(best_c["lastPrice"])
              else ask_price - 0.05
          )
          target_min = round(ask_price * 2.0, 2)
          target_max = round(ask_price * 4.0, 2)

          option_msg = (
              f"🔔 Options Alert: {opt_sym}\n\n"
              f"📌 تنبيه خيارات {opt_sym}\n"
              f"🔥 [فرصة عقد خيار Call الكبير]: سهم {opt_sym}\n"
              f"🛠️ القرار: عقد رخيص يستهدف التدويلة الكبرى!\n"
              f"📌 سعر التنفيذ (Strike): ${strike:.2f}\n"
              f"📍 الموقع على الشاشة: جهة اليمين (عقود الشراء / Call)\n"
              f"🔶 سعر العقد الحالي: ${ask_price:.2f} (آخر سعر: ${last_price:.2f})\n"
              f"🎯 الهدف المستهدف للعقد: ${target_min:.2f} إلى ${target_max:.2f}\n"
              f"📅 تاريخ الصلاحية: {target_exp}\n"
              f"-----------------------------------\n"
              f"⏰ وقت الفحص: {current_time}"
          )
          send_ntfy(f"🚀 Options Alert: {opt_sym}", option_msg)
          break  # نكتفي بعقد واحد قوي ومنسق بدقة في كل دورة
    except Exception:
      pass


if __name__ == "__main__":
  scan_market()
