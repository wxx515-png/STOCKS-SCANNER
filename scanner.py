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
      "BBD",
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
      "EURN",
      "BTG",
      "DNN",
      "UEC",
      "NXE",
      "WISH",
      "CLOV",
      "MVIS",
      "KPLT",
      "SDC",
      "PROG",
      "CEI",
      "OCGN",
      "MARK",
      "BBIG",
      "ANY",
      "IRNT",
      "OPAD",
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
      "DOYU",
      "TME",
      "VIPS",
      "ATHM",
  ]
  random.shuffle(base_pool)
  return base_pool[:30]


def scan_stocks():
  symbols = get_market_symbols()
  found_opportunities = []

  for symbol in symbols:
    try:
      ticker = yf.Ticker(symbol)
      df = ticker.history(period="5d", interval="1d")

      if df.empty or len(df) < 2:
        continue

      current_price = float(df["Close"].iloc[-1])
      prev_price = float(df["Close"].iloc[-2])
      volume = float(df["Volume"].iloc[-1])

      if current_price <= 5.00 and volume > 50000:
        change_pct = ((current_price - prev_price) / prev_price) * 100

        entry_price = current_price
        target_1 = entry_price * 1.04
        target_2 = entry_price * 1.08
        stop_loss = entry_price * 0.975

        call_info = "عقود الخيار غير متاحة"
        try:
          exp_dates = ticker.options
          if exp_dates:
            opt_chain = ticker.option_chain(exp_dates[0])
            calls = opt_chain.calls
            otm_calls = calls[calls["strike"] >= current_price]
            if not otm_calls.empty:
              best_call = otm_calls.iloc[0]
              strike_val = best_call["strike"]
              ask_val = (
                  float(best_call["ask"])
                  if pd.notna(best_call["ask"]) and best_call["ask"] > 0
                  else 0.10
              )
              vol_val = (
                  int(best_call["volume"])
                  if pd.notna(best_call["volume"])
                  else 0
              )
              call_info = (
                  f"Strike: ${strike_val} | Ask: ${ask_val:.2f} | Vol:"
                  f" {vol_val}"
              )
        except Exception:
          pass

        opp_text = (
            f"🎯 السهم: {symbol}\n"
            f"💵 السعر الحالي: ${current_price:.2f} ({change_pct:+.2f}%)\n"
            f"📊 حجم التداول: {int(volume):,}\n"
            f"🟢 الدخول: ${entry_price:.2f}\n"
            f"🎯 الأهداف: ${target_1:.2f} / ${target_2:.2f}\n"
            f"🛑 وقف الخسارة: ${stop_loss:.2f}\n"
            f"📈 الـ Call: {call_info}\n"
            f"-----------------------------------"
        )
        found_opportunities.append(opp_text)

    except Exception as e:
      print(f"Error processing {symbol}: {e}")

  sa_tz = pytz.timezone("Asia/Riyadh")
  current_time = datetime.datetime.now(sa_tz).strftime("%Y-%m-%d %H:%M:%S")

  if found_opportunities:
    full_message = "\n".join(found_opportunities)
    send_ntfy(
        "🚀 رصد الفرص والأهداف والدخول",
        f"وقت الفحص: {current_time}\n\n{full_message}",
    )
  else:
    send_ntfy(
        "⚡ تحديث دوري - فحص السوق",
        (
            f"وقت الفحص: {current_time}\nتم مسح عينة السوق الشاملة وجاري ترقب"
            " الفرص..."
        ),
    )


if __name__ == "__main__":
  scan_stocks()
