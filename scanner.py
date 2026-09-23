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
      "KOSS",
      "SPCE",
      "VERU",
      "PETS",
  ]
  random.shuffle(general_pool)

  # 1. Stock Filter (< $5)
  for sym in general_pool[:20]:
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
            f"Stock Alert: {sym}\n\n"
            f"Symbol: {sym}\n"
            f"Price: ${current_price:.2f} (Change: {change_pct:+.1f}%)\n"
            f"Trigger: ${trigger_point:.2f}\n"
            f"Target: ${target_price:.2f}\n"
            f"-------------------\n"
            f"Time: {current_time}"
        )
        send_ntfy(f"Stock Filter: {sym}", stock_msg)
        break
    except Exception:
      pass

  # 2. Options Filter (Call $0.30 - $5.00)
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
              f"Option Alert: {opt_sym}\n\n"
              f"Symbol: {opt_sym}\n"
              f"Strike: ${strike:.2f}\n"
              f"Ask Price: ${ask_price:.2f}\n"
              f"Target: ${target_min:.2f} to ${target_max:.2f}\n"
              f"Expiry: {target_exp}\n"
              f"-------------------\n"
              f"Time: {current_time}"
          )
          send_ntfy(f"Option Filter: {opt_sym}", option_msg)
          break
    except Exception:
      pass


if __name__ == "__main__":
  scan_market()
