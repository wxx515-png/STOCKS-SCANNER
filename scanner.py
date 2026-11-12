from datetime import datetime
import time
import pytz
import requests
import yfinance as yf

NTFY_TOPIC = "omar_stocks_2026_secure"
MAX_CONTRACT_PRICE = 2.50
MIN_VOLUME = 50


def get_us_today_date():
  us_tz = pytz.timezone("America/New_York")
  return datetime.now(us_tz).strftime("%Y-%m-%d")


def get_active_market_tickers():
  url = "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?formatted=false&lang=en-US&region=US&scrIds=most_actives&count=100"
  headers = {"User-Agent": "Mozilla/5.0"}
  try:
    response = requests.get(url, headers=headers, timeout=10)
    data = response.json()
    quotes = data["finance"]["result"][0]["quotes"]
    tickers = [q["symbol"] for q in quotes if "." not in q["symbol"]]
    return tickers
  except Exception as e:
    print(f"Error fetching tickers: {e}")
    return []


def send_ntfy_alert(
    symbol, contract_type, strike, ask_price, last_price, exp_date
):
  target_low = round(ask_price * 2, 2)
  target_high = round(ask_price * 4, 2)
  now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

  if contract_type == "Call":
    side_text = "جهة اليمين (عقود الشراء / Call)"
  else:
    side_text = "جهة اليسار (عقود البيع / Put)"

  title = f"Options Alert: {symbol}"
  message = (
      f"📌 تنبيه خيارات {symbol}\n\n"
      f"🔥 [فرصة عقد خيار {contract_type} 0DTE]: سهم {symbol}\n"
      f"🛠 القرار: عقد رخيص ينتهي اليوم ويستهدف التدبيلة!\n"
      f"📌 سعر التنفيذ (Strike): ${strike:.2f}\n"
      f"📍 الموقع على الشاشة: {side_text}\n"
      f"💰 سعر العقد الحالي (Ask): ${ask_price:.2f} (آخر سعر:"
      f" ${last_price:.2f})\n"
      f"🎯 الهدف المستهدف للعقد: ${target_low:.2f} إلى ${target_high:.2f}\n"
      f"📅 تاريخ الصلاحية: {exp_date}\n"
      f"----------\n"
      f"⏰ وقت الفحص: {now_str}"
  )

  try:
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={
            "Title": title,
            "Priority": "high",
            "Tags": "chart_with_upwards_trend",
        },
        timeout=10,
    )
    print(f"Alert sent: {symbol} ({contract_type}) @ ${ask_price}")
  except Exception as e:
    print(f"Failed to send alert: {e}")


def scan_market():
  today_us = get_us_today_date()
  print(f"Scanning market for 0DTE options on date: {today_us}")

  tickers = get_active_market_tickers()
  print(f"Fetched {len(tickers)} active tickers...")

  for symbol in tickers:
    try:
      stock = yf.Ticker(symbol)
      expirations = stock.options

      if today_us not in expirations:
        continue

      chain = stock.option_chain(today_us)

      for opt_type, df in [("Call", chain.calls), ("Put", chain.puts)]:
        if df.empty:
          continue

        filtered = df[
            (df["ask"] > 0.05)
            & (df["ask"] <= MAX_CONTRACT_PRICE)
            & (df["volume"] >= MIN_VOLUME)
        ]

        for _, row in filtered.iterrows():
          send_ntfy_alert(
              symbol=symbol,
              contract_type=opt_type,
              strike=row["strike"],
              ask_price=row["ask"],
              last_price=row["lastPrice"],
              exp_date=today_us,
          )
          time.sleep(0.5)

    except Exception:
      continue


if __name__ == "__main__":
  scan_market()
