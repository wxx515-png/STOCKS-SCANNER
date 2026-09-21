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

  # قائمة شاملة وواخعة للبحث المتقدم لاصطياد الانفجارات السعرية المبكرة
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
      "IQ",
      "HUYA",
      "TME",
      "VIPS",
      "ATHM",
      "BAC",
      "AAPL",
      "AMD",
      "F",
      "T",
      "PLTR",
      "VALE",
      "AAL",
      "SNAP",
      "ZIM",
      "UBER",
  ]
  random.shuffle(market_universe)

  # 1. فحص الأسهم (تحت 5$) للبحث عن الانطلاقات الصاروخية
  stock_count = 0
  for sym in market_universe:
    try:
      ticker = yf.Ticker(sym)
      df = ticker.history(period="2d", interval="1d")
      if df.empty or len(df) < 2:
        continue
      current_price = float(df["Close"].iloc[-1])
      volume = float(df["Volume"].iloc[-1])
      prev_price = float(df["Close"].iloc[-2])
      change_pct = ((current_price - prev_price) / prev_price) * 100

      # شرط البحث: السهم تحت 5$ ويشهد حركة أو سيولة مفاجئة
      if current_price <= 5.00 and (volume > 30000 or change_pct > 5):
        trigger_point = round(current_price * 1.01, 2)
        target_price = round(current_price * 1.25, 2)

        stock_msg = (
            f"🚨 تنبيه انطلاق سهم مبكر: {sym}\n\n"
            f"🔥 [فرصة سهم تحت 5$]: السهم {sym}\n"
            f"📊 السعر الحالي: ${current_price:.2f} (تغير: {change_pct:+.1f}%)\n"
            f"🚀 نقطة الزناد (المقاومة): ${trigger_point:.2f}\n"
            f"🎯 الهدف المستهدف: ${target_price:.2f}\n"
            f"-----------------------------------\n"
            f"⏰ وقت الفحص: {current_time}"
        )
        send_ntfy(f"🎯 Stock Alert: {sym}", stock_msg)
        stock_count += 1
        if stock_count >= 2:
          break
    except Exception:
      pass

  # 2. فحص عقود الخيارات (Options) حصرياً بين 0.30$ و 5.00$
  options_pool = ["AAPL", "AMD", "PLTR", "SOFI", "META", "NVDA", "BAC"]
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
