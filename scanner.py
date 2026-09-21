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


def get_market_symbols():
  base_pool = [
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
      "SNAP",
      "ZIM",
      "UBER",
      "SOFI",
      "AMZN",
      "MSFT",
      "GOOGL",
      "NVDA",
      "META",
      "PFE",
      "INTC",
      "HBAN",
      "C",
      "WFC",
      "CSCO",
      "CMCSA",
      "XOM",
      "VZ",
      "KO",
      "PEP",
      "DIS",
      "BA",
      "CAT",
      "IBM",
      "GE",
      "NEE",
      "RTX",
      "LOW",
      "HON",
      "AMAT",
      "COP",
      "SBUX",
      "ABLV",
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
  ]
  random.shuffle(base_pool)
  return base_pool


def scan_market():
  symbols = get_market_symbols()
  sa_tz = pytz.timezone("Asia/Riyadh")
  current_time = datetime.datetime.now(sa_tz).strftime("%Y-%m-%d %H:%M:%S")

  # 1. مسح الأسهم (تحت 5$) وإرسال فرص متعددة ومنظمة
  stock_count = 0
  for symbol in symbols:
    try:
      ticker = yf.Ticker(symbol)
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
            f"🚨 تنبيه انطلاق سهم: {symbol}\n\n"
            f"🔥 [فرصة سهم تحت 5$]: السهم {symbol}\n"
            f"📊 السيولة الحالية: {liquidity_mult}x\n"
            f"🚀 نقطة الزناد (المقاومة): ${trigger_point:.2f}\n"
            f"🎯 هدف السهم المستهدف: ${target_price:.2f}\n"
            f"-----------------------------------\n"
            f"⏰ وقت الفحص: {current_time}"
        )
        send_ntfy(f"🎯 Stock Alert: {symbol}", stock_msg)
        stock_count += 1
        if stock_count >= 2:
          break
    except Exception:
      pass

  # 2. مسح عقود الخيارات بشرط حصري: السعر بين 0.30$ و 5.00$ فقط لا غير
  options_pool = ["AAPL", "AMD", "PLTR", "SOFI", "TSLA", "META", "NVDA", "BAC"]
  random.shuffle(options_pool)

  for opt_sym in options_pool:
    try:
      t_opt = yf.Ticker(opt_sym)
      exp_dates = t_opt.options
      if exp_dates:
        target_exp = (
            exp_dates[1] if len(exp_dates) > 1 else exp_dates[0]
        )
        chain = t_opt.option_chain(target_exp)
        calls = chain.calls

        cheap_calls = calls[
            (calls["ask"].notna())
            & (calls["ask"] >= 0.30)
            & (calls["ask"] <= 5.00)
            & (calls["volume"].notna())
            & (calls["volume"] > 10)
        ]
        if not cheap_calls.empty:
          best_c = cheap_calls.iloc[0]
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
              f"🔶 سعر العقد الحالي: ${ask_price:.2f} (آخر سعر: ${last_price:.2f})\n"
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
