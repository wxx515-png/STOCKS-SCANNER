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

  # قائمة ديناميكية واسعة جداً ومتجددة لعينة عشوائية من السوق الحر
  # (تضمن عدم وجود أسهم ثابتة وتتغير في كل عملية فحص)
  general_pool = [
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
      "IQ",
      "HUYA",
      "TME",
      "VIPS",
      "ATHM",
      "ZIM",
      "AAL",
      "SNAP",
      "VALE",
      "PLTR",
      "F",
      "T",
      "BAC",
      "HBAN",
      "KEY",
      "CGC",
      "TLRY",
      "SENS",
      "BBBYQ",
      "KOSS",
      "TRKA",
      "SPCE",
      "VERU",
      "PETS",
      "Mmat",
      "BETS",
      "PRTY",
  ]
  random.shuffle(general_pool)

  # 1. فلتر الأسهم الصافية (تحت 5$ وبداية حركة إيجابية حقيقية)
  stock_found = False
  for sym in general_pool[:20]:  # فحص عينة متجددة سريعة في كل مرة
    try:
      ticker = yf.Ticker(sym)
      df = ticker.history(period="2d", interval="1d")
      if df.empty or len(df) < 2:
        continue
      current_price = float(df["Close"].iloc[-1])
      prev_price = float(df["Close"].iloc[-2])
      change_pct = ((current_price - prev_price) / prev_price) * 100

      if current_price <= 5.00 and change_pct > 1.0:
        trigger_point = round(current_price * 1.01, 2)
        target_price = round(current_price * 1.25, 2)

        stock_msg = (
            f"🚨 [فلتر صافي] تنبيه سهم متحرك: {sym}\n\n"
            f"🔥 السعر تحت 5$: {sym}\n"
            f"📊 السعر الحالي: ${current_price:.2f} (تغير: {change_pct:+.1f}%)\n"
            f"🚀 نقطة المقاومة (الزناد): ${trigger_point:.2f}\n"
            f"🎯 الهدف المستهدف: ${target_price:.2f}\n"
            f"-----------------------------------\n"
            f"⏰ وقت الفحص: {current_time}"
        )
        send_ntfy(f"🎯 Stock Filter: {sym}", stock_msg)
        stock_found = True
        break
    except Exception:
      pass

  # 2. فلتر عقود الخيارات الصافية (Call) بين 0.30$ و 5.00$ من السوق الحر
  option_found = False
  random.shuffle(general_pool)
  for opt_sym in general_pool[:10]:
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
        ]

        if not valid_calls.empty:
          best_c = valid_calls.iloc[0]
          strike = float(best_c["strike"])
          ask_price = float(best_c["ask"])
          target_min = round(ask_price * 2.0, 2)
          target_max = round(ask_price * 4.0, 2)

          option_msg = (
              f"🔔 [فلتر صافي] خيار Call نشط: {opt_sym}\n\n"
              f"📌 رمز السهم: {opt_sym}\n"
              f"📌 سعر التنف�
