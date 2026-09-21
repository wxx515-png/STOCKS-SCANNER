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

  # 1. فحص الأسهم (تحت 5$) وإرسال تنبيه منفصل
  stock_pool = [
      "BAC",
      "AAPL",
      "AMD",
      "F",
      "T",
      "SIRI",
      "NIO",
      "CCL",
      "PLTR",
      "VALE",
      "AAL",
      "SOFI",
      "CLOV",
      "HIVE",
      "BITF",
      "OPEN",
  ]
  for sym in stock_pool:
    try:
      ticker = yf.Ticker(sym)
      df = ticker.history(period="2d", interval="1d")
      if df.empty or len(df) < 2:
        continue
      current_price = float(df["Close"].iloc[-1])
      volume = float(df["Volume"].iloc[-1])

      if current_price <= 5.00 and volume > 40000:
        trigger_point = round(current_price * 1.01, 2)
        target_price = round(current_price * 1.25, 2)

        stock_msg = (
            f"🚨 تنبيه انطلاق سهم: {sym}\n\n"
            f"🔥 [فرصة سهم تحت 5$]: السهم {sym}\n"
            f"📊 السعر الحالي: ${current_price:.2f}\n"
            f"🚀 نقطة الزناد (المقاومة): ${trigger_point:.2f}\n"
            f"🎯 الهدف المستهدف: ${target_price:.2f}\n"
            f"-----------------------------------\n"
            f"⏰ وقت الفحص: {current_time}"
        )
        send_ntfy(f"🎯 Stock Alert: {sym}", stock_msg)
        break
    except Exception:
      pass

  # 2. فحص عقود الخيارات (Options) حصرياً بين 0.30$ و 5.00$ وإرسال تنبيه منفصل
  options_pool = ["AAPL", "AMD", "PLTR", "SOFI", "META", "NVDA"]
  random.shuffle(options_pool)

  for opt_sym in options_pool:
    try:
      t_opt = yf.Ticker(opt_sym)
      exp_dates = t_opt.options
      if exp_dates:
        target_exp = exp_dates[0]
        chain = t_opt.option_chain(target_exp)
        calls = chain.calls

        valid_calls = calls[
            (calls["ask"].notna())
            & (calls["ask"] >= 0.30)
            & (calls["ask"] <= 5.00)
            & (calls["volume"].notna())
            & (calls["volume"] > 5)
        ]

        if not valid_calls.empty:
          best_c = valid_calls.sort_values(by="volume", ascending=False).iloc[
              0
          ]
          strike = float(best_c["strike"])
          ask_price = float(best_c["ask"])
          last_price = (
              float(best_c["lastPrice"])
              if pd.notna(best_c["lastPrice"])
              else ask_price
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
              f"🔶 سعر العقد الحالي (Ask): ${ask_price:.2f} (آخر سعر:"
              f" ${last_price:.2f})\n"
              f"🎯 الهدف المستهدف للعقد: ${target_min:.2f} إلى ${target_max:.2f}\n"
              f"📅 تاريخ الصلاحية: {target_exp}\n"
              f"-----------------------------------\n"
              f"⏰ وقت الفحص: {current_time}"
          )
          send_ntfy(f"🚀 Options Alert: {opt_sym}", option_msg)
          break
    except Exception:
      pass


if __name__ == "__main__":
  scan_market()
