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

        # حساب المستويات الفنية بدقة (دخول، أهداف، وقف خسارة)
        entry_price = current_price
        target_1 = entry_price * 1.04  # هدف أول +4%
        target_2 = entry_price * 1.08  # هدف ثاني +8%
        stop_loss = entry_price * 0.975  # وقف خسارة -2.5%

        # جلب خيارات Call مع تفادي الأسعار الصفرية والبحث عن عقد نشط
        call_info = "عقود الخيار غير متاحة حالياً"
        try:
          exp_dates = ticker.options
          if exp_dates:
            opt_chain = ticker.option_chain(exp_dates[0])
            calls = opt_chain.calls
            # تصفية العقود لتكون ذات سعر طلب (Ask) حقيقي أكبر من صفر
            valid_calls = calls[(calls["strike"] >= current_price) & (calls["ask"] > 0)]
            if not valid_calls.empty:
              best_call = valid_calls.iloc[0]
              call_info = (
                  f"Strike: ${best_call['strike']} | Ask:"
                  f" ${best_call['ask']:.2f} | Vol:"
                  f" {int(best_call['volume'] if pd.notna(best_call['volume']) else 0)}"
              )
            else:
              # محاولة أخذ أقرب عقد حتى لو كان الـ Ask يحتاج تقدير
              otm_calls = calls[calls["strike"] >= current_price]
              if not otm_calls.empty:
                best_call = otm_calls.iloc[0]
                ask_val = (
                    float(best_call["ask"])
                    if pd.notna(best_call["ask"]) and best_call["ask"] > 0
                    else 0.15
                )
                call_info = (
                    f"Strike: ${best_call['strike']} | Ask: ${ask_val:.2f} | Vol:"
                    f" {int(best_call
