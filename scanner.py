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

  market_universe = [
      "GRML",
      "SIRI",
      "NIO",
      "SOFI",
      "CLOV",
      "BITF",
      "HIVE",
      "OPEN",
      "LUMN",
      "BB",
      "NTEC",
      "MULN",
      "GME",
      "AMC",
      "WKHS",
      "SNDL",
      "EDR",
      "CPG",
      "AG",
      "BTG",
      "DNN",
      "UEC",
      "NXE",
      "WISH",
      "MVIS",
      "SDC",
      "CEI",
      "OCGN",
      "MARK",
      "BBIG",
      "ANY",
      "ATER",
      "FSR",
      "GOEV",
      "RIDE",
      "HYLN",
      "NKLA",
      "XPEV",
      "LI",
      "BILI",
      "BAC",
      "AAPL",
      "AMD",
      "F",
      "T",
      "PLTR",
  ]
  random.shuffle(market_universe)

  # فحص الأسهم تحت 5$ بشروط أخف وأسرع لالتقاط الحركة فوراً
  for sym in market_universe:
    try:
      ticker = yf.Ticker(sym)
      df = ticker.history(period="2d", interval="1d")
      if df.empty or len(df) < 2:
        continue
      current_price = float(df["Close"].iloc[-1])
      prev_price = float(df["Close"].iloc[-2])
      change_pct = ((current_price - prev_price) / prev_price) * 100

      # تم تخفيف الشرط ليصطاد أي سهم تحت 5$ يتحرك بإيجابية طفيفة أو يرتفع سعره
      if current_price <= 5.00 and change_pct > 0.5:
        trigger_point = round(current_price * 1.01, 2)
        target_price = round(current_price * 1.25, 2)

        stock_msg = (
            f"🚨 تنبيه انطلاق سهم: {sym}\n\n"
            f"🔥 [فرصة سهم تحت 5$]: السهم {sym}\n"
            f"📊 السعر الحالي: ${current_price:.2f} (تغير: {change_pct:+.1f}%)\n"
            f"🚀 نقطة الزناد: ${trigger_point:.2f}\n"
            f"🎯 الهدف المستهدف: ${target_price:.2f}\n"
            f"-----------------------------------\n"
            f"⏰ وقت الفحص: {current_time}"
        )
        send_ntfy(f"🎯 Stock Alert: {sym}", stock_msg)
        break
    except Exception:
      pass

  # فحص الخيارات بنطاق مرن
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
            & (calls["ask"] >= 0.20)
            & (calls["ask"] <= 6.00)
        ]

        if not valid_calls.empty:
          best_c = valid_calls.iloc[0]
          strike = float(best_c["strike"])
          ask_price = float(best_c["ask"])
          target_min = round(ask_price * 2.0, 2)
          target_max = round(ask_price * 4.0, 2)

          option_msg = (
              f"🔔 Options Alert: {opt_sym}\n\n"
              f"📌 تنبيه خيارات {opt_sym}\n"
              f"🔥 [فرصة عقد خيار Call]: سهم {opt_sym}\n"
              f"📌 سعر التنفيذ (Strike): ${strike:.2f}\n"
              f"🔶 سعر العقد (Ask): ${ask_price:.2f}\n"
              f"🎯 الهدف المستهدف: ${target_min:.2f} إلى ${target_max:.2f}\n"
              f"📅 تاريخ الصلاحية: {target_exp}\n"
              f"-----------------------------------\n"
              f"⏰ وقت الفحص: {current_time}"
          )
          send_ntfy(f"🚀 Options Alert: {opt_sym}", option_msg)
          break
    exce
